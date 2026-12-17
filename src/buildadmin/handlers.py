"""Telegram handlers and the logic around a bill waiting for confirmation."""

import asyncio
import functools
import logging
import time
import uuid
from datetime import datetime
from pathlib import Path

from telegram import Update
from telegram.ext import ContextTypes

from . import config
from .assistant import (
    apply_correction,
    chat_reply,
    classify_intent,
    ensure_language_set,
    extract_bill_info,
)
from .bills import InvalidBillError, parse_correction_list, parse_manual_bill, validate_bill
from .db import DatabaseUnavailable, run_query
from .llm_log import add_log_context, set_log_context
from .memory import recall, remember
from .messages import (
    msg_analysing,
    msg_bill_summary,
    msg_cancelled,
    msg_confirmation,
    msg_database_unavailable,
    msg_duplicate,
    msg_file_queued,
    msg_file_saved,
    msg_file_too_large,
    msg_image_saved,
    msg_image_too_large,
    msg_next_file,
    msg_nothing_to_cancel,
    msg_ocr_error,
    msg_ocr_failed,
    msg_ocr_timeout,
    msg_pending_expired,
    msg_pending_reminder,
    msg_queue_full,
    msg_query_failed,
    msg_query_not_understood,
    msg_query_result,
    msg_saved_ok,
    msg_too_many_pages,
    msg_unsupported_file,
    msg_validation_warning,
    unavailable_text,
)
from .ocr import (
    ImageTooLargeError,
    TooManyPagesError,
    extract_text_from_image,
    extract_text_from_pdf,
)
from .storage import safe_upload_name, save_bill
from .queries import QueryNotUnderstood, looks_like_query, parse_query
from .translations import t

logger = logging.getLogger(__name__)



def guard_errors(handler):
    """Log unexpected errors (for example Ollama being down) and tell the user, instead
    of leaving the message unanswered."""
    @functools.wraps(handler)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        set_log_context(update_id=getattr(update, "update_id", None),
                        user_id=getattr(getattr(update, "effective_user", None), "id", None))
        try:
            await handler(update, context)
        except Exception:
            logger.exception("Error in %s", handler.__name__)
            try:
                await update.message.reply_text(unavailable_text(context.user_data))
            except Exception:
                logger.warning("Could not send error message to the user")
    return wrapper


def pending_expired(pending: dict, now: float | None = None) -> bool:
    """True if a pending bill has had no activity for PENDING_EXPIRY_HOURS."""
    now = time.time() if now is None else now
    return now - pending.get("updated_at", now) > config.PENDING_EXPIRY_HOURS * 3600


async def start_next_queued(update: Update, context: ContextTypes.DEFAULT_TYPE, lang: str) -> None:
    """Analyse queued files one by one until one produces a bill waiting for confirmation.
    Files that fail analysis are skipped so the queue never stalls."""
    queue = context.user_data.get(config.QUEUE_KEY) or []
    while queue:
        item = queue.pop(0)
        path = Path(item["path"])
        if not path.exists():
            logger.warning("Queued file no longer exists: %s", path)
            continue
        await update.message.reply_text(msg_next_file(path.name, lang))
        await analyse_file(update, context, path, lang, is_pdf=item["is_pdf"])
        if context.user_data.get(config.PENDING_BILL_KEY):
            return


async def refresh_pending(update: Update, context: ContextTypes.DEFAULT_TYPE, lang: str) -> None:
    """Discard an expired pending bill, tell the user, and move on to the next queued file."""
    pending = context.user_data.get(config.PENDING_BILL_KEY)
    if pending and pending_expired(pending):
        context.user_data.pop(config.PENDING_BILL_KEY, None)
        logger.info("Pending bill expired for user_id=%s", update.effective_user.id)
        await update.message.reply_text(msg_pending_expired(lang))
        await start_next_queued(update, context, lang)


async def submit_file(update: Update, context: ContextTypes.DEFAULT_TYPE,
                      save_path: Path, lang: str, is_pdf: bool) -> None:
    """Analyse a saved file now, or queue it if a bill is still waiting for confirmation."""
    await refresh_pending(update, context, lang)
    if not context.user_data.get(config.PENDING_BILL_KEY):
        await analyse_file(update, context, save_path, lang, is_pdf=is_pdf)
        return
    queue = context.user_data.setdefault(config.QUEUE_KEY, [])
    if len(queue) >= config.MAX_QUEUED_FILES:
        save_path.unlink(missing_ok=True)
        await update.message.reply_text(msg_queue_full(lang))
        return
    queue.append({"path": str(save_path), "is_pdf": is_pdf})
    logger.info("File queued for user_id=%s: %s (position %d)", update.effective_user.id, save_path.name, len(queue))
    await update.message.reply_text(msg_file_queued(save_path.name, len(queue), lang))


async def answer_chat(update: Update, context: ContextTypes.DEFAULT_TYPE, user_text: str, lang: str,
                      pending: dict | None = None) -> None:
    """Answer an ordinary chat message using the chat memory and, if a bill is waiting for
    confirmation, that bill's data. The reply the user sees is what gets remembered."""
    queued = len(context.user_data.get(config.QUEUE_KEY) or [])
    reply = await asyncio.to_thread(
        chat_reply, user_text, lang, recall(context.user_data),
        pending["bill"] if pending else None, queued)
    if not reply.strip():
        # The model sometimes spends its tokens and returns no text; Telegram rejects an empty message.
        logger.warning("Empty chat reply from the model for user_id=%s", update.effective_user.id)
        await update.message.reply_text(unavailable_text(context.user_data))
        return
    if looks_like_query(reply):
        reply = await answer_data_query(reply, lang)
    remember(context.user_data, user_text, reply)
    await update.message.reply_text(reply)


async def answer_data_query(reply: str, lang: str) -> str:
    """The model asked for data (DATA_QUERY {...}). Check the request, run the fixed query and
    build the answer. Everything the user reads here is written by the program."""
    try:
        spec = parse_query(reply)
    except QueryNotUnderstood as e:
        logger.warning("Data request not understood (%s): %r", e, reply[:200])
        return msg_query_not_understood(lang)
    try:
        result = await asyncio.to_thread(run_query, spec)
    except DatabaseUnavailable as e:
        logger.warning("Database unavailable for a question: %s", e)
        return msg_query_failed(lang)
    return msg_query_result(spec, result, lang)


async def present_bill(update: Update, context: ContextTypes.DEFAULT_TYPE,
                       bill: dict, source_file: str, lang: str) -> None:
    """Store the bill as pending and show it with a validation warning (if any) and
    the confirmation instructions."""
    context.user_data[config.PENDING_BILL_KEY] = {
        "bill": bill, "source_file": source_file, "updated_at": time.time()}
    parts = [msg_bill_summary(bill, lang)]
    problems = validate_bill(bill)
    if problems:
        parts.append(msg_validation_warning(problems, lang))
    parts.append(msg_confirmation(lang))
    await update.message.reply_text("\n\n".join(parts))


@guard_errors
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    # Read the language before clearing this user's state; other users are unaffected.
    lang = context.user_data.get(config.PREFERRED_LANG_KEY, config.DEFAULT_LANGUAGE)
    context.user_data.clear()
    await update.message.reply_text(t("welcome", lang, max_mb=config.MAX_FILE_MB, max_pages=config.MAX_PDF_PAGES))


async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Clear any pending bill, the file queue, the chat memory and the stored language preference."""
    lang = context.user_data.get(config.PREFERRED_LANG_KEY, config.DEFAULT_LANGUAGE)
    context.user_data.pop(config.PENDING_BILL_KEY, None)
    context.user_data.pop(config.QUEUE_KEY, None)
    context.user_data.pop(config.CHAT_HISTORY_KEY, None)
    context.user_data.pop(config.PREFERRED_LANG_KEY, None)
    await update.message.reply_text(t("session_reset", lang))


@guard_errors
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Discard the bill waiting for confirmation and continue with the next queued file."""
    lang = context.user_data.get(config.PREFERRED_LANG_KEY, config.DEFAULT_LANGUAGE)
    if context.user_data.pop(config.PENDING_BILL_KEY, None):
        await update.message.reply_text(msg_cancelled(lang))
        await start_next_queued(update, context, lang)
    else:
        await update.message.reply_text(msg_nothing_to_cancel(lang))


@guard_errors
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_text = update.message.text.strip()
    chat_id = update.effective_chat.id

    # Detect and store preferred language on first message
    lang = await asyncio.to_thread(ensure_language_set, context.user_data, user_text)

    # ----------------------------------------------------------------
    # Pending bill confirmation / correction
    # ----------------------------------------------------------------
    await refresh_pending(update, context, lang)
    pending = context.user_data.get(config.PENDING_BILL_KEY)
    logger.info("handle_message — user_id=%s lang=%s pending=%s text=%r",
                update.effective_user.id, lang, pending, user_text)

    if pending:
        await context.bot.send_chat_action(chat_id=chat_id, action="typing")
        # An explicit "type; issuer; date; amount" list is always a correction (no LLM call needed)
        if parse_correction_list(user_text):
            intent = "CORRECT"
        else:
            intent = await asyncio.to_thread(classify_intent, user_text)

        if intent == "CONFIRM":
            bill = pending["bill"]
            source_file = pending["source_file"]
            try:
                saved = await asyncio.to_thread(save_bill, bill, source_file, update.effective_user.id)
            except InvalidBillError:
                # Not saved: show what fails validation and ask again
                await present_bill(update, context, bill, source_file, lang)
                return
            except DatabaseUnavailable as e:
                # Not saved anywhere: the bill stays pending, so the administrator can try again
                logger.warning("Database unavailable while saving a bill: %s", e)
                await update.message.reply_text(msg_database_unavailable(lang))
                return
            context.user_data.pop(config.PENDING_BILL_KEY, None)
            if saved.written:
                await update.message.reply_text(msg_saved_ok(bill, saved.month, lang))
            else:
                await update.message.reply_text(msg_duplicate(bill, saved.month, lang))
            await start_next_queued(update, context, lang)
            return
        elif intent == "CORRECT":
            corrected_bill = parse_correction_list(user_text)
            if corrected_bill is None:
                corrected_bill = await asyncio.to_thread(apply_correction, pending["bill"], user_text)
            await present_bill(update, context, corrected_bill, pending["source_file"], lang)
            return
        else:
            # Unrelated message: answer it, but keep the pending bill
            await answer_chat(update, context, user_text, lang, pending)
            await update.message.reply_text(msg_pending_reminder(lang))
            return
    # ----------------------------------------------------------------
    # A bill typed in the chat: read by the program (no model call), then confirmed as usual
    # ----------------------------------------------------------------
    typed_bill = parse_manual_bill(user_text)
    if typed_bill is not None:
        await present_bill(update, context, typed_bill, config.MANUAL_ENTRY_SOURCE, lang)
        return
    # ----------------------------------------------------------------
    # Normal conversation
    # ----------------------------------------------------------------
    logger.info("Message from %s: %s", chat_id, user_text)
    await context.bot.send_chat_action(chat_id=chat_id, action="typing")
    await answer_chat(update, context, user_text, lang)


async def analyse_file(update: Update, context: ContextTypes.DEFAULT_TYPE,
                       save_path: Path, lang: str, is_pdf: bool = False) -> None:
    """OCR a saved PDF or image, extract bill fields and ask the user to confirm."""
    chat_id = update.effective_chat.id
    filename = save_path.name
    add_log_context(file=filename)
    await context.bot.send_chat_action(chat_id=chat_id, action="typing")
    await update.message.reply_text(msg_analysing(lang))
    try:
        extract = extract_text_from_pdf if is_pdf else extract_text_from_image
        ocr_text = await asyncio.wait_for(asyncio.to_thread(extract, save_path), config.OCR_TOTAL_TIMEOUT_S)
        logger.info("OCR completed for %s (%d chars)", filename, len(ocr_text))
        if not ocr_text.strip():
            await update.message.reply_text(msg_ocr_failed(lang))
            return
        bill = await asyncio.to_thread(extract_bill_info, ocr_text)
        logger.info("Pending bill for user_id=%s: %s", update.effective_user.id, bill)
        await present_bill(update, context, bill, filename, lang)
    except TooManyPagesError as e:
        logger.warning("Rejected %s: %s", filename, e)
        save_path.unlink(missing_ok=True)
        await update.message.reply_text(msg_too_many_pages(lang))
    except ImageTooLargeError as e:
        logger.warning("Rejected %s: %s", filename, e)
        save_path.unlink(missing_ok=True)
        await update.message.reply_text(msg_image_too_large(lang))
    except TimeoutError:
        logger.error("OCR timed out for %s", filename)
        await update.message.reply_text(msg_ocr_timeout(lang))
    except Exception as e:
        logger.error("OCR/extraction failed for %s: %s", filename, e)
        await update.message.reply_text(msg_ocr_error(lang))


@guard_errors
async def handle_image(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles photos sent compressed via Telegram (filters.PHOTO)."""
    chat_id = update.effective_chat.id
    caption = update.message.caption or ""
    photo = update.message.photo[-1]  # highest resolution
    lang = await asyncio.to_thread(ensure_language_set, context.user_data, caption or "hello")
    if photo.file_size and photo.file_size > config.MAX_FILE_BYTES:
        await update.message.reply_text(msg_file_too_large(lang))
        return
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = uuid.uuid4().hex[:8]
    filename = f"{timestamp}_{unique_id}_{photo.file_id}.jpg"
    save_path = config.UPLOAD_DIR / filename

    file = await context.bot.get_file(photo.file_id)
    await file.download_to_drive(save_path)

    logger.info("Image saved from %s → %s (caption: %r)", chat_id, save_path, caption)
    await update.message.reply_text(msg_image_saved(filename, lang))
    await submit_file(update, context, save_path, lang, is_pdf=False)


@guard_errors
async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles PDFs and images sent as files (filters.Document.PDF | filters.Document.IMAGE)."""
    chat_id = update.effective_chat.id
    document = update.message.document
    caption = update.message.caption or ""
    lang = await asyncio.to_thread(ensure_language_set, context.user_data, caption or "hello")

    if document.mime_type not in config.SUPPORTED_DOCUMENT_TYPES:
        await update.message.reply_text(msg_unsupported_file(lang))
        return

    if document.file_size and document.file_size > config.MAX_FILE_BYTES:
        await update.message.reply_text(msg_file_too_large(lang))
        return
    extension = config.SUPPORTED_DOCUMENT_TYPES[document.mime_type]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = uuid.uuid4().hex[:8]
    filename = f"{timestamp}_{unique_id}_{safe_upload_name(document.file_name, extension)}"
    save_path = config.UPLOAD_DIR / filename
    if save_path.resolve().parent != config.UPLOAD_DIR.resolve():
        logger.error("Rejected upload path outside upload dir: %s", save_path)
        return

    file = await context.bot.get_file(document.file_id)
    await file.download_to_drive(save_path)

    logger.info("Document saved from %s → %s (caption: %r)", chat_id, save_path, caption)
    await update.message.reply_text(msg_file_saved(filename, lang))

    await submit_file(update, context, save_path, lang,
                      is_pdf=document.mime_type == "application/pdf")


async def handle_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Unhandled exception", exc_info=context.error)

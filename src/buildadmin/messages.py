"""User-facing messages. The texts live in translations.py."""

from . import config
from .bills import Problem
from .translations import bill_type_name, t



def msg_file_saved(filename: str, lang: str) -> str:
    return t("file_saved", lang, filename=filename)


def msg_analysing(lang: str) -> str:
    return t("analysing", lang)


def msg_ocr_failed(lang: str) -> str:
    return t("ocr_failed", lang)


def msg_ocr_error(lang: str) -> str:
    return t("ocr_error", lang)


def msg_unsupported_file(lang: str) -> str:
    return t("unsupported_file", lang)


def msg_image_saved(filename: str, lang: str) -> str:
    return t("image_saved", lang, filename=filename)


def _bill_params(bill: dict, lang: str) -> dict:
    return {**bill, "bill_type": bill_type_name(bill["bill_type"], lang)}


def msg_bill_summary(bill: dict, lang: str) -> str:
    return t("bill_summary", lang, **_bill_params(bill, lang))


def msg_confirmation(lang: str) -> str:
    return t("confirmation", lang)


def msg_saved_ok(bill: dict, csv_name: str, lang: str) -> str:
    return t("saved_ok", lang, csv_name=csv_name, **_bill_params(bill, lang))


def msg_duplicate(bill: dict, csv_name: str, lang: str) -> str:
    return t("duplicate", lang, csv_name=csv_name, **_bill_params(bill, lang))


def msg_validation_warning(problems: list, lang: str) -> str:
    lines = "\n".join(
        f"• {p.render(lang) if isinstance(p, Problem) else p}" for p in problems)
    return t("validation_warning", lang, problems=lines)


def msg_file_too_large(lang: str) -> str:
    return t("file_too_large", lang, max_mb=config.MAX_FILE_MB)


def msg_too_many_pages(lang: str) -> str:
    return t("too_many_pages", lang, max_pages=config.MAX_PDF_PAGES)


def msg_image_too_large(lang: str) -> str:
    return t("image_too_large", lang)


def msg_ocr_timeout(lang: str) -> str:
    return t("ocr_timeout", lang)


def msg_file_queued(filename: str, position: int, lang: str) -> str:
    return t("file_queued", lang, filename=filename, position=position)


def msg_queue_full(lang: str) -> str:
    return t("queue_full", lang, max_files=config.MAX_QUEUED_FILES)


def msg_next_file(filename: str, lang: str) -> str:
    return t("next_file", lang, filename=filename)


def msg_pending_reminder(lang: str) -> str:
    return t("pending_reminder", lang)


def msg_pending_expired(lang: str) -> str:
    return t("pending_expired", lang, hours=config.PENDING_EXPIRY_HOURS)


def msg_cancelled(lang: str) -> str:
    return t("cancelled", lang)


def msg_nothing_to_cancel(lang: str) -> str:
    return t("nothing_to_cancel", lang)


# Static (not LLM-translated) because it is used when the LLM itself may be unavailable.
UNAVAILABLE_TEXT = (
    "⚠ Ο βοηθός δεν είναι διαθέσιμος αυτή τη στιγμή. Δοκιμάστε ξανά αργότερα.\n"
    "⚠ The assistant is temporarily unavailable. Please try again later."
)


def unavailable_text(user_data: dict) -> str:
    """Notice in the user's stored language, or the bilingual text if none is stored."""
    lang = user_data.get(config.PREFERRED_LANG_KEY)
    return t("unavailable", lang) if lang else UNAVAILABLE_TEXT

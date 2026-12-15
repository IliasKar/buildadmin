"""Entry point: configuration from the environment, handler registration and polling."""
import logging
import os

from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    PicklePersistence,
    filters,
)

from . import config
from .handlers import (
    cancel,
    handle_document,
    handle_error,
    handle_image,
    handle_message,
    reset,
    start,
)

logger = logging.getLogger(__name__)


def setup_logging() -> None:
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO,
    )
    # httpx logs full request URLs at INFO level, which include the bot token.
    logging.getLogger("httpx").setLevel(logging.WARNING)


def parse_allowed_ids(raw: str | None) -> set[int]:
    """Parse a comma-separated list of Telegram user IDs. Raises ValueError on bad input."""
    ids = {int(part) for part in (raw or "").split(",") if part.strip()}
    return ids


async def deny(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log and silently ignore messages from users who are not on the allow-list."""
    user = update.effective_user
    logger.warning("Ignored message from unauthorized user_id=%s", user.id if user else None)


def main() -> None:
    setup_logging()
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN environment variable is not set")
    try:
        allowed_ids = parse_allowed_ids(os.environ.get("TELEGRAM_ALLOWED_IDS"))
    except ValueError:
        raise SystemExit("TELEGRAM_ALLOWED_IDS must be a comma-separated list of numeric Telegram user IDs")
    if not allowed_ids:
        raise SystemExit("TELEGRAM_ALLOWED_IDS is not set. Provide the Telegram user IDs allowed to use the bot")
    allowed = filters.User(user_id=allowed_ids)
    try:
        config.ensure_data_dirs()
    except OSError as e:
        raise SystemExit(f"Cannot use the data directory {config.DATA_DIR}: {e}")
    logger.info("Data directory: %s", config.DATA_DIR)
    persistence = PicklePersistence(filepath=config.PERSISTENCE_FILE)
    app = ApplicationBuilder().token(token).persistence(persistence).build()
    app.add_handler(CommandHandler("start", start, filters=allowed))
    app.add_handler(CommandHandler("reset", reset, filters=allowed))
    app.add_handler(CommandHandler("cancel", cancel, filters=allowed))
    app.add_handler(MessageHandler(allowed & filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(MessageHandler(allowed & filters.PHOTO, handle_image))
    app.add_handler(MessageHandler(allowed & (filters.Document.PDF | filters.Document.IMAGE), handle_document))
    app.add_handler(MessageHandler(~allowed, deny))
    app.add_error_handler(handle_error)
    logger.info("ThirorosBot is running for %d authorized user(s)...", len(allowed_ids))
    app.run_polling()


if __name__ == "__main__":
    main()

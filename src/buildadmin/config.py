"""Settings, limits and constants. Everything that can be changed with an environment variable is here."""

import os
from pathlib import Path




def resolve_data_dir(value: str | None) -> Path:
    """Directory that holds all runtime data (uploads, CSV files, state, LLM log).
    `value` is BUILDADMIN_DATA_DIR: `~` is expanded and a relative path is taken from the
    current directory. Without a value the current directory is used."""
    base = Path(value).expanduser() if value else Path.cwd()
    return base.resolve()


DATA_DIR = resolve_data_dir(os.environ.get("BUILDADMIN_DATA_DIR"))
UPLOAD_DIR = DATA_DIR / "uploads"
EXPENSES_DIR = DATA_DIR / "building_expenses"
PERSISTENCE_FILE = DATA_DIR / "bot_persistence.pkl"


def ensure_data_dirs() -> None:
    """Create the data directories, readable only by the owner. Existing directories keep
    their permissions. Raises OSError if a directory cannot be created or written to.
    This runs at startup, never on import."""
    for directory in (DATA_DIR, UPLOAD_DIR, EXPENSES_DIR):
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        if not os.access(directory, os.W_OK | os.X_OK):
            raise PermissionError(f"{directory} is not writable")


CSV_HEADERS = ["id", "bill_type", "issuer", "issue_date", "amount", "source_file", "recorded_at"]

# Number of fields in a bill record, used to validate "a; b; c; d" corrections.
BILL_FIELD_COUNT = 4

BILL_TYPES = (
    "electricity", "water", "gas", "petrol",
    "maintenance", "insurance", "cleaning", "elevator", "other",
)

BILL_TYPES_TEXT = ", ".join(BILL_TYPES)

MAX_ISSUER_LENGTH = 100


def _env_int(name: str, default: int, minimum: int = 1) -> int:
    """Read an integer setting from the environment (at least `minimum`), falling back to default."""
    try:
        value = int(os.environ.get(name, default))
    except ValueError:
        return default
    return value if value >= minimum else default


# PostgreSQL (the `db` service). The bot reaches it on the host network, with the same account
# and password as the db service (POSTGRES_PASSWORD).
DB_HOST = os.environ.get("DB_HOST") or "127.0.0.1"
DB_PORT = _env_int("DB_PORT", 5432)
DB_NAME = os.environ.get("DB_NAME") or "buildadmin"
DB_USER = os.environ.get("DB_USER") or "buildadmin"
DB_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "")
DB_CONNECT_TIMEOUT_S = _env_int("DB_CONNECT_TIMEOUT_S", 3)
DB_STATEMENT_TIMEOUT_S = _env_int("DB_STATEMENT_TIMEOUT_S", 10)

# Invoice types of the costs table, and the bot's bill type each one stands for
INVOICE_TYPE_BILL_TYPE = {
    "cleaning costs": "cleaning",
    "electric power": "electricity",
    "gas": "gas",
    "maintenance costs": "maintenance",
    "water": "water",
    "Others": "other",
}
INVOICE_TYPE_NAMES = tuple(INVOICE_TYPE_BILL_TYPE)
# At most this many bills are listed in one answer (Telegram messages are limited to 4096 characters)
QUERY_ROW_LIMIT = _env_int("QUERY_ROW_LIMIT", 30)

# Accepted bill dates: from this many months before today up to today (inclusive).
BILL_DATE_WINDOW_MONTHS = _env_int("BILL_DATE_WINDOW_MONTHS", 6)

# Resource limits (override with environment variables)
MAX_FILE_MB = _env_int("MAX_FILE_MB", 10)

MAX_FILE_BYTES = MAX_FILE_MB * 1024 * 1024

MAX_PDF_PAGES = _env_int("MAX_PDF_PAGES", 5)

MAX_IMAGE_PIXELS = _env_int("MAX_IMAGE_PIXELS", 25_000_000)

MAX_RENDER_SIDE_PX = _env_int("MAX_RENDER_SIDE_PX", 3000)

# Ollama server and model used for chat, bill extraction and corrections.
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL") or "http://localhost:11434"
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL") or "gemma4"

LLM_TIMEOUT_S = _env_int("LLM_TIMEOUT_S", 300)

OCR_PAGE_TIMEOUT_S = _env_int("OCR_PAGE_TIMEOUT_S", 60)

OCR_TOTAL_TIMEOUT_S = _env_int("OCR_TOTAL_TIMEOUT_S", 300)

# LLM call log (JSON Lines). Set LLM_LOG_CONTENT=off to log only sizes, timings and ids.
LLM_LOG_DIR = Path(os.environ.get("LLM_LOG_DIR") or DATA_DIR / "llm_logs")

LLM_LOG_CONTENT = os.environ.get("LLM_LOG_CONTENT", "on").strip().lower() not in ("off", "0", "false", "no")

LLM_LOG_RETENTION_DAYS = _env_int("LLM_LOG_RETENTION_DAYS", 30)

LLM_LOG_MAX_CHARS = _env_int("LLM_LOG_MAX_CHARS", 20000)

# A bill waiting for confirmation is discarded after this many hours without activity.
PENDING_EXPIRY_HOURS = _env_int("PENDING_EXPIRY_HOURS", 24)

# Files uploaded while a bill is waiting for confirmation are queued (per user).
MAX_QUEUED_FILES = _env_int("MAX_QUEUED_FILES", 5)

QUEUE_KEY = "file_queue"

# Value of source_file for a bill that was typed in the chat instead of sent as a file
MANUAL_ENTRY_SOURCE = "manual entry"

# Chat memory: exchanges (user message + reply) sent to the model with each chat message.
# 0 switches the memory off. The history expires after this many hours without chat.
CHAT_HISTORY_KEY = "chat_history"
CHAT_HISTORY_TURNS = _env_int("CHAT_HISTORY_TURNS", 4, minimum=0)
CHAT_HISTORY_MAX_CHARS = _env_int("CHAT_HISTORY_MAX_CHARS", 3000)
CHAT_HISTORY_EXPIRY_HOURS = _env_int("CHAT_HISTORY_EXPIRY_HOURS", 12)

PENDING_BILL_KEY = "pending_bill"

PREFERRED_LANG_KEY = "preferred_language"

DEFAULT_LANGUAGE = "Greek"

SUPPORTED_LANGUAGES = {
    "English", "German", "French", "Italian",
    "Portuguese", "Hindi", "Spanish", "Thai", "Greek", "Chinese",
}

SUPPORTED_DOCUMENT_TYPES = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/tiff": ".tiff",
    "image/webp": ".webp",
}

# BuildAdmin Telegram Bot

A Telegram bot (ThirorosBot) that connects building administrators with residents and tenants.
It answers questions with a local LLM and reads uploaded bills (PDF) with OCR. After the admin confirms the data, it stores each bill in a monthly CSV file.

## Requirements

Python packages are declared in `pyproject.toml`. Two external tools are also required, and pip cannot install them.

### 1. Tesseract OCR (local installation)

Tesseract reads the text from uploaded PDFs. Install it with the language packs the bot uses (English, Greek, German, French, Italian, Portuguese, Spanish):

```bash
sudo apt-get install -y tesseract-ocr \
    tesseract-ocr-ell tesseract-ocr-deu tesseract-ocr-fra \
    tesseract-ocr-ita tesseract-ocr-por tesseract-ocr-spa
```

Check the installation:

```bash
tesseract --list-langs
```

The output should include `eng`, `ell`, `deu`, `fra`, `ita`, `por` and `spa`.

### 2. Ollama (local installation) and the gemma4 model

The bot runs the LLM locally through [Ollama](https://ollama.com). It talks to Ollama at `http://localhost:11434`.

Install Ollama:

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

Download the model the bot uses:

```bash
ollama pull gemma4
```

Check that Ollama is running and the model is available:

```bash
ollama list
```

`gemma4` is used for conversation, language detection, translation of system messages, and extraction of bill data from OCR text. Ollama must be running before you start the bot.

## Setup

```bash
uv sync            # or: python -m venv .venv && .venv/bin/pip install -e .
```

## Run

Configure the bot with two environment variables, then start it:
- `TELEGRAM_BOT_TOKEN`: the bot token from BotFather.
- `TELEGRAM_ALLOWED_IDS`: comma-separated numeric Telegram user IDs allowed to use the bot (get yours from @userinfobot). The bot refuses to start without it, and ignores messages from everyone else.
```bash
export TELEGRAM_BOT_TOKEN=<your token>
export TELEGRAM_ALLOWED_IDS=<id1>,<id2>
uv run buildadmin
```
Optional settings (environment variables, defaults in brackets):
| Variable | Meaning |
|---|---|
| `OLLAMA_BASE_URL` (`http://localhost:11434`) | Address of the Ollama server |
| `OLLAMA_MODEL` (`gemma4`) | Model used for chat, bill extraction and corrections |
| `BUILDADMIN_DATA_DIR` (the current directory) | Where all runtime data is stored (see Data locations) |
| `BILL_DATE_WINDOW_MONTHS` (6) | Bills are accepted if dated within this many months before today, up to today |
| `MAX_FILE_MB` (10) | Maximum size of an uploaded file |
| `MAX_PDF_PAGES` (5) | PDFs with more pages are rejected |
| `MAX_IMAGE_PIXELS` (25000000) | Larger images are rejected |
| `MAX_RENDER_SIDE_PX` (3000) | Longest side of a rendered PDF page |
| `OCR_PAGE_TIMEOUT_S` (60), `OCR_TOTAL_TIMEOUT_S` (300) | OCR time limits per page and per document |
| `LLM_TIMEOUT_S` (300) | Time limit for each call to Ollama |
| `LLM_LOG_DIR` (`llm_logs/` in the data directory) | Where the LLM call log is written |
| `LLM_LOG_CONTENT` (on) | `off` logs only sizes, timings and ids, not the prompts and answers |
| `LLM_LOG_RETENTION_DAYS` (30) | Daily log files kept |
| `LLM_LOG_MAX_CHARS` (20000) | Longer prompts or answers are cut in the log (the original length is recorded) |
| `CHAT_HISTORY_TURNS` (4) | Earlier exchanges sent to the model with each chat message. `0` switches the chat memory off |
| `CHAT_HISTORY_MAX_CHARS` (3000) | Character limit of the remembered conversation |
| `CHAT_HISTORY_EXPIRY_HOURS` (12) | The remembered conversation is forgotten after this many hours without chat |
| `PENDING_EXPIRY_HOURS` (24) | A bill waiting for confirmation is discarded after this many hours without activity |
| `MAX_QUEUED_FILES` (5) | Files a user can have waiting while a bill is pending |
## Bill data
The bot extracts four fields from a bill, shows them, and saves the bill only after the user confirms.
| Field | Rule |
|---|---|
| Bill type | One of: electricity, water, gas, petrol, maintenance, insurance, cleaning, elevator, other (anything else becomes `other`) |
| Issuer | Name only, without text in parentheses. Empty if not found |
| Issue date | Stored as `YYYY-MM-DD`. Must be within the accepted period (see `BILL_DATE_WINDOW_MONTHS`) |
| Amount | A number, negative values allowed. Stored with two decimals and a dot |
If a field fails validation, the bot lists the problems and does not save until the data is corrected.
To correct a bill, reply with free text (for example "change the date to 11/11/2026") or with a full list separated by semicolons: `type; issuer; date; amount`. Reply `ok` to save. A bill that already exists in any monthly file is not saved twice.
While a bill waits for confirmation, unrelated chat messages are answered normally and the bill stays pending. The assistant knows the pending bill's data, so the administrator can ask questions about it, and how many more files are queued. Files sent in the meantime are queued and analysed one at a time, after the current bill is confirmed or cancelled.

## Docker
The bot can run as a container. Ollama stays on the host: the container shares the host network, so it reaches Ollama at `localhost:11434` like the plain installation does. Tesseract and its language packs are inside the image.

Requirements: Docker with Compose, and Ollama running on the host with the model pulled (`ollama pull gemma4`).

```bash
cp .env.example .env && chmod 600 .env    # then fill in TELEGRAM_BOT_TOKEN and TELEGRAM_ALLOWED_IDS
docker compose up -d --build              # build the image and start the bot
docker compose logs -f                    # follow the console output
docker compose down                       # stop
```

- **Data** is stored in `./data` on the host (mounted as `/data`). It is created owner-only. The container runs as uid/gid 1000, so if your user is different set `BUILDADMIN_UID` and `BUILDADMIN_GID` in `.env` (see `id -u` and `id -g`).
- **Moving existing data** from a plain installation: stop the bot, then run `mv uploads building_expenses llm_logs bot_persistence.pkl data/` from the project folder (only the ones that exist).
- **Settings** are the environment variables listed above. Put them in `.env`. The token is never part of the image.
- **Time zone** is `Europe/Athens` (change `TZ` in `compose.yaml`). It matters because the bill date check uses today's date.
- **Hardening:** read-only root filesystem, no extra capabilities, `no-new-privileges`, log rotation (3 files of 10 MB).
- **Tests inside the image:** `docker build --target test .`
- **Update** after changing the code: `docker compose up -d --build`.
- **Docker Desktop** (Windows or macOS): host networking works differently there. Remove `network_mode: host` from `compose.yaml` and set `OLLAMA_BASE_URL=http://host.docker.internal:11434` in `.env`. Ollama must then listen on an address the container can reach.

## Languages
The bot chats with an LLM in English, German, French, Italian, Portuguese, Hindi, Spanish, Thai, Greek and Chinese. Fixed messages (the `/start` welcome, `/reset`, confirmations, warnings, errors and the upload instructions) come from `src/buildadmin/translations.py`, not from the LLM, so they are instant and always worded the same. A language or message missing from that file falls back to English. Chinese is supported for chat only, not for OCR.
When an administrator writes in chat that they want to upload a bill, the assistant answers with fixed instructions (accepted file types, size and page limits) instead of starting a conversation. Files can also be sent directly at any time. PDF, JPG and PNG are advertised; TIFF and WEBP are accepted too.
## Chat memory
The assistant remembers the last few exchanges of the conversation, so follow-up questions work. Only ordinary chat is remembered: the administrator's messages and the replies they saw. Bill confirmations, corrections and warnings are not. The memory is stored in the saved session state (`bot_persistence.pkl`), survives restarts, expires after 12 hours without chat, and is cleared by `/start` and `/reset`. The prompts, including the remembered messages, appear in the LLM call log (set `LLM_LOG_CONTENT=off` to hide the text there). Only the chat call uses the memory; bill extraction, corrections and intent detection do not.

## LLM call log
Every call to the model is written to `llm_logs/llm_calls.jsonl`, one JSON object per line, with a new file each day. Each record has:
- `purpose`: `chat`, `extract_bill`, `correct_bill`, `intent` or `detect_language`
- `messages` (the prompt sent) and `response`
- `status` (`ok` or `error`, with `error_type` and `error`), `latency_ms`, `tokens_in`, `tokens_out`
- Ollama timings: `ollama_total_ms`, `ollama_load_ms`, `ollama_prompt_eval_ms`, `ollama_eval_ms`
- `update_id`, `user_id` and `file`, to follow one bill from upload to CSV row

The console shows one line per call without any content. The log contains bill text and chat messages, so it is created with owner-only permissions and listed in `.gitignore`. Examples:
```bash
tail -f llm_logs/llm_calls.jsonl | jq -c '{purpose, latency_ms, tokens_in, tokens_out}'
jq -c 'select(.purpose=="extract_bill") | {file, response: .response.text}' llm_logs/llm_calls.jsonl
```

## Project layout
| File (`src/buildadmin/`) | Purpose |
|---|---|
| `bot.py` | Entry point (`uv run buildadmin` or `python -m buildadmin`): reads the settings, registers the handlers, starts polling |
| `handlers.py` | Telegram handlers, the pending bill, the file queue and expiry |
| `assistant.py` | Prompts, the Ollama client and everything that calls the LLM |
| `bills.py` | Bill rules without I/O: normalising, validation, amounts and dates |
| `storage.py` | Monthly CSV files, duplicate detection, upload file names |
| `ocr.py` | Text extraction from PDFs and images, with limits |
| `messages.py` | User-facing messages, built from `translations.py` |
| `translations.py` | The fixed texts in all languages |
| `llm_log.py` | The LLM call log |
| `config.py` | Settings, limits and constants |

Container files in the project folder: `Dockerfile`, `compose.yaml`, `.dockerignore` and `.env.example` (see Docker).

Guidance for contributors and AI assistants (rules the code depends on, how changes are made) is in `.kiro/steering/buildadmin.md`.

Tests are in `tests/`, one file per module. Run them with `uv run pytest`.

## Data locations
All runtime data lives in one data directory: the directory the bot is started from, or `BUILDADMIN_DATA_DIR` if that is set (`~` and relative paths are allowed). The directories are created on startup, readable only by the owner, and the bot logs the data directory it uses. Start the bot from the same place every time, or set `BUILDADMIN_DATA_DIR`, for example in a `systemd` unit or a container. Otherwise it will use a new empty directory.
The data is private (bills, names, chat texts), so keep it out of version control. The repository `.gitignore` already covers these names.
| Path in the data directory | Content |
|---|---|
| `uploads/` | Files received from users (PDFs and images) |
| `building_expenses/` | Confirmed bills, one CSV per month: `{MM}_{YYYY}_building_expenses.csv` |
| `llm_logs/` | LLM call log (see above) |
| `bot_persistence.pkl` | Per-user state (preferred language, pending bill confirmation) |
## Bot commands

| Command | Action |
|---|---|
| `/start` | Welcomes the administrator, explains how to send bills, and clears that user's stored session state |
| `/cancel` | Discards the bill waiting for confirmation and continues with the next queued file |
| `/reset` | Clears the pending bill, the file queue, the chat memory and the stored language preference |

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
| `DB_HOST` (`127.0.0.1`), `DB_PORT` (5432), `DB_NAME` and `DB_USER` (`buildadmin`) | Where the bot finds PostgreSQL. The password is `POSTGRES_PASSWORD` |
| `DB_CONNECT_TIMEOUT_S` (3), `DB_STATEMENT_TIMEOUT_S` (10) | Database time limits |
| `QUERY_ROW_LIMIT` (30) | Bills listed in one answer |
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

**Typing a bill instead of sending a file.** The administrator can write the bill in the chat, in one message, in either of these shapes (the program reads it, the model is not involved, and it works in every supported language):
```
water; ΕΥΔΑΠ; 2026-11-22; 25,00
```
```
Bill type: water
Issuer: ΕΥΔΑΠ
Issue date: 2026-11-22
Amount: 25,00
```
The four labels are the ones the bot shows in its own summary, in the administrator's language, and you can send that summary back as it is. The bill type can be written in any supported language (`Νερό`, `Wasser`, `eau`, `水费`, …); anything not recognised becomes `other`, which the summary shows. At least three of the four fields must be given; a missing one is reported by the validation, and the bill can be completed with a correction. The bill then goes through the usual confirmation (`ok`, a correction, or `/cancel`) and is saved with the source `manual entry`. Asking the bot whether a bill can be typed gets a fixed, translated explanation of these two shapes.
To correct a bill, reply with free text (for example "change the date to 11/11/2026") or with a full list separated by semicolons: `type; issuer; date; amount`. Reply `ok` to save. A bill that already exists in any monthly file is not saved twice.
While a bill waits for confirmation, unrelated chat messages are answered normally and the bill stays pending. The assistant knows the pending bill's data, so the administrator can ask questions about it, and how many more files are queued. Files sent in the meantime are queued and analysed one at a time, after the current bill is confirmed or cancelled.

## Docker
The bot can run as a container. Ollama stays on the host: the container shares the host network, so it reaches Ollama at `localhost:11434` like the plain installation does. Tesseract and its language packs are inside the image.

Requirements: Docker with Compose, and Ollama running on the host with the model pulled (`ollama pull gemma4`).

```bash
cp .env.example .env && chmod 600 .env    # then fill in TELEGRAM_BOT_TOKEN, TELEGRAM_ALLOWED_IDS and POSTGRES_PASSWORD
docker compose up -d --build              # build the image and start the bot and the database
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

## Prototype tables (building data)
Tables for the building, written as CSV files that load straight into a database (PostgreSQL, see `db/schema.sql`). The data is prototype data: real names and shares from the building's list, invented values where something is missing (rows with invented values have `is_mock = true`).

```bash
BUILDADMIN_DATA_DIR=./data uv run python -m buildadmin.seed    # writes ./data/seed/*.csv
```

Input is read from the data directory, and so is the output. Both are private and git-ignored, so **never commit them**: `seed/source/apartments.tsv` (apartment, current owner or owners, tenant surname, thousandths, and optionally `owned_from`, `rented_from` and `apartment_status`), the optional `seed/source/ownership_history.tsv` and `seed/source/tenancy_history.tsv` (former owners and tenants, with end dates), `seed/source/maintenance.tsv`, `seed/source/admin.json`, and the bills saved by the bot in `building_expenses/`.

| Table | Content |
|---|---|
| `admins` | Administrators and their Telegram user name and numeric id |
| `apartments` | One row per apartment: owner, tenant, `cost_contribution` (the apartment's thousandths as a whole number, adds up to 1000) and its current `apartment_status` |
| `owners` | One row per ownership, with `ownership_share` (B2 has two owners with 50% each), `is_current_owner`, `owned_from` and `owned_until` |
| `tenants` | One row per tenancy, with `is_current_tenant`, `rented_from` and `rented_until` (first names are invented, only surnames are known) |
| `invoice_types` | Cleaning costs, electric power, gas, maintenance costs, water, Others, with issuer and the bot's `bill_type` |
| `costs` | Costs per month. Saved bills are real rows (the key is the bot's bill id), the other months are invented |
| `apartment_costs` | The monthly allocation: one row per apartment, month, year and cost name, with `cost_amount` split into `amount_tenant` and `amount_owner` (they must add up). Empty for now |
| `apartment_total_costs` | The same per apartment and month, as one `total_cost_amount`. Empty for now |
| `maintenance_companies` | Certified maintenance companies and their phone numbers |

`apartments.apartment_status` is `resident` (the owner lives there), `rented` (a tenant lives there), `empty` (nobody lives there), `not_contributing` (pays nothing; its costs are shared by the other apartments) or `closed` (not rented, the owner asked to close the gas heating; it counts half of its cost contribution). It is the current status only; the past statuses are not kept. `owners.is_occupant` says whether the owner lives there (for former owners it comes from an optional `is_occupant` column in `ownership_history.tsv`). Keys are 12-character hashes of the natural key. Costs are split per apartment, never per owner.

**Owner and tenant history.** When an owner changes, the old row stays (`is_current_owner = false`, `owned_until` set) and a new row is added. Only current owners count toward the 100% of an apartment, and the `apartments` table shows the current owner and tenant. The key of an owner or tenant is a hash of surname, first name, apartment and a period number (1 the first time this person is recorded for this apartment, 2 if they come back later), so it does not change when the flag flips or a date is filled in. The database enforces that `is_current_owner` is true exactly when `owned_until` is empty, that dates are in order, that nobody is a current owner twice in one apartment, and that an apartment has at most one current tenant. To find who owned an apartment on a date, use `owned_from <= date AND (owned_until IS NULL OR owned_until >= date)`; existing rows have an unknown `owned_from` until you fill it in.

The tables are loaded into the PostgreSQL container with `db/load_seed.sh` (see Database). Loading replaces the whole content, so run `seed` first: it reads the CSV copies, which restores the bills the bot saved.

## Database
PostgreSQL runs in its own container, the `db` service in `compose.yaml`: the official `postgres:18-alpine` image (PostgreSQL 18, UTF-8, Greek-aware sorting through ICU). The data is in the Docker volume `buildadmin_buildadmin-db`, so it survives stopping, re-creating and rebuilding the containers. The bot saves every confirmed bill to this database at once and answers questions about the bills from it (see Bills in the database).

- **Password:** set `POSTGRES_PASSWORD` in `.env` (a long random one; `.env.example` shows how). Docker Compose refuses to start without it.
- **Start:** `docker compose up -d db`. On first start the schema from `db/schema.sql` is applied. Check with `docker compose ps` (it should say `healthy`).
- **Load the prototype tables:** create the CSV files, then load them. The script empties the nine tables first (so once `apartment_costs` holds real data, do not run it without a dump) and loads everything in one transaction, so a bad file changes nothing:
```bash
BUILDADMIN_DATA_DIR=./data uv run python -m buildadmin.seed
db/load_seed.sh --yes
```
- **Look inside:** `docker compose exec db psql -U buildadmin -d buildadmin` (no password inside the container). From the host the address is `127.0.0.1:5432`, user and database `buildadmin`, and the password is required: `postgresql://buildadmin:<password>@127.0.0.1:5432/buildadmin`.
- **Access:** the port is published on `127.0.0.1` only, so nothing else on the network can reach it. The root filesystem is read-only, capabilities are dropped, and the server runs as the unprivileged `postgres` user.
- **Backup:** `docker compose exec -T db pg_dump -U buildadmin buildadmin > data/backups/building.sql` (the `data` folder is private and git-ignored; create `data/backups` first).
- **Updates:** `docker compose pull db && docker compose up -d db` installs the newest 18.x fixes. A new major version (19) needs a dump and restore.
- **Changing the schema:** `db/schema.sql` runs only when the database is first created. While the data is prototype data, recreate it: `docker compose rm -sf db`, `docker volume rm buildadmin_buildadmin-db`, `docker compose up -d db`, then load again (`seed` and `db/load_seed.sh --yes`). **This deletes everything in the database**; the bills the bot saved are restored from their CSV copies.
- The bot connects as the database superuser `buildadmin` with `POSTGRES_PASSWORD` (the `.env` file is passed to the bot container). That is acceptable for a prototype; a restricted database account for the bot is a later step.

### Bills in the database
When the administrator replies `ok`, the bot inserts the bill into the `costs` table (the duplicate check is the table's key) and then also appends it to the monthly CSV file as a backup copy. If the database cannot be reached, nothing is saved: the bot says so and keeps the bill pending, so `ok` can be sent again later. A failing CSV copy is only logged.

The `costs` table records who and when: `source_file` (the uploaded file, or `manual entry`), `recorded_at` and `recorded_by` (the Telegram user id).

**Questions.** The administrator can ask about the recorded bills in any supported language, for example *What are the bills of month September?* or *How much did we spend on electricity last month?* A single model call turns the question into a small request (`list_bills` or `total`, a month, and optionally one invoice type); the program checks it strictly, runs a fixed query and writes the answer itself. The model never writes SQL, and nothing it says goes into a query except as a checked value. Amounts are in euro, a list shows at most `QUERY_ROW_LIMIT` bills (the count and total always cover all of them), and a month without a year means the most recent such month that is not in the future. If no month can be determined, or the database is unavailable, a fixed message says so. All rows are included, sample data too. The administrator can also ask who the administrator of the building is now (*Ποιος είναι ο διαχειριστής της πολυκατοικίας τώρα;*): the query `list_admins` needs no month and answers with the name and Telegram username of every administrator marked active in the `admins` table (never the numeric Telegram id).

### Looking at the database in a browser (Adminer)
Adminer is a small web page for browsing and querying the database. It is off by default and starts only when asked for:
```bash
docker compose --profile tools up -d adminer     # start (also starts the database if needed)
docker compose --profile tools stop adminer      # stop
```
Open <http://localhost:8080/?pgsql=db> (this address preselects PostgreSQL and the server `db`) and log in with user `buildadmin`, database `buildadmin` and the `POSTGRES_PASSWORD` from `.env`. You will see the nine tables; click `costs` and then "Select data" to see the rows. The page is published on `127.0.0.1` only and the container is read-only with dropped capabilities. Addresses with `username=` in them only work after logging in.

A bill you confirm in the bot is in `costs` immediately; refresh the page to see it.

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
| `db.py` | PostgreSQL: saving bills and the fixed queries |
| `queries.py` | Strict checking of the model's data requests |
| `storage.py` | Saving a confirmed bill (database first, then the CSV copy), upload file names |
| `ocr.py` | Text extraction from PDFs and images, with limits |
| `messages.py` | User-facing messages, built from `translations.py` |
| `translations.py` | The fixed texts in all languages |
| `llm_log.py` | The LLM call log |
| `seed.py` | Prototype building tables as CSV files (temporary, see Prototype tables). The schema is in `db/schema.sql` |
| `config.py` | Settings, limits and constants |

Container files in the project folder: `Dockerfile`, `compose.yaml`, `.dockerignore` and `.env.example` (see Docker).

Guidance for contributors and AI assistants (rules the code depends on, how changes are made) is in `.kiro/steering/buildadmin.md`.

Tests are in `tests/`, one file per module. Run them with `uv run pytest`. No test can reach the real database: every test is pointed at a closed port, and the handler tests use an in-memory stand-in. Tests against a real PostgreSQL (in a scratch database that is dropped afterwards) run on request:
```bash
set -a; . ./.env; set +a
RUN_DB_TESTS=1 uv run pytest tests/test_db_integration.py
```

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

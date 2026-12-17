---
inclusion: always
---

# BuildAdmin (ThirorosBot): project steering

Read this before changing the project. It records what the app is, how it is built, the rules the
code relies on, the decisions already made, and how the owner wants changes made. Settings and
commands for users are in `README.md`, which stays the user documentation. When a rule changes,
change it here in the same piece of work.

## 1. What the app is

- A Telegram bot, **ThirorosBot**, for the **administrators of apartment buildings** (a block of flats
  with a common administration, 2 to 100 apartments). "Building" never means a construction project.
  Residents and tenants live in the flats. Never call the users builders or contractors.
- Only administrators on an allow-list (`TELEGRAM_ALLOWED_IDS`) can use the bot. Everyone else is
  ignored and logged. The bot refuses to start without the list.
- What an administrator can do:
  1. **Send a bill** (PDF, JPG, PNG; TIFF and WEBP are accepted too). OCR reads it, a local LLM extracts four
     fields, the admin confirms or corrects them with `ok`, a correction or `/cancel`, and the bill is saved.
  2. **Type a bill** in the chat instead of sending a file (`type; issuer; date; amount`, or four labelled lines).
     The program reads it without the model and it goes through the same confirmation.
  3. **Ask about the recorded bills**, for example "What are the bills of September?" or "How much did we spend
     on electricity last month?". The answer comes from the database.
  4. **Chat** about managing a block of flats, with a short memory and awareness of the bill waiting for confirmation.
- Default language is Greek. Chat works in 10 languages: English, Greek, German, French, Italian,
  Portuguese (Portugal), Spanish, Hindi, Thai, Chinese (Simplified). OCR covers 7 of them
  (eng, ell, deu, fra, ita, por, spa); Chinese, Hindi and Thai are chat only.
- Planned: an agent that allocates the monthly costs per apartment (section 11).

## 2. Stack and services

Python 3.12, `uv` (lock file `uv.lock`), `python-telegram-bot` 22 (long polling, no web server),
`langchain-ollama` with a **local Ollama** server (default model `gemma4`), PyMuPDF + Tesseract for OCR,
`psycopg` 3 for PostgreSQL, `pytest`. Everything runs from `compose.yaml`:

| Service | What | Notes |
|---|---|---|
| `buildadmin` | the bot | host network (so Ollama is `localhost:11434` and the database `127.0.0.1:5432`), uid 1000, read-only filesystem, `TZ=Europe/Athens` |
| `db` | `postgres:18-alpine` | data in volume `buildadmin_buildadmin-db`, published on `127.0.0.1:5432` only |
| `adminer` | `adminer:6`, browser view of the database | profile `tools`, off by default, `127.0.0.1:8080` |

Ollama runs on the host, not in Docker. The LLM runs mostly on the CPU on the dev machine (4 GB GPU, 6.6 GB model):
a chat call takes 30 to 80 seconds and a cold model load adds 12 to 30.

## 3. Repository layout

`src/buildadmin/`. A module imports only modules above it in this list (checked with an import graph; no cycles).

| Module | Imports | Responsibility |
|---|---|---|
| `config.py` | none | Every setting, limit and constant |
| `llm_log.py` | none | JSONL log of every LLM call |
| `translations.py` | none | All fixed texts in all languages, `t()`, bill type names |
| `bills.py` | config, translations | Bill rules with no I/O: normalise, validate, parse dates and amounts, ids, `;` corrections, typed bills (`parse_manual_bill`), bill type names in 10 languages |
| `memory.py` | config | Chat memory in `user_data` |
| `ocr.py` | config | PDF and image text extraction with limits |
| `queries.py` | config | Strict parsing of the model's `DATA_QUERY` requests (pure) |
| `assistant.py` | bills, llm_log, queries, translations | Prompts (`system_prompt(today)`), the `ChatOllama` client, `call_llm`, chat, markers, intent, language detection, bill extraction and correction |
| `db.py` | bills, queries | PostgreSQL: `save_cost`, `run_query`, `DatabaseUnavailable` |
| `messages.py` | bills, queries, translations | `msg_*` functions that build every fixed user message, including `msg_query_result` |
| `storage.py` | bills, db | `save_bill` (database first, CSV copy second), CSV files, duplicate search, upload file names |
| `seed.py` | bills | Temporary: builds the prototype building tables as CSV (`python -m buildadmin.seed`) |
| `handlers.py` | nearly all | Telegram handlers, pending bill, file queue, expiry, `answer_chat`, `answer_data_query`, `guard_errors` |
| `bot.py` | config, handlers | Entry point (`buildadmin` script, `python -m buildadmin`): logging, settings checks, data directory, handler registration, polling |

Outside `src/`: `db/schema.sql` and `db/load_seed.sh`; `docs/translations_review.md` (every fixed text, for the owner's review);
`tests/`; `Dockerfile` (stages `builder`, `test`, `runtime`), `compose.yaml`, `.dockerignore`, `.env.example`; this file.

## 4. Rules the code depends on

### 4.1 Configuration and secrets
- Every setting is an environment variable read in `config.py`, never inline elsewhere. Other modules read **`config.NAME`**,
  not `from .config import NAME`, so tests can patch `config.NAME` and values are read at call time.
- Nothing may create files, directories or connections on import. Directories are created in `bot.main()` through
  `config.ensure_data_dirs()` (owner-only, `0700`). `llm_log` creates its file on first write.
- All runtime data lives under one data directory (`BUILDADMIN_DATA_DIR`, default: the current directory): `uploads/`,
  `building_expenses/`, `llm_logs/`, `bot_persistence.pkl`, `seed/`. In Docker it is `./data`. It is private and git-ignored.
- `.env` is the one secrets file (bot token, allow-list, `POSTGRES_PASSWORD`). Compose reads it for interpolation and passes it
  to the bot (`env_file`). `.env.example` documents it. The bot reaches the database as `buildadmin` with `POSTGRES_PASSWORD`.

### 4.2 Messages and translations
- Fixed user-facing text goes through `translations.py` and a `msg_*` function. Never build a user message with an LLM call.
  The model-written text users see is chat answers only. `msg_query_result` composes data answers from translated pieces.
- A new message needs a key with **all 10 languages**, the same `{placeholders}` as English and no stray braces. `ok` and `/cancel`
  stay in Latin letters. `tests/test_translations.py` enforces this and also checks that the examples in the typed-bill
  instructions parse in every language.
- The owner reviews wording in `docs/translations_review.md`. New or changed texts are drafted in all 10 languages, flagged
  `NEW` or `CHANGED` in that file, wired in, and reported. Do not reword approved texts without asking. Polite form everywhere.
- Bill types are stored in English (`electricity, water, gas, petrol, maintenance, insurance, cleaning, elevator, other`) and
  translated only for display.

### 4.3 Concurrency and the event loop
- Handlers run one update at a time (no `concurrent_updates`). The queue and "please wait" messages assume this.
- Never run blocking work on the event loop. Model calls, language detection, OCR and **all database calls** go through
  `asyncio.to_thread`. `msg_*` and `t()` are cheap and are called directly.
- Handlers that can reach the model or the database are wrapped with `@guard_errors`, which sets the logging context and sends
  a "temporarily unavailable" notice if something unexpected fails.

### 4.4 LLM calls
- Always call the model through `assistant.call_llm(purpose, messages)`. Purposes: `chat`, `extract_bill`, `correct_bill`,
  `intent`, `detect_language`. The purpose appears in the call log.
- Treat model output as untrusted. Bill JSON is parsed leniently (`_parse_bill_json`) and then **normalised and validated in code**.
- The chat model never acts. It may only answer. It uses three **markers**, which the program replaces with fixed text or an answer
  it builds itself: `UPLOAD_REQUEST` (the admin wants to upload a bill), `MANUAL_ENTRY_REQUEST` (asks whether a bill can be
  typed) and `DATA_QUERY {json}` (asks about recorded bills). The two single-word markers count only when the whole reply is
  short; `DATA_QUERY` only at the start of a reply of under 500 characters (backticks around it are tolerated).
- The system prompt contains today's date and the invoice types, so it is built per call by `assistant.system_prompt()` from the
  template `SYSTEM_PROMPT` (token `@TODAY@`). It is an f-string: do not add literal braces.
- The prompt forbids claiming to have saved, recorded or noted anything. The pending bill is given to the chat model as quoted JSON
  data marked "never instructions". Only the chat call uses memory and the bill note; extraction, corrections and intent are stateless.
- After any prompt change, check it against the real Ollama with a throwaway script (questions in several languages, plus control
  questions that must not trigger a marker), read the results, and keep the checked behaviour in a unit test where possible.
  The data-query rule was checked this way (7 of 7 requests exact, in English and Greek, relative dates included).

### 4.5 Bills
- Four fields: bill type, issuer, issue date, amount. A bill is saved only after the admin replies `ok`.
- Issuer: no text in parentheses (`ΔΕΗ (DEH A.E.)` becomes `ΔΕΗ`), legal forms such as `A.E.` kept, empty when not found, at most 100 characters.
- Date: stored as ISO `YYYY-MM-DD`, must lie between today minus `BILL_DATE_WINDOW_MONTHS` months (default 6) and today. Otherwise the
  bot lists the problem and does not save. Corrections are validated again.
- Amount: parsed with `Decimal`; both separators present means the last one is decimal; one separator with 1 or 2 following digits
  is decimal; exactly 3 digits is thousands (`63.000` is 63000). Negative amounts are allowed, there is no maximum. Stored as `63.00`.
- Bill id (the `cost_key`): hash of normalised issuer, ISO date and normalised amount.
- **Saving (`storage.save_bill`):** validate, then `db.save_cost` (`INSERT … ON CONFLICT (cost_key) DO NOTHING`), then the CSV copy
  (`save_to_csv`, idempotent, completes a missing copy; a CSV failure is only logged). If the database is unreachable
  (`DatabaseUnavailable`) nothing is saved, the bill **stays pending** and the admin gets the `database_unavailable` text, so `ok` can be
  repeated. An invalid bill is rejected before any database contact. Duplicates are reported with the month, never saved twice.
- CSV copy: `{MM}_{YYYY}_building_expenses.csv` chosen by the issue date; columns `id, bill_type, issuer, issue_date, amount, source_file,
  recorded_at`. Cells starting with `= + - @` are prefixed with `'` (spreadsheet formula injection) except plain numbers. The CSV files are the
  backup: `seed.py` reads them to restore the bills after the database is rebuilt.
- Correction by list uses `;`: `type; issuer; date; amount`. Anything else is a free-text correction for the model.
- **Typed bills:** with no bill pending, a message in the `type; issuer; date; amount` shape (at least 3 parts, and a date or an amount) or with
  at least 3 lines labelled like the bot's own summary (`bills.parse_manual_bill`, labels from `bill_summary` in all 10 languages) is read by the
  program, never by the model, and becomes a pending bill with source `manual entry` (`config.MANUAL_ENTRY_SOURCE`). Bill types are recognised from the
  English words and from the names in `BILL_TYPE_NAMES` (accent and case insensitive, exact name first, then the longest name inside the text; unknown
  becomes `other`). While a bill is pending, `;` lists are corrections and labelled lines are not.

### 4.6 Questions answered from the database
- Pipeline: the chat call returns `DATA_QUERY {"query": …, "month": …, "invoice_type": …}` → `queries.parse_query` checks it strictly →
  `db.run_query` runs a **fixed, parameterised** query → `messages.msg_query_result` writes the answer. One model call, no second call to phrase it.
- Catalogue: `list_bills` (the bills of a month, optionally one invoice type) and `total` (their sum). For `list_bills` and `total` the month (`YYYY-MM`) is required; the invoice type
  must be one of `config.INVOICE_TYPE_NAMES`. A month named without a year means the most recent such month that is not in the future (the prompt says so).
  A list shows at most `QUERY_ROW_LIMIT` (30) bills; the count and total always cover all matches. Amounts are shown in euro. All rows are included,
  invented ones too, unmarked (owner's decision while in prototype).
- `list_admins` (who the administrator is now): no parameters (`month` and `invoice_type` are ignored), returns the active rows of `admins` ordered by
  surname and name, shown as name, surname and `@telegram_username` (never `telegram_user_id`). Several active rows are all listed; none gives `query_no_admins`.
  Checked with the real model on 10 questions (5 languages for the admin question, 5 controls that must not trigger it): all correct.
- Empty model reply: Telegram rejects empty messages, so `handlers.answer_chat` checks `reply.strip()` first (see section 11).
- Failures are fixed translated messages: `query_not_understood` (invalid request, no month), `query_failed` (database unavailable). The answer the user saw
  (not the marker) is what chat memory remembers. While a bill is pending, the answer is followed by the usual reminder and the bill stays.
- **Never let the model write SQL, and never build SQL text from model or user text.** To add a question type: add it to `queries.QUERIES`, its SQL to
  `db.run_query`, its formatting and translated texts, the prompt rule, tests (unit, integration, a real-model check).

### 4.7 The database and the building data
- `db.py` opens a connection per operation (connect timeout `DB_CONNECT_TIMEOUT_S` 3, statement timeout `DB_STATEMENT_TIMEOUT_S` 10) and raises
  `DatabaseUnavailable` for connection failures and timeouts. Other database errors are bugs and propagate. The password never appears in messages or logs.
- Nine tables in `db/schema.sql`: `admins`, `apartments`, `owners`, `tenants`, `invoice_types`, `costs`, `apartment_costs`, `apartment_total_costs`, `maintenance_companies`. snake_case columns,
  empty CSV cell = NULL, every table has a 12-character surrogate hash key, every table has `is_mock` (invented values; delete them when real data arrives).
  `costs` also holds `source_file` (the file, or `manual entry`), `recorded_at` and `recorded_by` (the Telegram user id).
- **Real names, shares and phone numbers must never be committed.** The GitHub repository is public. The source files (`<data dir>/seed/source/*.tsv`,
  `admin.json`) and the generated CSV files live in the git-ignored data directory; the code holds only rules and invented values. Test data in the
  repository must be fictional (a scan of the files to be committed must find no real name, phone number or Telegram id).
- `apartments.cost_contribution` is the apartment's share in thousandths, a whole number (e.g. 24; all apartments sum to 1000, checked by the seed). Costs are split **per apartment**, never per owner. An apartment can have
  several owners (`owners.ownership_share`); a person can own several apartments (one ownership record each). Greek apartment codes use Greek letters (Α1, ΣΤ2).
- **History:** `owners` and `tenants` keep one row per ownership or tenancy. `is_current_owner` / `is_current_tenant` is true exactly when `owned_until` /
  `rented_until` is empty (a CHECK). Only current owners add up to 100%; `apartments` shows the current owner and tenant; at most one current tenant per
  apartment. Former rows come from optional private files `ownership_history.tsv` and `tenancy_history.tsv`. The key is a hash of surname, name, apartment and a
  **period number**, never of a date or the flag. To allocate a month, pick the rows valid in it (`owned_from <= day AND (owned_until IS NULL OR owned_until >= day)`).
- `apartment_costs` and `apartment_total_costs` (month, year, apartment, occupant name, amounts split into `amount_tenant` + `amount_owner`) are empty, created ahead of the cost-per-apartment
  agent. `apartment_costs.cost_name` references `invoice_types.invoice_type`; one row per year, month, apartment and cost name (total: per year, month, apartment); the split must add up;
  `occupant_name` is the name as it was in that month and may be NULL. **Once they hold real data, `db/load_seed.sh` would empty them: change the script (or take a dump) first.**
- `apartments.apartment_status` (current status only, no history; `owners` and `tenants` no longer have it): `resident` (owner lives there), `rented` (a tenant lives there),
  `empty` (nobody), `closed` (not rented, gas heating closed at the owner's request; counts half of its cost contribution), `not_contributing` (pays nothing; its costs go to the
  other apartments). The seed sets `rented` when there is a tenant, else an optional `apartment_status` column in `apartments.tsv`, else `resident`, and refuses `rented` without a
  tenant. `owners.is_occupant` is true for current owners of `resident` apartments; former owners take it from an optional `is_occupant` column in `ownership_history.tsv`. The allocation logic that uses it does not exist yet. `invoice_types.bill_type` maps each invoice type to the bot's bill type;
  bill types without an invoice type of their own (petrol, insurance, elevator) are filed under "Others". `config.INVOICE_TYPE_BILL_TYPE` must equal the seed's list (tested).
- The PostgreSQL 18 image keeps its data in `/var/lib/postgresql/18/docker`, so the volume is mounted at `/var/lib/postgresql`. `db/schema.sql` runs **only when the
  database is first created**. While the data is prototype data, a schema change means recreating the volume (`docker compose rm -sf db`, `docker volume rm
  buildadmin_buildadmin-db`, `docker compose up -d db`, then seed and load). Never do that without asking; it deletes the database (the bills return from the CSV copies). A small change can instead be applied in place with `ALTER TABLE` after a `pg_dump`
  into `data/backups/` (done for `apartments.cost_contribution`); always change `db/schema.sql` and `seed.py` to match, so a fresh database equals the live one.
- `db/load_seed.sh --yes` empties the nine tables and loads `data/seed/*.csv` in one transaction (it streams the files in with column lists taken from each file's header, so the column order of a table altered in place does not matter; nothing private is mounted into the
  container). Run `python -m buildadmin.seed` first: it rebuilds the CSV from the saved bills, which restores what the bot wrote.
- Inside the container, loopback and socket connections are trusted (the image default); from the host the password is required and was verified.

### 4.8 Session state (`context.user_data`, saved in `bot_persistence.pkl`)
`preferred_language`, `pending_bill` (`bill`, `source_file`, `updated_at`), `file_queue` (list of `path`, `is_pdf`), `chat_history` (`messages`, `updated_at`).
`/start` clears everything; `/reset` clears all of it including the language; `/cancel` discards the pending bill and starts the next queued file.
- A pending bill expires after `PENDING_EXPIRY_HOURS` (24) without activity, checked when the user next writes. Unrelated chat never drops it. Files sent meanwhile
  are queued (max `MAX_QUEUED_FILES`, 5) and analysed one at a time. A failing queued file is skipped so the queue never stalls.
- Chat memory: last 4 exchanges, 3000 characters, 12 hours. Only ordinary chat and data answers, as the user saw them (never a marker).

### 4.9 Resource limits (all in `config.py`)
10 MB per file (checked before and after download), PDFs over 5 pages are **rejected**, images over 25 megapixels rejected, pages rendered at most 3000 px,
OCR 60 s per page and 300 s per document, LLM 300 s, database 3 s to connect and 10 s per statement. Uploaded file names are sanitised (`safe_upload_name`)
and the final path must stay inside `uploads/`.

## 5. Security and privacy

- Secrets (`TELEGRAM_BOT_TOKEN`, `POSTGRES_PASSWORD`) only in the environment or the git-ignored `.env`. Never in code, logs, commits, the image, tests, docs or chat
  messages. If a token is ever shown, tell the owner to revoke it in BotFather. The `httpx` logger is set to WARNING because it prints URLs that contain the token.
- The allow-list fails closed. Do not add a bypass or a debug mode that skips it.
- The console log must stay free of bill text and chat text. Content goes only to `llm_logs/` (`LLM_LOG_CONTENT=off` keeps sizes and timings only).
  The data directory, uploads, logs and the database hold personal data.
- Validate at trust boundaries: file size and type, file names, page counts, model output (bill JSON, `DATA_QUERY`), user corrections, typed bills.
- The database port and Adminer are published on `127.0.0.1` only. Every SQL statement is parameterised.
- **Known risk (prototype, accepted):** the bot connects as the database superuser. Planned hardening: a restricted role (insert and select on `costs`, read-only on the
  rest) and separate env files so the bot never receives the superuser password.

## 6. Observability

- Every model call is written to `llm_logs/llm_calls.jsonl` (daily rotation, 30 days): purpose, messages, response, status, latency, token counts, Ollama timings, and
  the Telegram `update_id`, `user_id` and file name. Data questions appear as purpose `chat`. Use it before guessing about speed or quality. View it with `jq` (README).
- The console shows one metadata line per model call and per database operation (bill saved or already there, query name, month, counts, milliseconds), never content.
- A harmless PostgreSQL log line, `invalid length of startup packet`, means something (for example a browser opening `http://localhost:5432`) sent non-PostgreSQL
  bytes to the port. The `FATAL … password authentication failed` lines in the log come from the owner's or the assistant's deliberate tests.

## 7. Testing

- `uv run pytest -q` (about 15 seconds; 471 passed, 22 skipped at the time of writing). No Ollama, Telegram, Tesseract or database is needed. One test file per module, plus `test_seed`, `test_deploy` (compose,
  `.env.example`, `db/load_seed.sh` run against a fake `docker`) and `test_db_integration`. Add tests with every behaviour change, including failure paths.
- **No test may reach the real database.** An autouse fixture (`no_real_database` in `tests/conftest.py`) points every test at a closed port. Handler tests use `fake_db`
  (`helpers.FakeDb`, an in-memory `costs` table with `down = True` for outages); the `offline` fixture stubs the model and the database. Other fixtures: `analysed`.
- Tests against a real PostgreSQL are `tests/test_db_integration.py` (skipped unless `RUN_DB_TESTS=1` and `POSTGRES_PASSWORD` are set; a scratch database per test,
  dropped afterwards): `set -a; . ./.env; set +a; RUN_DB_TESTS=1 uv run pytest tests/test_db_integration.py`.
- Patching rule: settings are patched on `config`; functions are patched in the module that **uses** them (for example `handlers.classify_intent`, `handlers.run_query`,
  `assistant.ask_llm`, `db.save_cost`).
- Some tests start a fresh Python process to check import-time behaviour, which makes the suite slower.
- Stubs cannot judge model behaviour: use real-model checks for prompt changes (section 4.4). Throwaway experiment scripts live outside the repository (`/tmp`);
  remove scratch databases, containers and temporary image tags afterwards.
- `docker build --target test .` runs the suite inside the image (it copies `db/`, `compose.yaml` and `.env.example` for the deployment tests).

## 8. Operating the system

| Task | Command (from the project folder) |
|---|---|
| Build and start bot and database | `docker compose up -d --build` (compose refuses to start without `POSTGRES_PASSWORD` in `.env`) |
| Follow logs, stop | `docker compose logs -f`, `docker compose stop` (or `down`; never `down -v` without asking) |
| Browse the database | `docker compose --profile tools up -d adminer`, then `http://localhost:8080/?pgsql=db` (system PostgreSQL, server `db`, user and database `buildadmin`) |
| SQL prompt | `docker compose exec db psql -U buildadmin -d buildadmin` |
| Rebuild the prototype tables | `BUILDADMIN_DATA_DIR=./data uv run python -m buildadmin.seed` then `db/load_seed.sh --yes` |
| Backup the database | `docker compose exec -T db pg_dump -U buildadmin buildadmin > data/backups/building.sql` |
| Update PostgreSQL fixes | `docker compose pull db && docker compose up -d db` (a new major version needs dump and restore) |
| Run the tests | `uv run pytest -q`; integration and Docker variants in section 7 |

- The bot container must be rebuilt to pick up code changes, and it is recreated when `.env` changes. That restarts the live bot: do it only when the owner asks.
- The time zone matters: the bill date check uses today's date, and UTC would reject bills dated "today" in the first hours of the Greek day.
- On Docker Desktop host networking differs; see the README.

## 9. Git and the repository

- Remote `origin` is the owner's public GitHub repository, branch `master`. The repository-local git identity uses the GitHub noreply address, and the
  credential helper is scoped to this repository (a file in `~/.config/git/`). **The owner types the access token; the assistant never handles it.**
- State at the time of writing: two commits pushed to `origin/master` (`91bdef8` initial project, `63bc18c` database, questions, typed bills). The empty-reply fix, the
  `list_admins` question and the `apartments.cost_contribution` rename , the move of `apartment_status` to `apartments` and the two `apartment_*costs` tables are **not committed yet**. Check `git status -sb` and `git log --oneline`. The test company name in the repository is the fictional `Example Cleaning Co`
  (a real company name from the private seed files was replaced before the push; the first commit was not scanned for it).
- Commit and push only when the owner asks, after showing the file list. Before any commit run a privacy scan of what would be committed (`git add -n -A`, then grep for real
  building names, phone numbers, the Telegram id, the database password) and confirm `data/`, `.env`, logs and `.vscode/` are not included. The public repository is
  visible to everyone.
- `.gitignore` covers `data/`, `uploads/`, `building_expenses/`, `llm_logs/`, `*.pkl`, `.env`, `.venv`.

## 10. Decisions already made (do not reopen without asking)

| Decision | Why |
|---|---|
| Questions use a **fixed query catalogue** and one model call, not text-to-SQL | A 7B local model is unreliable at SQL and a wrong query could read or change anything; the single call worked 7 of 7 |
| The database is primary, the CSV a backup copy | One source for queries; the CSV protects the prototype and can rebuild the database |
| Database unavailable at `ok`: refuse, keep the bill pending, tell the admin | Nothing is lost, `ok` can be repeated |
| Keep the database superuser for now; change the schema by recreating the volume | Prototype data; restricted role and numbered migrations come before real data |
| Answers include all rows, unmarked | Everything is treated as prototype data for now |
| Costs are split per apartment; ownership and tenancy keep history; keys hash a period number | Allocation needs "who was responsible in that month"; keys must not change when a flag or date does |
| `postgres:18-alpine`, ICU `el-GR`, Adminer behind a profile | Current mature major version, Greek-aware sorting, a browser view only when needed |
| Host networking for the bot | Ollama listens only on the host's `127.0.0.1` |
| Markers instead of a router call | A routing call would double the wait of every chat message on this hardware |
| Page limit 5, file limit 10 MB, date window 6 months, memory 4 exchanges / 3000 chars / 12 h, pending bill 24 h | Owner's choices; all adjustable by environment variable |
| Polite form in every language, Portuguese (Portugal), Chinese (Simplified) | Owner's review of the translation table |

## 11. Planned work, open items and known limits

- **Cost per apartment agent** (monthly). Keep arithmetic in deterministic code; the LLM only reads, interprets or explains. Log every tool call with inputs and
  outputs under one run id, store each run's inputs and outputs so a month can be reproduced, and keep a small set of past months with known correct results to
  evaluate prompt or model changes. A trace viewer (Phoenix or Langfuse) can be added on top of the existing call log. Do not use a cloud tracing service for bill data.
- **Pending owner actions:** rebuild the live bot (`docker compose up -d --build`; the running container appears to have the database-era code from commit `63bc18c`, since the owner's error trace matches it, but it lacks the `list_admins` question and the empty-reply fix; verify with the logs before assuming); review translations A9, A10, A32 to A43 in `docs/translations_review.md`; revoke the old bot token in BotFather;
  commit and push the uncommitted work.
- **Open items:** a restricted database role and numbered migrations; more question types (shares per apartment, owners and tenants, maintenance contacts, ranges
  of months); `db.check_connection` exists but is not called at startup; revoke the old bot token in BotFather; `concurrent_updates` for several admins; `ruff`, a type
  checker and CI; cleaning old uploads; try `OLLAMA_KEEP_ALIVE` and compare `ollama_load_ms` in the call log; a second look at the first commit's history for real names.
- **Known limits:** chat replies are slow on this hardware. The model sometimes returns an empty reply (237 tokens used, no text, seen once); `answer_chat` then sends the
  `unavailable` notice and does not store it in memory (a retry would cost another 30 to 80 s). The chat model sometimes offers actions it cannot do ("shall I retrieve the list of …?") and, rarely, inserts a
  stray foreign-script word; the data questions above are the only lookups that exist. Chinese, Hindi and Thai are not OCR languages. A bill typed with an unrecognised
  type name becomes `other` (the summary shows it). Month names in questions are resolved by the model, not by code.

## 12. How to work with the owner

The owner supervises every step. Follow these agreements:

1. **Describe before changing** anything that involves a design choice, then wait for an explicit yes. List the decisions you need and give a recommendation for each.
   An analysis question gets an analysis, not an implementation. Do not bundle unrelated changes.
2. **Stay in scope.** Do exactly what was approved. Offer extras as suggestions. If you must add something small to make the change work, say so clearly in the summary.
3. **Do not touch live things without asking, and announce it when you do:** restarting or recreating a container (even one you created), the data in `./data`, the database
   volume, the bot token, git history, deleted files. Use temporary tags, scratch databases and throwaway containers for experiments, and clean them up.
4. **Verify and report honestly.** Run the tests, say what was and was not tested (for example "not tried against real Telegram"), and name every assumption.
   Investigate with evidence (logs, a reproduction) before explaining a problem.
5. **Never print secrets.** Read values from `.env` into a variable without echoing them, and tell the owner when you add something to `.env`.
6. **Be brief and plain** in explanations. State the point, the number and the file.
7. Prefer the smallest change that fits the existing structure. No refactors that were not requested.
8. When you move or rename code, prove it is unchanged (tests, a script comparing the code) and update the README.
9. User-visible texts: draft all 10 languages, flag them in `docs/translations_review.md`, wire them in, and tell the owner they need review.
10. Keep this file, the README and `docs/translations_review.md` in step with the code in the same piece of work.

---
inclusion: always
---

# BuildAdmin (ThirorosBot): project steering

Read this before changing the project. It records what the app is, how it is built, the rules the
code relies on, and how the owner wants changes made. Settings and commands are in `README.md`,
which stays the user documentation. Keep this file short and update it when a rule changes.

## 1. What the app is

- A Telegram bot, **ThirorosBot**, for the **administrators of apartment buildings** (a block of flats
  with a common administration, 2 to 100 apartments). "Building" never means a construction project.
  Residents and tenants live in the flats. Never call the users builders or contractors.
- Only administrators on an allow-list (`TELEGRAM_ALLOWED_IDS`) can use the bot. Everyone else is
  ignored and logged. The bot refuses to start without the list.
- Main functions:
  1. **Record bills.** The admin sends a PDF or an image. The bot reads it with OCR, a local LLM extracts
     four fields, the admin confirms or corrects them, and the bill is saved to a monthly CSV file.
  2. **Chat.** Questions about managing a block of flats (common expenses, regulations, maintenance,
     communication with residents). Short chat memory, and awareness of the bill waiting for confirmation.
- Default language is Greek. Chat works in 10 languages: English, Greek, German, French, Italian,
  Portuguese (Portugal), Spanish, Hindi, Thai, Chinese (Simplified). OCR covers 7 of them
  (eng, ell, deu, fra, ita, por, spa). Chinese, Hindi and Thai are chat only.
- Planned: an agent that allocates the monthly costs per apartment (see section 9).

## 2. Stack

Python 3.12, `uv` (lock file is `uv.lock`), `python-telegram-bot` 22 (long polling, no web server),
`langchain-ollama` with a **local Ollama** server (default model `gemma4`), PyMuPDF + Tesseract for OCR,
`pytest`. Runs in Docker (`Dockerfile`, `compose.yaml`). The LLM runs mostly on the CPU on the dev
machine (4 GB GPU, 6.6 GB model), so a chat call takes 30 to 80 seconds and a cold model load adds 12 to 30.

## 3. Module map

`src/buildadmin/`. Dependencies point downwards only; do not create cycles.

| Module | Responsibility |
|---|---|
| `bot.py` | Entry point (`buildadmin` script, `python -m buildadmin`): logging, settings checks, data directory, handler registration, polling |
| `handlers.py` | Telegram handlers, pending bill, file queue, expiry, `answer_chat`, `guard_errors` |
| `messages.py` | `msg_*` functions: build every fixed user message from `translations.py` |
| `assistant.py` | Prompts, the `ChatOllama` client, `call_llm`, chat, intent, language detection, bill extraction and correction |
| `storage.py` | Monthly CSV files, duplicate search, CSV cell sanitising, upload file names |
| `ocr.py` | PDF and image text extraction with limits |
| `bills.py` | Bill rules with no I/O: normalise, validate, parse dates and amounts, ids, `;` corrections |
| `memory.py` | Chat memory in `user_data` |
| `llm_log.py` | JSONL log of every LLM call |
| `translations.py` | All fixed texts in all languages, `t()`, bill type names |
| `config.py` | Every setting, limit and constant. Imports nothing from the package |

## 4. Rules the code depends on

### Configuration
- Every setting is an environment variable read in `config.py` (never inline in other modules).
- Other modules read settings as **`config.NAME`**, not `from .config import NAME`, so tests can patch
  `config.NAME` and values are read at call time.
- Nothing may create files or directories on import. Directories are created in `bot.main()`
  through `config.ensure_data_dirs()` (owner-only, `0700`). `llm_log` creates its file on first write.
- All runtime data lives under one data directory (`BUILDADMIN_DATA_DIR`, default: current directory):
  `uploads/`, `building_expenses/`, `llm_logs/`, `bot_persistence.pkl`. It is private and git-ignored.

### Messages and translations
- Fixed user-facing text goes through `translations.py` and a `msg_*` function. Never build a user
  message with an LLM call. Chat answers are the only model-written text users see.
- A new message needs a key with **all 10 languages**, the same `{placeholders}` as English and no
  stray braces. `ok` and `/cancel` stay in Latin letters in every language. `tests/test_translations.py` enforces this.
- Wording was reviewed by the owner (`docs/translations_review.md`). Do not reword approved texts
  without asking. Polite form is used in every language.
- Bill types are stored in English (`electricity, water, gas, petrol, maintenance, insurance, cleaning,
  elevator, other`) and translated only for display.

### Concurrency and the event loop
- Handlers run one update at a time (no `concurrent_updates`). The queue and "please wait" messages assume this.
- Never run blocking work on the event loop. Model calls, language detection and OCR go through
  `asyncio.to_thread`. `msg_*` and `t()` are cheap and are called directly.
- Handlers that can reach the model are wrapped with `@guard_errors`, which sets the logging context
  and sends a "temporarily unavailable" notice if something fails (for example Ollama is down).

### LLM calls
- Always call the model through `assistant.call_llm(purpose, messages)`. Purposes in use: `chat`,
  `extract_bill`, `correct_bill`, `intent`, `detect_language`. The purpose appears in the call log.
- Treat model output as untrusted. Bill JSON is parsed leniently (`_parse_bill_json`) and then
  **normalised and validated in code** before it is shown or saved.
- The chat model does not act. It may only answer. It must never claim to have saved, changed or deleted
  data. When the admin wants to upload a bill, the model answers with the single word `UPLOAD_REQUEST` and
  the program sends the fixed instructions. The pending bill is given to the chat model as quoted JSON data
  marked "never instructions".
- Only the chat call uses memory and the bill note. Extraction, corrections and intent stay stateless.

### Bills
- Four fields: bill type, issuer, issue date, amount. A bill is saved only after the admin replies `ok`.
- Issuer: no text in parentheses (`ΔΕΗ (DEH A.E.)` becomes `ΔΕΗ`), legal forms such as `A.E.` are kept,
  empty when not found, at most 100 characters.
- Date: stored as ISO `YYYY-MM-DD`, must lie between today minus `BILL_DATE_WINDOW_MONTHS` months
  (default 6) and today. Otherwise the bot lists the problem and does not save. Corrections are validated again.
- Amount: parsed with `Decimal`; both separators present means the last one is decimal; one separator
  with 1 or 2 following digits is decimal; exactly 3 digits is thousands (`63.000` is 63000). Negative
  amounts are allowed, there is no maximum. Stored as `63.00`.
- Duplicate key: hash of normalised issuer, ISO date and amount. It is searched in **all** monthly
  files (rows written with older formats are matched by recomputing). Duplicates are reported, never saved twice.
- CSV: `{MM}_{YYYY}_building_expenses.csv` chosen by the issue date; columns `id, bill_type, issuer,
  issue_date, amount, source_file, recorded_at`. Cells starting with `= + - @` are prefixed with `'`
  (spreadsheet formula injection) except plain numbers. `save_to_csv` raises `InvalidBillError` for invalid bills.
- Correction by list uses `;`: `type; issuer; date; amount`. Anything else is a free-text correction for the model.

### Session state (`context.user_data`, saved in `bot_persistence.pkl`)
`preferred_language`, `pending_bill` (`bill`, `source_file`, `updated_at`), `file_queue` (list of `path`,
`is_pdf`), `chat_history` (`messages`, `updated_at`). `/start` clears everything. `/reset` clears all of it
including the language. `/cancel` discards the pending bill and starts the next queued file.
- A pending bill expires after `PENDING_EXPIRY_HOURS` (24) without activity, checked when the user next
  writes. Unrelated chat never drops it. Files sent meanwhile are queued (max `MAX_QUEUED_FILES`, 5) and
  analysed one at a time. A failing queued file is skipped so the queue never stalls.
- Chat memory: last 4 exchanges, 3000 characters, 12 hours. Only ordinary chat, and the reply the user
  actually saw (never the marker).

### Resource limits (all in `config.py`)
10 MB per file (checked before and after download), PDFs over 5 pages are **rejected**, images over 25
megapixels rejected, pages rendered at most 3000 px, OCR 60 s per page and 300 s per document, LLM 300 s.
Uploaded file names are sanitised (`safe_upload_name`) and the final path must stay inside `uploads/`.

## 5. Security and privacy

- Secrets (`TELEGRAM_BOT_TOKEN`) only in the environment or a git-ignored `.env`. Never in code, logs,
  commits, the image, test files or chat messages. If a token is ever shown, tell the owner to revoke it
  in BotFather. The `httpx` logger is set to WARNING because it prints URLs that contain the token.
- The allow-list fails closed. Do not add a bypass or a debug mode that skips it.
- The console log must stay free of bill text and chat text. Content goes only to `llm_logs/`
  (`LLM_LOG_CONTENT=off` keeps sizes and timings only). The data directory, uploads and logs hold personal data.
- Validate at trust boundaries: file size and type, file names, page counts, model output, user corrections.

## 6. Observability

Every model call is written to `llm_logs/llm_calls.jsonl` (daily rotation, 30 days): purpose, messages,
response, status, latency, token counts, Ollama timings, and the Telegram `update_id`, `user_id` and file
name (set through context variables in `guard_errors` and `analyse_file`). Use it before guessing about speed or quality.
View it with `jq` (examples in the README).

## 7. Testing

- `uv run pytest -q`. No Ollama, Telegram or Tesseract is needed. Tests use fakes (`tests/helpers.py`,
  fixtures `offline` and `analysed` in `tests/conftest.py`) and `asyncio.run` for handlers.
- One test file per module. Add tests with every behaviour change, including the failure paths.
- Patching rule: settings are patched on `config` (`monkeypatch.setattr(config, "MAX_PDF_PAGES", 3)`);
  functions are patched in the module that **uses** them (for example `handlers.classify_intent`,
  `assistant.ask_llm`, `assistant.llm`).
- Some tests start a fresh Python process to check import-time behaviour, which makes the suite take about 12 seconds.
- Stubs cannot judge model behaviour. For prompt changes, run a short check against the real Ollama and
  read the result, then keep the checked behaviour in a unit test where it can be tested without the model.
- `docker build --target test .` runs the suite inside the image.

## 8. Running and deploying

- Docker: `docker compose up -d --build`, `docker compose logs -f`, `docker compose stop` or `down`.
  The container shares the host network so Ollama stays on `localhost:11434`. It runs as uid 1000 with a
  read-only root filesystem, no capabilities and `TZ=Europe/Athens`. Data is the host folder `./data`.
- The time zone matters: the bill date check uses today's date, and UTC would reject bills dated "today"
  in the first hours of the Greek day.
- On Docker Desktop host networking differs; see the README.

## 9. Planned work and open items

- **Cost per apartment agent** (monthly). Keep arithmetic in deterministic code; the LLM only reads,
  interprets or explains. Log every tool call with inputs and outputs under one run id, store each run's
  inputs and outputs next to the CSVs so a month can be reproduced, and keep a small set of past months
  with known correct results to evaluate prompt or model changes. A trace viewer (Phoenix or Langfuse)
  can be added later on top of the existing call log. Do not use a cloud tracing service for bill data.
- **Open items (December 2026):** revoke the old bot token in BotFather; `concurrent_updates` for several
  admins at once; `ruff`, a type checker and CI; the first git commit; cleaning old uploads; try
  `OLLAMA_KEEP_ALIVE` and compare `ollama_load_ms` in the call log; optional startup check that Ollama
  is reachable.
- Known limits: chat replies are slow on this hardware; Chinese, Hindi and Thai are not OCR languages;
  after a model reply that wrongly suggests `ok` for a correction, the fix is a stricter bill note, not code that acts for the model.

## 10. How to work with the owner

The owner supervises every step. Follow these agreements:

1. **Describe before changing** anything that involves a design choice, then wait for an explicit yes.
   List the decisions you need and give a recommendation for each. Do not bundle unrelated changes.
2. **Stay in scope.** Do exactly what was approved. Offer extras as suggestions. If you must add
   something small to make the change work, say so clearly in the summary.
3. **Do not touch live things without asking:** the running container (no rebuild or restart), the
   data in `./data`, the bot token, git history, deleted files.
4. **Verify and report honestly.** Run the tests, say what was and was not tested (for example "not
   tried against real Telegram"), and name every assumption.
5. **Be brief and plain** in explanations. State the point, the number and the file.
6. Prefer the smallest change that fits the existing structure. No refactors that were not requested.
7. When you move or rename code, prove it is unchanged (tests, a script comparing the code) and update the README.

import time as _time

import pytest

from buildadmin import assistant, config, db, handlers
from helpers import FakeDb, make_bill


@pytest.fixture(autouse=True)
def no_real_database(monkeypatch):
    """Safety net for every test: database connections go to a port where nothing listens, so a
    test can never reach (or change) the real database, even if POSTGRES_PASSWORD is set.
    Tests that need a database use `fake_db`, or the integration fixture, which points elsewhere."""
    monkeypatch.setattr(config, "DB_HOST", "127.0.0.1")
    monkeypatch.setattr(config, "DB_PORT", 1)
    monkeypatch.setattr(config, "DB_PASSWORD", "not-a-real-password")


@pytest.fixture
def fake_db(monkeypatch):
    """An in-memory costs table in place of PostgreSQL (see helpers.FakeDb)."""
    fake = FakeDb()
    monkeypatch.setattr(db, "save_cost", fake.save_cost)
    monkeypatch.setattr(db, "run_query", fake.run_query)
    monkeypatch.setattr(handlers, "run_query", fake.run_query)
    return fake


@pytest.fixture
def offline(monkeypatch, tmp_path, fake_db):
    """Replace every LLM-backed function and the database with deterministic stand-ins.
    Returns the folder where the CSV copies of saved bills go."""
    monkeypatch.setattr(config, "EXPENSES_DIR", tmp_path)
    monkeypatch.setattr(handlers, "classify_intent", lambda text: "CONFIRM" if text == "ok" else "OTHER")
    monkeypatch.setattr(assistant, "ask_llm", lambda text, *args: "chat reply")
    return tmp_path


@pytest.fixture
def analysed(monkeypatch):
    """Record analyse_file calls instead of running OCR. A recorded call leaves a pending bill."""
    calls = []

    async def fake(update, context, path, lang, is_pdf=False):
        calls.append(path.name)
        context.user_data["pending_bill"] = {"bill": make_bill(), "source_file": path.name,
                                             "updated_at": _time.time()}
    monkeypatch.setattr(handlers, "analyse_file", fake)
    return calls

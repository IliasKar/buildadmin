import time as _time

import pytest

from buildadmin import config, assistant, handlers
from helpers import make_bill


@pytest.fixture
def offline(monkeypatch, tmp_path):
    """Replace every LLM-backed function with a deterministic stub."""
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

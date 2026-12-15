from datetime import date, timedelta
from types import SimpleNamespace
import asyncio
import time
import time as _time

import pytest

from buildadmin import config, assistant, messages, handlers
from helpers import FakeMessage, make_bill, make_context, make_pdf, make_update, pending_ctx, recent


def test_confirming_invalid_bill_is_not_saved_and_warns(offline):
    old = (date.today() - timedelta(days=400)).isoformat()
    ctx = make_context({"preferred_language": "English",
                        "pending_bill": {"bill": make_bill(issue_date=old), "source_file": "f.pdf"}})
    msg = FakeMessage("ok")
    asyncio.run(handlers.handle_message(make_update(msg), ctx))
    assert "cannot be saved yet" in msg.replies[0] and "outside the accepted period" in msg.replies[0]
    assert "pending_bill" in ctx.user_data
    assert list(offline.iterdir()) == []


def test_confirming_valid_bill_saves_it(offline):
    ctx = make_context({"preferred_language": "English",
                        "pending_bill": {"bill": make_bill(), "source_file": "f.pdf"}})
    msg = FakeMessage("ok")
    asyncio.run(handlers.handle_message(make_update(msg), ctx))
    assert "saved" in msg.replies[0].lower() and "pending_bill" not in ctx.user_data
    assert len(list(offline.iterdir())) == 1


def test_correction_that_breaks_validation_warns(offline):
    ctx = make_context({"preferred_language": "English",
                        "pending_bill": {"bill": make_bill(), "source_file": "f.pdf"}})
    msg = FakeMessage("water; EYDAP; 2001-01-01; 10")
    asyncio.run(handlers.handle_message(make_update(msg), ctx))
    assert "outside the accepted period" in msg.replies[0]
    assert ctx.user_data["pending_bill"]["bill"]["issue_date"] == "2001-01-01"


def test_valid_correction_shows_no_warning(offline):
    ctx = make_context({"preferred_language": "English",
                        "pending_bill": {"bill": make_bill(), "source_file": "f.pdf"}})
    msg = FakeMessage(f"gas; ΔΕΗ (DEH A.E.); {recent().isoformat()}; 5,5")
    asyncio.run(handlers.handle_message(make_update(msg), ctx))
    assert "cannot be saved" not in msg.replies[0]
    assert ctx.user_data["pending_bill"]["bill"]["issuer"] == "ΔΕΗ"


def test_llm_failure_in_chat_sends_fallback(offline, monkeypatch):
    def boom(text, *args):
        raise RuntimeError("ollama down")
    monkeypatch.setattr(assistant, "ask_llm", boom)
    msg = FakeMessage("hello")
    asyncio.run(handlers.handle_message(make_update(msg), make_context()))
    assert msg.replies == ["⚠ The assistant is temporarily unavailable. Please try again later."]


def test_unavailable_notice_uses_stored_language_or_bilingual_default(offline, monkeypatch):
    def boom(text, *args):
        raise RuntimeError("ollama down")
    monkeypatch.setattr(assistant, "ask_llm", boom)
    greek = FakeMessage("hello")
    asyncio.run(handlers.handle_message(make_update(greek), make_context({"preferred_language": "Greek", "pending_bill": None})))
    assert greek.replies == ["⚠ Ο βοηθός δεν είναι διαθέσιμος αυτή τη στιγμή. Δοκιμάστε ξανά αργότερα."]
    assert messages.unavailable_text({}) == messages.UNAVAILABLE_TEXT


def test_too_many_pages_rejected_and_file_removed(offline, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "MAX_PDF_PAGES", 1)
    pdf = tmp_path / "x.pdf"
    make_pdf(pdf, 2)
    msg = FakeMessage()
    asyncio.run(handlers.analyse_file(make_update(msg), make_context(), pdf, "English", is_pdf=True))
    assert any("too many pages" in r for r in msg.replies)
    assert not pdf.exists()


def test_document_over_size_limit_rejected_before_download(offline, monkeypatch):
    monkeypatch.setattr(config, "MAX_FILE_BYTES", 100)
    doc = SimpleNamespace(mime_type="application/pdf", file_size=101, file_name="a.pdf", file_id="1")
    msg = FakeMessage(document=doc)
    ctx = make_context()
    ctx.bot = SimpleNamespace(get_file=lambda *a: (_ for _ in ()).throw(AssertionError("downloaded")))
    asyncio.run(handlers.handle_document(make_update(msg), ctx))
    assert any("too large" in r for r in msg.replies)


def test_ocr_timeout_is_reported(offline, monkeypatch, tmp_path):
    import time
    monkeypatch.setattr(config, "OCR_TOTAL_TIMEOUT_S", 0.05)
    monkeypatch.setattr(handlers, "extract_text_from_image", lambda p: time.sleep(0.3) or "x")
    msg = FakeMessage()
    asyncio.run(handlers.analyse_file(make_update(msg), make_context(), tmp_path / "i.png", "English"))
    assert any("took too long" in r for r in msg.replies)


def test_pending_expired():
    now = 1_000_000.0
    assert not handlers.pending_expired({"updated_at": now - 23 * 3600}, now)
    assert handlers.pending_expired({"updated_at": now - 25 * 3600}, now)
    assert not handlers.pending_expired({}, now)  # old state without timestamp is not expired


def test_unrelated_chat_keeps_pending_bill_and_reminds(offline):
    ctx = pending_ctx()
    msg = FakeMessage("what is the weather")
    asyncio.run(handlers.handle_message(make_update(msg), ctx))
    assert msg.replies[0] == "chat reply"
    assert "still have a bill waiting" in msg.replies[1]
    assert ctx.user_data["pending_bill"]["source_file"] == "f.pdf"


def test_upload_while_pending_is_queued_not_replaced(offline, analysed, tmp_path):
    ctx = pending_ctx()
    msg = FakeMessage()
    asyncio.run(handlers.submit_file(make_update(msg), ctx, tmp_path / "second.pdf", "English", True))
    assert analysed == []
    assert ctx.user_data["pending_bill"]["source_file"] == "f.pdf"
    assert ctx.user_data["file_queue"] == [{"path": str(tmp_path / "second.pdf"), "is_pdf": True}]
    assert "Another file is being processed" in msg.replies[0] and "position 1" in msg.replies[0]


def test_upload_without_pending_is_analysed_immediately(offline, analysed, tmp_path):
    ctx = make_context()
    asyncio.run(handlers.submit_file(make_update(FakeMessage()), ctx, tmp_path / "a.pdf", "English", True))
    assert analysed == ["a.pdf"]
    assert "file_queue" not in ctx.user_data


def test_queue_limit(offline, analysed, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MAX_QUEUED_FILES", 1)
    ctx = pending_ctx()
    extra = tmp_path / "third.pdf"
    extra.write_bytes(b"x")
    for name in ("second.pdf",):
        asyncio.run(handlers.submit_file(make_update(FakeMessage()), ctx, tmp_path / name, "English", True))
    msg = FakeMessage()
    asyncio.run(handlers.submit_file(make_update(msg), ctx, extra, "English", True))
    assert len(ctx.user_data["file_queue"]) == 1
    assert "queue is full" in msg.replies[0] and not extra.exists()


def test_confirm_starts_next_queued_file(offline, analysed, tmp_path):
    nxt = tmp_path / "next.pdf"
    nxt.write_bytes(b"x")
    ctx = pending_ctx(file_queue=[{"path": str(nxt), "is_pdf": True}])
    msg = FakeMessage("ok")
    asyncio.run(handlers.handle_message(make_update(msg), ctx))
    assert analysed == ["next.pdf"]
    assert ctx.user_data["pending_bill"]["source_file"] == "next.pdf"
    assert ctx.user_data["file_queue"] == []
    assert any("next file" in r for r in msg.replies)


def test_queue_skips_missing_and_failed_files(offline, monkeypatch, tmp_path):
    first, second = tmp_path / "fails.pdf", tmp_path / "works.pdf"
    first.write_bytes(b"x"); second.write_bytes(b"x")
    order = []

    async def fake(update, context, path, lang, is_pdf=False):
        order.append(path.name)
        if path.name == "works.pdf":
            context.user_data["pending_bill"] = {"bill": make_bill(), "source_file": path.name}
    monkeypatch.setattr(handlers, "analyse_file", fake)
    ctx = make_context({"preferred_language": "English", "file_queue": [
        {"path": str(tmp_path / "gone.pdf"), "is_pdf": True},
        {"path": str(first), "is_pdf": True},
        {"path": str(second), "is_pdf": True}]})
    asyncio.run(handlers.start_next_queued(make_update(FakeMessage()), ctx, "English"))
    assert order == ["fails.pdf", "works.pdf"]


def test_expired_pending_is_discarded_and_next_file_starts(offline, analysed, tmp_path):
    nxt = tmp_path / "next.pdf"
    nxt.write_bytes(b"x")
    ctx = pending_ctx(file_queue=[{"path": str(nxt), "is_pdf": True}])
    ctx.user_data["pending_bill"]["updated_at"] = _time.time() - 25 * 3600
    msg = FakeMessage("hello")
    asyncio.run(handlers.handle_message(make_update(msg), ctx))
    assert any("discarded" in r for r in msg.replies)
    assert analysed == ["next.pdf"]


def test_cancel_discards_pending_and_continues_queue(offline, analysed, tmp_path):
    nxt = tmp_path / "next.pdf"
    nxt.write_bytes(b"x")
    ctx = pending_ctx(file_queue=[{"path": str(nxt), "is_pdf": False}])
    msg = FakeMessage("/cancel")
    asyncio.run(handlers.cancel(make_update(msg), ctx))
    assert "discarded" in msg.replies[0] and analysed == ["next.pdf"]


def test_cancel_without_pending(offline):
    msg = FakeMessage("/cancel")
    asyncio.run(handlers.cancel(make_update(msg), make_context()))
    assert "no bill waiting" in msg.replies[0]


def test_reset_clears_queue(offline):
    ctx = pending_ctx(file_queue=[{"path": "x", "is_pdf": True}])
    asyncio.run(handlers.reset(make_update(FakeMessage()), ctx))
    assert "file_queue" not in ctx.user_data and "pending_bill" not in ctx.user_data


def test_present_bill_refreshes_expiry_timestamp(offline):
    ctx = make_context()
    asyncio.run(handlers.present_bill(make_update(FakeMessage()), ctx, make_bill(), "f.pdf", "English"))
    assert abs(ctx.user_data["pending_bill"]["updated_at"] - _time.time()) < 5


def test_start_sends_welcome_in_stored_language_and_clears_state(offline):
    ctx = make_context({"preferred_language": "Greek", "pending_bill": {"bill": make_bill()}})
    msg = FakeMessage("/start")
    asyncio.run(handlers.start(make_update(msg), ctx))
    assert "ενεργός διαχειριστής της πολυκατοικίας" in msg.replies[0]
    assert f"{config.MAX_FILE_MB} MB" in msg.replies[0] and f"{config.MAX_PDF_PAGES} σελίδες" in msg.replies[0]
    assert ctx.user_data == {}


def test_start_defaults_to_greek_for_new_user_and_never_says_construction(offline):
    msg = FakeMessage("/start")
    asyncio.run(handlers.start(make_update(msg), make_context({})))
    assert "πολυκατοικ" in msg.replies[0] and "κατασκευ" not in msg.replies[0]


def test_start_in_english_mentions_admin_and_block_of_flats(offline):
    msg = FakeMessage("/start")
    asyncio.run(handlers.start(make_update(msg), make_context({"preferred_language": "English"})))
    assert "active administrator" in msg.replies[0] and "blocks of flats" in msg.replies[0]


def test_reset_message_is_translated(offline):
    msg = FakeMessage("/reset")
    ctx = make_context({"preferred_language": "German"})
    asyncio.run(handlers.reset(make_update(msg), ctx))
    assert msg.replies[0].startswith("🔄 Sitzung zurückgesetzt")
    assert "preferred_language" not in ctx.user_data


@pytest.mark.parametrize("llm_answer", ["UPLOAD_REQUEST", "UPLOAD_REQUEST.", " UPLOAD_REQUEST\n"])
def test_upload_request_gets_fixed_instructions_in_user_language(offline, monkeypatch, llm_answer):
    monkeypatch.setattr(assistant, "ask_llm", lambda text, *args: llm_answer)
    msg = FakeMessage("Θέλω να ανεβάσω έναν λογαριασμό")
    asyncio.run(handlers.handle_message(make_update(msg), make_context({"preferred_language": "Greek"})))
    assert msg.replies == [
        f"📎 Παρακαλώ ανεβάστε το αρχείο σε μορφή PDF, JPG ή PNG, όχι μεγαλύτερο από {config.MAX_FILE_MB} MB. "
        f"Τα PDF δεν πρέπει να έχουν πάνω από {config.MAX_PDF_PAGES} σελίδες. Περιμένω το αρχείο σας."]


def test_normal_answer_mentioning_the_marker_in_a_long_text_is_not_replaced(offline, monkeypatch):
    long_answer = "You can say UPLOAD_REQUEST if you want, but here is a longer explanation of what I do. " * 2
    monkeypatch.setattr(assistant, "ask_llm", lambda text, *args: long_answer)
    msg = FakeMessage("what can you do")
    asyncio.run(handlers.handle_message(make_update(msg), make_context()))
    assert msg.replies == [long_answer]


def test_upload_request_while_bill_pending_gets_instructions_and_reminder(offline, monkeypatch):
    monkeypatch.setattr(assistant, "ask_llm", lambda text, *args: "UPLOAD_REQUEST")
    ctx = pending_ctx()
    msg = FakeMessage("I want to upload another bill")
    asyncio.run(handlers.handle_message(make_update(msg), ctx))
    assert "Please upload the bill" in msg.replies[0]
    assert "still have a bill waiting" in msg.replies[1]
    assert "pending_bill" in ctx.user_data


# ---------------------------------------------------------------------------
# Chat memory and pending bill context in chat
# ---------------------------------------------------------------------------

@pytest.fixture
def model_calls(monkeypatch):
    """Stub the model for chat. Records (text, history, note) and answers 'reply N'."""
    calls = []

    def fake(text, history=None, note=None):
        calls.append({"text": text, "history": history, "note": note})
        return f"reply {len(calls)}"
    monkeypatch.setattr(assistant, "ask_llm", fake)
    return calls


def chat(ctx, text):
    msg = FakeMessage(text)
    asyncio.run(handlers.handle_message(make_update(msg), ctx))
    return msg


def test_second_chat_message_gets_the_first_exchange_as_history(offline, model_calls):
    ctx = make_context()
    chat(ctx, "how do I split elevator costs?")
    msg = chat(ctx, "and for the ground floor?")
    assert model_calls[0]["history"] == []
    assert model_calls[1]["history"] == [
        {"role": "user", "text": "how do I split elevator costs?"},
        {"role": "assistant", "text": "reply 1"}]
    assert msg.replies == ["reply 2"]


def test_the_remembered_reply_is_what_the_user_saw_not_the_marker(offline, monkeypatch, model_calls):
    answers = iter(["UPLOAD_REQUEST", "second"])
    monkeypatch.setattr(assistant, "ask_llm", lambda text, history=None, note=None: next(answers))
    ctx = make_context()
    chat(ctx, "I want to upload a bill")
    stored = ctx.user_data["chat_history"]["messages"]
    assert stored[1]["role"] == "assistant"
    assert "Please upload the bill" in stored[1]["text"] and "UPLOAD_REQUEST" not in stored[1]["text"]


def test_history_expires(offline, model_calls):
    ctx = make_context()
    chat(ctx, "first")
    ctx.user_data["chat_history"]["updated_at"] -= 13 * 3600
    chat(ctx, "second")
    assert model_calls[1]["history"] == []


def test_bill_workflow_messages_are_not_remembered(offline, model_calls):
    ctx = pending_ctx()
    chat(ctx, "ok")  # confirms the bill; the intent stub answers CONFIRM
    assert "chat_history" not in ctx.user_data and model_calls == []


def test_a_failed_model_call_is_not_remembered(offline, monkeypatch):
    def boom(text, *args):
        raise RuntimeError("ollama down")
    monkeypatch.setattr(assistant, "ask_llm", boom)
    ctx = make_context()
    chat(ctx, "hello")
    assert "chat_history" not in ctx.user_data


def test_chat_while_a_bill_is_pending_gets_the_bill_data_and_queue_size(offline, model_calls):
    ctx = pending_ctx(file_queue=[{"path": "a", "is_pdf": True}, {"path": "b", "is_pdf": True}])
    msg = chat(ctx, "what is the amount of this bill?")
    note = model_calls[0]["note"]
    assert "waiting for confirmation" in note and '"amount": "10.00"' in note and '"issuer": "EYDAP"' in note
    assert "2 more file(s)" in note
    assert msg.replies[0] == "reply 1" and "still have a bill waiting" in msg.replies[1]
    assert "pending_bill" in ctx.user_data


def test_chat_without_a_pending_bill_has_no_bill_note(offline, model_calls):
    chat(make_context(), "hello")
    assert model_calls[0]["note"] is None


def test_chat_while_pending_is_remembered_for_later(offline, model_calls):
    ctx = pending_ctx()
    chat(ctx, "what is the amount?")
    ctx.user_data.pop("pending_bill")
    chat(ctx, "thanks")
    assert model_calls[1]["history"][0] == {"role": "user", "text": "what is the amount?"}


def test_reset_and_start_clear_the_chat_memory(offline, model_calls):
    for command in (handlers.reset, handlers.start):
        ctx = make_context()
        chat(ctx, "hello")
        assert "chat_history" in ctx.user_data
        asyncio.run(command(make_update(FakeMessage("/x")), ctx))
        assert "chat_history" not in ctx.user_data


def test_memory_switched_off_sends_no_history(offline, model_calls, monkeypatch):
    monkeypatch.setattr(config, "CHAT_HISTORY_TURNS", 0)
    ctx = make_context()
    chat(ctx, "one")
    chat(ctx, "two")
    assert model_calls[1]["history"] == [] and "chat_history" not in ctx.user_data

import asyncio
import json
from types import SimpleNamespace

import pytest
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from buildadmin import assistant, config, handlers, llm_log
from buildadmin.llm_log import JsonlLog, LLMLogger


class FakeChat(BaseChatModel):
    reply: str = "hello back"
    fail: bool = False

    @property
    def _llm_type(self) -> str:
        return "fake"

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        if self.fail:
            raise RuntimeError("ollama down")
        message = AIMessage(
            content=self.reply,
            usage_metadata={"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
            response_metadata={"total_duration": 2_000_000_000, "load_duration": 5_000_000,
                               "prompt_eval_duration": 300_000_000, "eval_duration": 1_000_000_000,
                               "done_reason": "stop"})
        return ChatResult(generations=[ChatGeneration(message=message)])


def make_llm(tmp_path, **kwargs):
    log = JsonlLog(tmp_path / "logs")
    options = {"log_content": True, "max_chars": 20000, **kwargs}
    return FakeChat(callbacks=[LLMLogger(log, "gemma4", **options)]), log


def records(log):
    return [json.loads(line) for line in log.path.read_text(encoding="utf-8").splitlines()]


@pytest.fixture
def use_llm(monkeypatch, tmp_path):
    def install(**kwargs):
        fake, log = make_llm(tmp_path, **kwargs)
        monkeypatch.setattr(assistant, "llm", fake)
        return fake, log
    return install


def test_nothing_is_created_until_the_first_call(tmp_path):
    JsonlLog(tmp_path / "logs")
    assert not (tmp_path / "logs").exists()


def test_call_is_logged_with_prompt_response_and_metrics(use_llm):
    _, log = use_llm()
    out = assistant.call_llm("chat", [SystemMessage(content="be nice"), HumanMessage(content="hi")])
    assert out.content == "hello back"
    (rec,) = records(log)
    assert rec["purpose"] == "chat" and rec["model"] == "gemma4" and rec["status"] == "ok"
    assert [(m["role"], m["text"]) for m in rec["messages"]] == [("system", "be nice"), ("human", "hi")]
    assert rec["response"]["text"] == "hello back"
    assert rec["tokens_in"] == 10 and rec["tokens_out"] == 5
    assert rec["ollama_total_ms"] == 2000.0 and rec["ollama_eval_ms"] == 1000.0
    assert rec["ollama_load_ms"] == 5.0 and rec["done_reason"] == "stop"
    assert rec["latency_ms"] >= 0 and rec["ts"].endswith("+00:00")


def test_one_line_per_call_with_different_purposes(use_llm):
    _, log = use_llm()
    for purpose in ("intent", "extract_bill", "chat"):
        assistant.call_llm(purpose, [HumanMessage(content="x")])
    assert [r["purpose"] for r in records(log)] == ["intent", "extract_bill", "chat"]


def test_greek_text_is_stored_readably(use_llm):
    _, log = use_llm()
    assistant.call_llm("chat", [HumanMessage(content="Θέλω να ανεβάσω έναν λογαριασμό")])
    assert "Θέλω να ανεβάσω" in log.path.read_text(encoding="utf-8")


def test_content_can_be_switched_off(use_llm):
    _, log = use_llm(log_content=False)
    assistant.call_llm("chat", [HumanMessage(content="secret address 12 Main St")])
    text = log.path.read_text(encoding="utf-8")
    assert "secret" not in text and "hello back" not in text
    (rec,) = records(log)
    assert rec["messages"][0]["chars"] == len("secret address 12 Main St")
    assert rec["response"] == {"chars": len("hello back")} and rec["tokens_in"] == 10


def test_long_text_is_truncated_but_length_is_kept(use_llm):
    _, log = use_llm(max_chars=10)
    assistant.call_llm("chat", [HumanMessage(content="x" * 50)])
    (rec,) = records(log)
    assert rec["messages"][0] == {"role": "human", "text": "x" * 10, "chars": 50, "truncated": True}


def test_errors_are_logged_and_still_raised(use_llm):
    fake, log = use_llm()
    fake.fail = True
    with pytest.raises(RuntimeError):
        assistant.call_llm("chat", [HumanMessage(content="hi")])
    (rec,) = records(log)
    assert rec["status"] == "error" and rec["error_type"] == "RuntimeError" and rec["error"] == "ollama down"
    assert rec["messages"][0]["text"] == "hi" and "response" not in rec


def test_correlation_context_reaches_the_log_through_a_thread(use_llm):
    _, log = use_llm()

    @handlers.guard_errors
    async def handler(update, context):
        llm_log.add_log_context(file="bill.pdf")
        await asyncio.to_thread(assistant.call_llm, "extract_bill", [HumanMessage(content="x")])

    update = SimpleNamespace(update_id=7, effective_user=SimpleNamespace(id=42), message=None)
    asyncio.run(handler(update, SimpleNamespace(user_data={})))
    (rec,) = records(log)
    assert (rec["update_id"], rec["user_id"], rec["file"]) == (7, 42, "bill.pdf")


def test_logging_failure_never_breaks_the_call(use_llm, monkeypatch):
    _, log = use_llm()
    monkeypatch.setattr(log, "write", lambda record: (_ for _ in ()).throw(OSError("disk full")))
    assert assistant.call_llm("chat", [HumanMessage(content="hi")]).content == "hello back"


def test_retention_and_permissions(tmp_path):
    log = JsonlLog(tmp_path / "logs", retention_days=7)
    log.write({"a": 1})
    assert log._handler.backupCount == 7
    assert (log.directory.stat().st_mode & 0o777) == 0o700
    assert (log.path.stat().st_mode & 0o777) == 0o600
    log.close()


def test_bot_llm_has_the_logger_attached():
    assert any(isinstance(cb, LLMLogger) for cb in assistant.llm.callbacks)
    assert config.LLM_LOG_RETENTION_DAYS == 30 or config.LLM_LOG_RETENTION_DAYS > 0

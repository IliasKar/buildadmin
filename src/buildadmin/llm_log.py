"""Structured logging of every LLM call: one JSON object per line in a rotating file.

Each record holds the purpose of the call, the messages sent, the response, latency,
token counts, Ollama timings and a correlation context (Telegram update id, user id,
file name). The file and directory are created on the first write, not on import.
"""
import contextvars
import json
import logging
import os
import threading
import time
from datetime import datetime, timezone
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path

from langchain_core.callbacks import BaseCallbackHandler

logger = logging.getLogger(__name__)

PURPOSE_TAG_PREFIX = "purpose:"

# Correlation values (update id, user id, file name) for the current handler. A copy of
# this context follows the work into threads started with asyncio.to_thread.
LOG_CONTEXT: contextvars.ContextVar[dict] = contextvars.ContextVar("llm_log_context", default={})


def set_log_context(**values) -> None:
    LOG_CONTEXT.set(dict(values))


def add_log_context(**values) -> None:
    LOG_CONTEXT.set({**LOG_CONTEXT.get(), **values})


class JsonlLog:
    """Rotating JSON Lines file (one new file per day, `retention_days` files kept)."""

    def __init__(self, directory: Path, retention_days: int = 30, filename: str = "llm_calls.jsonl"):
        self.directory = Path(directory)
        self.retention_days = retention_days
        self.path = self.directory / filename
        self._handler: TimedRotatingFileHandler | None = None
        self._lock = threading.Lock()

    def _get_handler(self) -> TimedRotatingFileHandler:
        with self._lock:
            if self._handler is None:
                self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
                handler = TimedRotatingFileHandler(
                    self.path, when="midnight", backupCount=self.retention_days, encoding="utf-8")
                handler.setFormatter(logging.Formatter("%(message)s"))
                try:
                    os.chmod(self.path, 0o600)
                except OSError:
                    pass
                self._handler = handler
            return self._handler

    def write(self, record: dict) -> None:
        line = json.dumps(record, ensure_ascii=False, default=str)
        self._get_handler().handle(logging.makeLogRecord({"msg": line}))

    def close(self) -> None:
        with self._lock:
            if self._handler:
                self._handler.close()
                self._handler = None


def _ms(nanoseconds) -> float | None:
    """Ollama reports durations in nanoseconds."""
    return round(nanoseconds / 1_000_000, 1) if isinstance(nanoseconds, (int, float)) else None


class LLMLogger(BaseCallbackHandler):
    """LangChain callback that logs each chat model call to a JsonlLog.
    Failures in logging never reach the caller."""

    def __init__(self, log: JsonlLog, model: str, log_content: bool = True, max_chars: int = 20000):
        self.log = log
        self.model = model
        self.log_content = log_content
        self.max_chars = max_chars
        self._runs: dict = {}

    def _text(self, value) -> dict:
        """Text of a message, or only its length when content logging is off."""
        text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
        if not self.log_content:
            return {"chars": len(text)}
        if len(text) > self.max_chars:
            return {"text": text[: self.max_chars], "chars": len(text), "truncated": True}
        return {"text": text, "chars": len(text)}

    def on_chat_model_start(self, serialized, messages, *, run_id, tags=None, **kwargs):
        try:
            purpose = next((t[len(PURPOSE_TAG_PREFIX):] for t in (tags or [])
                            if t.startswith(PURPOSE_TAG_PREFIX)), "unknown")
            self._runs[run_id] = {
                "started": time.perf_counter(),
                "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                "purpose": purpose,
                "context": dict(LOG_CONTEXT.get()),
                "messages": [{"role": m.type, **self._text(m.content)} for m in messages[0]],
            }
        except Exception:
            logger.warning("LLM logging failed at call start", exc_info=True)

    def on_llm_end(self, response, *, run_id, **kwargs):
        try:
            run = self._runs.pop(run_id, None)
            if run is None:
                return
            generation = response.generations[0][0]
            message = getattr(generation, "message", None)
            usage = getattr(message, "usage_metadata", None) or {}
            meta = getattr(message, "response_metadata", None) or {}
            self._emit(run, "ok", {
                "response": self._text(generation.text),
                "tokens_in": usage.get("input_tokens", meta.get("prompt_eval_count")),
                "tokens_out": usage.get("output_tokens", meta.get("eval_count")),
                "ollama_total_ms": _ms(meta.get("total_duration")),
                "ollama_load_ms": _ms(meta.get("load_duration")),
                "ollama_prompt_eval_ms": _ms(meta.get("prompt_eval_duration")),
                "ollama_eval_ms": _ms(meta.get("eval_duration")),
                "done_reason": meta.get("done_reason"),
            })
        except Exception:
            logger.warning("LLM logging failed at call end", exc_info=True)

    def on_llm_error(self, error, *, run_id, **kwargs):
        try:
            run = self._runs.pop(run_id, None)
            if run is None:
                return
            self._emit(run, "error", {"error_type": type(error).__name__, "error": str(error)[:500]})
        except Exception:
            logger.warning("LLM logging failed at call error", exc_info=True)

    def _emit(self, run: dict, status: str, details: dict) -> None:
        latency_ms = round((time.perf_counter() - run["started"]) * 1000, 1)
        record = {
            "ts": run["ts"], "purpose": run["purpose"], "model": self.model, "status": status,
            "latency_ms": latency_ms, **run["context"], "messages": run["messages"], **details,
        }
        self.log.write(record)
        # Console line without any content, so personal data stays out of the console
        logger.info("LLM call purpose=%s status=%s latency_ms=%.0f tokens_in=%s tokens_out=%s",
                    run["purpose"], status, latency_ms, details.get("tokens_in"), details.get("tokens_out"))

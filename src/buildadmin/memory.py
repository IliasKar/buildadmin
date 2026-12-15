"""Short chat memory, kept in the user's session data (which the bot saves with its state).

Only ordinary chat is remembered: the user's message and the reply the user actually saw.
The memory is limited by the number of exchanges and by characters, expires after a period
without chat, and is cleared by /start and /reset.
"""
import time

from . import config


def recall(user_data: dict, now: float | None = None) -> list[dict]:
    """Earlier chat messages, oldest first, as {"role": "user" | "assistant", "text": ...}.
    Empty if memory is switched off or the history has expired."""
    if config.CHAT_HISTORY_TURNS == 0:
        return []
    entry = user_data.get(config.CHAT_HISTORY_KEY)
    if not entry:
        return []
    now = time.time() if now is None else now
    if now - entry.get("updated_at", now) > config.CHAT_HISTORY_EXPIRY_HOURS * 3600:
        user_data.pop(config.CHAT_HISTORY_KEY, None)
        return []
    return [dict(message) for message in entry["messages"]]


def _clip(text: str) -> str:
    """A single remembered message never takes more than half of the character budget,
    so the latest exchange always fits."""
    limit = config.CHAT_HISTORY_MAX_CHARS // 2
    return text if len(text) <= limit else text[: limit - 1] + "…"


def remember(user_data: dict, user_text: str, reply: str, now: float | None = None) -> None:
    """Add one exchange and drop the oldest ones beyond the limits."""
    if config.CHAT_HISTORY_TURNS == 0:
        return
    now = time.time() if now is None else now
    messages = recall(user_data, now) + [
        {"role": "user", "text": _clip(user_text)},
        {"role": "assistant", "text": _clip(reply)},
    ]
    messages = messages[-2 * config.CHAT_HISTORY_TURNS:]
    while len(messages) > 2 and sum(len(m["text"]) for m in messages) > config.CHAT_HISTORY_MAX_CHARS:
        del messages[:2]  # drop the oldest exchange
    user_data[config.CHAT_HISTORY_KEY] = {"messages": messages, "updated_at": now}


def forget(user_data: dict) -> None:
    user_data.pop(config.CHAT_HISTORY_KEY, None)

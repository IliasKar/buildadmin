import pytest

from buildadmin import config, memory

HOUR = 3600


def exchange(n):
    return {"role": "user", "text": f"question {n}"}, {"role": "assistant", "text": f"answer {n}"}


def test_empty_user_data_has_no_history():
    assert memory.recall({}) == []


def test_exchanges_are_remembered_in_order():
    data = {}
    memory.remember(data, "question 1", "answer 1", now=1000)
    memory.remember(data, "question 2", "answer 2", now=1001)
    assert memory.recall(data, now=1002) == [*exchange(1), *exchange(2)]


def test_only_the_last_exchanges_are_kept(monkeypatch):
    monkeypatch.setattr(config, "CHAT_HISTORY_TURNS", 2)
    data = {}
    for n in range(1, 6):
        memory.remember(data, f"question {n}", f"answer {n}", now=1000 + n)
    assert memory.recall(data, now=1010) == [*exchange(4), *exchange(5)]


def test_oldest_exchanges_are_dropped_when_over_the_character_budget(monkeypatch):
    monkeypatch.setattr(config, "CHAT_HISTORY_MAX_CHARS", 100)
    data = {}
    for n in range(1, 5):
        memory.remember(data, "q" * 20, "a" * 20, now=1000 + n)  # 40 characters per exchange
    history = memory.recall(data, now=1010)
    assert sum(len(m["text"]) for m in history) <= 100
    assert len(history) == 4  # two exchanges fit, the older ones were dropped
    assert [m["role"] for m in history] == ["user", "assistant", "user", "assistant"]


def test_a_very_long_message_is_clipped_and_the_latest_exchange_still_fits(monkeypatch):
    monkeypatch.setattr(config, "CHAT_HISTORY_MAX_CHARS", 100)
    data = {}
    memory.remember(data, "x" * 5000, "y" * 5000, now=1000)
    history = memory.recall(data, now=1001)
    assert len(history) == 2
    assert all(len(m["text"]) <= 50 and m["text"].endswith("…") for m in history)


def test_history_expires_after_the_configured_hours(monkeypatch):
    monkeypatch.setattr(config, "CHAT_HISTORY_EXPIRY_HOURS", 12)
    data = {}
    memory.remember(data, "question 1", "answer 1", now=0)
    assert memory.recall(data, now=11 * HOUR) != []
    assert memory.recall(data, now=13 * HOUR) == []
    assert config.CHAT_HISTORY_KEY not in data  # an expired history is removed


def test_activity_extends_the_expiry(monkeypatch):
    monkeypatch.setattr(config, "CHAT_HISTORY_EXPIRY_HOURS", 12)
    data = {}
    memory.remember(data, "question 1", "answer 1", now=0)
    memory.remember(data, "question 2", "answer 2", now=10 * HOUR)
    assert len(memory.recall(data, now=20 * HOUR)) == 4


def test_new_exchange_after_expiry_starts_a_fresh_history(monkeypatch):
    monkeypatch.setattr(config, "CHAT_HISTORY_EXPIRY_HOURS", 12)
    data = {}
    memory.remember(data, "question 1", "answer 1", now=0)
    memory.remember(data, "question 2", "answer 2", now=20 * HOUR)
    assert memory.recall(data, now=20 * HOUR) == [*exchange(2)]


def test_zero_turns_switches_the_memory_off(monkeypatch):
    monkeypatch.setattr(config, "CHAT_HISTORY_TURNS", 0)
    data = {}
    memory.remember(data, "question 1", "answer 1")
    assert data == {} and memory.recall(data) == []


def test_forget_clears_the_history():
    data = {"other": 1}
    memory.remember(data, "question 1", "answer 1")
    memory.forget(data)
    assert data == {"other": 1}


def test_recall_returns_copies():
    data = {}
    memory.remember(data, "question 1", "answer 1")
    memory.recall(data)[0]["text"] = "changed"
    assert memory.recall(data)[0]["text"] == "question 1"


@pytest.mark.parametrize("name, default, env, expected", [
    ("CHAT_HISTORY_TURNS", 4, "0", 0),
    ("CHAT_HISTORY_TURNS", 4, "-1", 4),
    ("CHAT_HISTORY_MAX_CHARS", 3000, "0", 3000),
])
def test_setting_bounds(monkeypatch, name, default, env, expected):
    monkeypatch.setenv(name, env)
    minimum = 0 if name == "CHAT_HISTORY_TURNS" else 1
    assert config._env_int(name, default, minimum=minimum) == expected

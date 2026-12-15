import pytest
from telegram.ext import Application

from buildadmin import bot, config


def test_parse_allowed_ids():
    assert bot.parse_allowed_ids("123, 456,") == {123, 456}
    assert bot.parse_allowed_ids("") == set()
    assert bot.parse_allowed_ids(None) == set()
    with pytest.raises(ValueError):
        bot.parse_allowed_ids("123,abc")


@pytest.fixture
def run_main(monkeypatch, tmp_path):
    """Run bot.main() with polling stubbed out and the data directory in tmp_path;
    returns what was registered."""
    data_dir = tmp_path / "data"
    monkeypatch.setattr(config, "DATA_DIR", data_dir)
    monkeypatch.setattr(config, "UPLOAD_DIR", data_dir / "uploads")
    monkeypatch.setattr(config, "EXPENSES_DIR", data_dir / "building_expenses")
    monkeypatch.setattr(config, "PERSISTENCE_FILE", data_dir / "bot_persistence.pkl")
    registered = {}

    def fake_run_polling(self, *args, **kwargs):
        registered["handlers"] = [
            (type(h).__name__, h.callback.__name__) for group in self.handlers.values() for h in group]
        registered["error_handlers"] = [cb.__name__ for cb in self.error_handlers]
        registered["persistence_file"] = self.persistence.filepath

    monkeypatch.setattr(Application, "run_polling", fake_run_polling)
    return registered


def test_main_registers_all_handlers(monkeypatch, run_main):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    monkeypatch.setenv("TELEGRAM_ALLOWED_IDS", "1,2")
    bot.main()
    assert run_main["handlers"] == [
        ("CommandHandler", "start"), ("CommandHandler", "reset"), ("CommandHandler", "cancel"),
        ("MessageHandler", "handle_message"), ("MessageHandler", "handle_image"),
        ("MessageHandler", "handle_document"), ("MessageHandler", "deny"),
    ]
    assert run_main["error_handlers"] == ["handle_error"]


@pytest.mark.parametrize("token, ids, message", [
    (None, "1", "TELEGRAM_BOT_TOKEN"),
    ("123:abc", None, "TELEGRAM_ALLOWED_IDS is not set"),
    ("123:abc", "1,x", "numeric Telegram user IDs"),
])
def test_main_refuses_to_start_without_valid_settings(monkeypatch, run_main, token, ids, message):
    for name, value in (("TELEGRAM_BOT_TOKEN", token), ("TELEGRAM_ALLOWED_IDS", ids)):
        if value is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, value)
    with pytest.raises(SystemExit) as exc:
        bot.main()
    assert message in str(exc.value)
    assert "handlers" not in run_main


def test_main_creates_the_data_directories_and_stores_state_there(monkeypatch, run_main):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    monkeypatch.setenv("TELEGRAM_ALLOWED_IDS", "1")
    assert not config.DATA_DIR.exists()
    bot.main()
    assert config.UPLOAD_DIR.is_dir() and config.EXPENSES_DIR.is_dir()
    assert run_main["persistence_file"] == config.PERSISTENCE_FILE
    assert config.PERSISTENCE_FILE.parent == config.DATA_DIR


def test_main_stops_with_a_clear_message_if_the_data_directory_is_unusable(monkeypatch, run_main, tmp_path):
    blocker = tmp_path / "a_file"
    blocker.write_text("x")
    monkeypatch.setattr(config, "DATA_DIR", blocker / "data")  # a file cannot contain a directory
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    monkeypatch.setenv("TELEGRAM_ALLOWED_IDS", "1")
    with pytest.raises(SystemExit) as exc:
        bot.main()
    assert "Cannot use the data directory" in str(exc.value)
    assert "handlers" not in run_main

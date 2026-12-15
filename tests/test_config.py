import os
import subprocess
import sys
from pathlib import Path

import pytest

from buildadmin import config


def test_env_int(monkeypatch):
    monkeypatch.setenv("X_TEST", "7")
    assert config._env_int("X_TEST", 1) == 7
    monkeypatch.setenv("X_TEST", "abc")
    assert config._env_int("X_TEST", 1) == 1
    monkeypatch.setenv("X_TEST", "-3")
    assert config._env_int("X_TEST", 1) == 1


# ---------------------------------------------------------------------------
# Data directory
# ---------------------------------------------------------------------------
def test_data_dir_defaults_to_the_current_directory(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert config.resolve_data_dir(None) == tmp_path.resolve()
    assert config.resolve_data_dir("") == tmp_path.resolve()


def test_data_dir_setting_is_resolved(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert config.resolve_data_dir("/var/lib/buildadmin") == Path("/var/lib/buildadmin")
    assert config.resolve_data_dir("data") == tmp_path.resolve() / "data"
    assert config.resolve_data_dir("../other") == tmp_path.resolve().parent / "other"
    monkeypatch.setenv("HOME", str(tmp_path))
    assert config.resolve_data_dir("~/bills") == tmp_path.resolve() / "bills"


def run_config(tmp_path, **env):
    """Import buildadmin.config in a fresh process and print the resulting paths."""
    clean = {k: v for k, v in os.environ.items()
             if k not in ("BUILDADMIN_DATA_DIR", "LLM_LOG_DIR")}
    code = ("from buildadmin import config; "
            "print(config.DATA_DIR, config.UPLOAD_DIR, config.EXPENSES_DIR, "
            "config.PERSISTENCE_FILE, config.LLM_LOG_DIR, sep='\\n')")
    result = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env={**clean, **env},
                            capture_output=True, text=True, check=True)
    return [Path(line) for line in result.stdout.splitlines()]


def test_all_paths_follow_the_data_directory_setting(tmp_path):
    data = tmp_path / "elsewhere"
    assert run_config(tmp_path, BUILDADMIN_DATA_DIR=str(data)) == [
        data, data / "uploads", data / "building_expenses", data / "bot_persistence.pkl", data / "llm_logs"]


def test_paths_default_to_the_current_directory(tmp_path):
    here = tmp_path.resolve()
    assert run_config(tmp_path) == [
        here, here / "uploads", here / "building_expenses", here / "bot_persistence.pkl", here / "llm_logs"]


def test_llm_log_dir_can_still_be_set_separately(tmp_path):
    assert run_config(tmp_path, LLM_LOG_DIR=str(tmp_path / "logs"))[4] == tmp_path / "logs"


def test_importing_config_creates_nothing(tmp_path):
    data = tmp_path / "never_created"
    run_config(tmp_path, BUILDADMIN_DATA_DIR=str(data))
    assert not data.exists()
    assert list(tmp_path.iterdir()) == []


def test_ensure_data_dirs_creates_owner_only_directories(monkeypatch, tmp_path):
    data = tmp_path / "a" / "data"
    monkeypatch.setattr(config, "DATA_DIR", data)
    monkeypatch.setattr(config, "UPLOAD_DIR", data / "uploads")
    monkeypatch.setattr(config, "EXPENSES_DIR", data / "building_expenses")
    config.ensure_data_dirs()
    for directory in (data, data / "uploads", data / "building_expenses"):
        assert directory.is_dir() and (directory.stat().st_mode & 0o777) == 0o700
    config.ensure_data_dirs()  # running again is harmless


def test_ensure_data_dirs_keeps_permissions_of_existing_directories(monkeypatch, tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    data.chmod(0o755)
    monkeypatch.setattr(config, "DATA_DIR", data)
    monkeypatch.setattr(config, "UPLOAD_DIR", data / "uploads")
    monkeypatch.setattr(config, "EXPENSES_DIR", data / "building_expenses")
    config.ensure_data_dirs()
    assert (data.stat().st_mode & 0o777) == 0o755
    assert (data / "uploads").stat().st_mode & 0o777 == 0o700


def test_ensure_data_dirs_raises_for_a_read_only_directory(monkeypatch, tmp_path):
    if os.geteuid() == 0:
        pytest.skip("root can write anywhere")
    data = tmp_path / "data"
    data.mkdir()
    data.chmod(0o500)
    try:
        monkeypatch.setattr(config, "DATA_DIR", data)
        monkeypatch.setattr(config, "UPLOAD_DIR", data / "uploads")
        monkeypatch.setattr(config, "EXPENSES_DIR", data / "building_expenses")
        with pytest.raises(OSError):
            config.ensure_data_dirs()
    finally:
        data.chmod(0o700)


# ---------------------------------------------------------------------------
# Ollama settings
# ---------------------------------------------------------------------------

def read_ollama_settings(tmp_path, **env):
    clean = {k: v for k, v in os.environ.items() if k not in ("OLLAMA_BASE_URL", "OLLAMA_MODEL")}
    code = ("from buildadmin import assistant, config; "
            "print(config.OLLAMA_BASE_URL, config.OLLAMA_MODEL, assistant.llm.base_url, assistant.llm.model)")
    result = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env={**clean, **env},
                            capture_output=True, text=True, check=True)
    return result.stdout.split()


def test_ollama_defaults_are_the_local_server_and_gemma4(tmp_path):
    assert read_ollama_settings(tmp_path) == [
        "http://localhost:11434", "gemma4", "http://localhost:11434", "gemma4"]


def test_ollama_server_and_model_can_be_set(tmp_path):
    assert read_ollama_settings(tmp_path, OLLAMA_BASE_URL="http://ollama:11434", OLLAMA_MODEL="llama3.2") == [
        "http://ollama:11434", "llama3.2", "http://ollama:11434", "llama3.2"]


def test_empty_ollama_settings_fall_back_to_defaults(tmp_path):
    assert read_ollama_settings(tmp_path, OLLAMA_BASE_URL="", OLLAMA_MODEL="")[:2] == [
        "http://localhost:11434", "gemma4"]

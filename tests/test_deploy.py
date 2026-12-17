"""Checks of the deployment files: compose.yaml, .env.example and db/load_seed.sh."""
import os
import re
import stat
import subprocess
from pathlib import Path

import pytest

from buildadmin import seed

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = ROOT / "compose.yaml"
ENV_EXAMPLE = ROOT / ".env.example"
SCRIPT = ROOT / "db" / "load_seed.sh"
SCHEMA = ROOT / "db" / "schema.sql"


def service(name: str) -> str:
    """The text of one service block in compose.yaml."""
    text = COMPOSE.read_text(encoding="utf-8")
    match = re.search(rf"\n  {name}:\n(.*?)(?=\n  (?:#|[a-z][\w-]*:)|\nvolumes:|\Z)", text, re.S)
    assert match, f"no service {name}"
    return "\n  " + name + ":\n" + match.group(1)


def db_service() -> str:
    return service("db")


# ---------------------------------------------------------------------------
# compose.yaml: the db service
# ---------------------------------------------------------------------------

def test_image_is_the_official_postgres_pinned_to_a_major_version():
    assert re.search(r"^\s+image: postgres:\d+-alpine$", db_service(), re.M)
    assert "latest" not in db_service()


def test_database_is_published_on_localhost_only():
    service = db_service()
    assert '- "127.0.0.1:5432:5432"' in service
    ports = re.findall(r'^\s+- "([^"]*:\d+)"$', service, re.M)
    assert ports == ["127.0.0.1:5432:5432"]


def test_password_comes_from_the_environment_never_from_the_file():
    service = db_service()
    assert "POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?" in service
    assert not re.search(r"^\s+POSTGRES_PASSWORD:\s*[^$\s]", service, re.M)  # no literal value
    assert re.search(r"^POSTGRES_PASSWORD=$", ENV_EXAMPLE.read_text(encoding="utf-8"), re.M)


def test_data_lives_in_a_named_volume_at_the_postgres_18_path():
    service = db_service()
    assert "- buildadmin-db:/var/lib/postgresql\n" in service
    assert "/var/lib/postgresql/data" not in service  # the pre-18 path would break upgrades
    assert re.search(r"^volumes:\n  buildadmin-db:", COMPOSE.read_text(encoding="utf-8"), re.M)


def test_schema_runs_when_the_database_is_first_created():
    assert "./db/schema.sql:/docker-entrypoint-initdb.d/01-schema.sql:ro" in db_service()


def test_greek_aware_utf8_database():
    service = db_service()
    assert "--encoding=UTF8" in service and "--locale-provider=icu" in service and "--icu-locale=el-GR" in service


def test_healthcheck_and_hardening():
    service = db_service()
    assert "pg_isready" in service and "healthcheck:" in service
    assert "read_only: true" in service and "no-new-privileges:true" in service
    assert re.search(r"cap_drop:\n\s+- ALL", service)
    added = re.search(r"cap_add:\n((?:\s+- \w+\n)+)", service).group(1)
    assert sorted(re.findall(r"- (\w+)", added)) == ["CHOWN", "DAC_OVERRIDE", "FOWNER", "SETGID", "SETUID"]


def test_the_bot_service_does_not_wait_for_the_database_because_it_reports_an_outage_itself():
    text = COMPOSE.read_text(encoding="utf-8")
    bot = text[: text.index("\n  # PostgreSQL")]
    assert "depends_on" not in bot


# ---------------------------------------------------------------------------
# db/load_seed.sh
# ---------------------------------------------------------------------------

def schema_table_order():
    return re.findall(r"CREATE TABLE (\w+)", SCHEMA.read_text(encoding="utf-8"))


def load_order():
    text = SCRIPT.read_text(encoding="utf-8")
    return re.search(r"^tables=\(([^)]*)\)", text, re.M).group(1).split()


def test_script_is_executable_and_valid_bash():
    assert SCRIPT.stat().st_mode & stat.S_IXUSR
    subprocess.run(["bash", "-n", str(SCRIPT)], check=True)


def test_script_loads_every_table_with_referenced_tables_first():
    order = load_order()
    assert sorted(order) == sorted(seed.TABLE_COLUMNS)
    schema = SCHEMA.read_text(encoding="utf-8")
    for table, body in re.findall(r"CREATE TABLE (\w+) \((.*?)\n\);", schema, re.S):
        for referenced in re.findall(r"REFERENCES (\w+)", body):
            assert order.index(referenced) < order.index(table), (table, referenced)


@pytest.fixture
def fake_docker(tmp_path):
    """A `docker` command that records its arguments and what is piped into it."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    docker = bin_dir / "docker"
    docker.write_text('#!/bin/sh\necho "$@" > "$FAKE_DOCKER_ARGS"\ncat > "$FAKE_DOCKER_STDIN"\n', encoding="utf-8")
    docker.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}",
           "FAKE_DOCKER_ARGS": str(tmp_path / "args.txt"), "FAKE_DOCKER_STDIN": str(tmp_path / "stdin.sql")}
    return env, tmp_path / "args.txt", tmp_path / "stdin.sql"


@pytest.fixture
def seed_dir(tmp_path):
    folder = tmp_path / "seed"
    folder.mkdir()
    for name, columns in seed.TABLE_COLUMNS.items():
        (folder / f"{name}.csv").write_text(",".join(columns) + f"\nrow-of-{name}\n", encoding="utf-8")
    return folder


def run_script(env, *args, cwd=None):
    return subprocess.run(["bash", str(SCRIPT), *args], env=env, capture_output=True, text=True, cwd=cwd or ROOT)


def test_script_refuses_without_yes_and_does_not_touch_the_database(fake_docker, seed_dir):
    env, args_file, stdin_file = fake_docker
    result = run_script(env, str(seed_dir))
    assert result.returncode == 2 and "--yes" in result.stderr
    assert not args_file.exists()


def test_script_rejects_unknown_options(fake_docker):
    env, args_file, _ = fake_docker
    assert run_script(env, "--yes", "--drop-everything").returncode == 2
    assert not args_file.exists()


def test_script_streams_one_transaction_into_the_db_container(fake_docker, seed_dir):
    env, args_file, stdin_file = fake_docker
    result = run_script(env, "--yes", str(seed_dir))
    assert result.returncode == 0, result.stderr
    assert args_file.read_text().split() == [
        "compose", "exec", "-T", "db", "psql", "-v", "ON_ERROR_STOP=1", "-q", "-U", "buildadmin", "-d", "buildadmin"]
    sql = stdin_file.read_text(encoding="utf-8")
    lines = sql.splitlines()
    assert lines[0] == "BEGIN;" and lines[-1] == "COMMIT;"
    truncate = next(line for line in lines if line.startswith("TRUNCATE"))
    assert truncate == "TRUNCATE " + ", ".join(load_order()) + ";"
    copies = re.findall(r"^COPY (\w+) \([a-z_0-9,]+\) FROM STDIN WITH \(FORMAT csv, HEADER true\);$", sql, re.M)
    assert copies == load_order()
    assert sql.count("\n\\.\n") == len(load_order())
    for table in seed.TABLE_COLUMNS:  # each file is streamed after its COPY line
        assert f"COPY {table} ({','.join(seed.TABLE_COLUMNS[table])}) FROM STDIN WITH (FORMAT csv, HEADER true);\n{','.join(seed.TABLE_COLUMNS[table])}\nrow-of-{table}\n\\.\n" in sql


def test_script_uses_data_seed_in_the_current_directory_by_default(fake_docker, tmp_path):
    env, args_file, _ = fake_docker
    empty = tmp_path / "empty"
    empty.mkdir()
    result = run_script(env, "--yes", cwd=empty)  # no data/seed here
    assert result.returncode == 1 and "data/seed/admins.csv" in result.stderr
    assert not args_file.exists()


def test_script_stops_before_touching_the_database_if_a_file_is_missing(fake_docker, seed_dir):
    env, args_file, _ = fake_docker
    (seed_dir / "costs.csv").unlink()
    result = run_script(env, "--yes", str(seed_dir))
    assert result.returncode == 1 and "costs.csv" in result.stderr
    assert not args_file.exists()


def test_script_fails_when_the_database_command_fails(fake_docker, seed_dir, tmp_path):
    env, _, _ = fake_docker
    failing = tmp_path / "bin" / "docker"
    failing.write_text("#!/bin/sh\ncat > /dev/null\nexit 3\n", encoding="utf-8")
    result = run_script(env, "--yes", str(seed_dir))
    assert result.returncode == 3 and "Loaded" not in result.stdout


# ---------------------------------------------------------------------------
# compose.yaml: the adminer service (a web page for the database, off by default)
# ---------------------------------------------------------------------------

def test_adminer_only_starts_when_asked_for():
    assert 'profiles: ["tools"]' in service("adminer")
    assert "profiles" not in service("db") and "profiles" not in service("buildadmin")


def test_adminer_image_is_the_official_one_pinned_to_a_major_version():
    assert re.search(r"^\s+image: adminer:\d+$", service("adminer"), re.M)
    assert "latest" not in service("adminer")


def test_adminer_is_published_on_localhost_only():
    ports = re.findall(r'^\s+- "([^"]*:\d+)"$', service("adminer"), re.M)
    assert ports == ["127.0.0.1:8080:8080"]


def test_adminer_waits_for_a_healthy_database_and_targets_it_by_service_name():
    adminer = service("adminer")
    assert re.search(r"depends_on:\n\s+db:\n\s+condition: service_healthy", adminer)
    assert "ADMINER_DEFAULT_SERVER: db" in adminer


def test_adminer_has_no_credentials_in_the_file():
    adminer = service("adminer")
    assert "PASSWORD" not in adminer.upper() and "env_file" not in adminer


def test_adminer_hardening():
    adminer = service("adminer")
    assert "read_only: true" in adminer and "no-new-privileges:true" in adminer
    assert re.search(r"cap_drop:\n\s+- ALL", adminer) and "cap_add" not in adminer


def test_service_helper_does_not_mix_up_neighbouring_services():
    assert "adminer" not in service("db") and "postgres:" not in service("adminer")
    assert "5432" in service("db") and "5432" not in service("adminer")

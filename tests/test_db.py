"""Tests of buildadmin.db without a database: a stand-in connection records what would be sent."""
from contextlib import contextmanager
from datetime import date
from decimal import Decimal

import psycopg
import pytest

from buildadmin import config, db
from buildadmin.bills import InvalidBillError
from buildadmin.queries import QuerySpec
from helpers import make_bill, recent


class Rows:
    def __init__(self, rows):
        self.rows = rows

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return list(self.rows)


class StandInConnection:
    """Records every statement. `answers` maps a fragment of the SQL to rows, or to a function of the parameters."""

    def __init__(self, answers):
        self.statements = []
        self.answers = answers

    def execute(self, sql, params=None):
        self.statements.append((" ".join(sql.split()), params))
        for fragment, rows in self.answers.items():
            if fragment in sql:
                return Rows(rows(params) if callable(rows) else rows)
        raise AssertionError(f"unexpected SQL: {sql[:80]}")


@pytest.fixture
def stand_in(monkeypatch):
    def install(answers):
        conn = StandInConnection(answers)

        @contextmanager
        def connection():
            yield conn

        monkeypatch.setattr(db, "connection", connection)
        return conn
    return install


INVOICE_TYPES = {"SELECT invoice_type FROM invoice_types": lambda params: {
    ("water",): [{"invoice_type": "water"}], ("electricity",): [{"invoice_type": "electric power"}],
    ("other",): [{"invoice_type": "Others"}]}.get(params, [])}


# ---------------------------------------------------------------------------
# Saving a bill
# ---------------------------------------------------------------------------

def test_save_cost_inserts_one_row_with_all_values_as_parameters(stand_in):
    conn = stand_in({**INVOICE_TYPES, "INSERT INTO costs": [{"cost_key": "x"}]})
    bill = make_bill(issuer="ΕΥΔΑΠ ΑΕ", amount="25,00€")
    month, inserted = db.save_cost(bill, "20261216_bill.pdf", 42)
    assert (month, inserted) == (recent().strftime("%Y-%m"), True)
    insert_sql, params = conn.statements[-1]
    key, month_value, issuer, amount, issued, invoice_type, source_file, recorded_by = params
    assert len(key) == 12 and month_value == month and issuer == "ΕΥΔΑΠ ΑΕ"
    assert amount == Decimal("25.00") and issued == recent() and invoice_type == "water"
    assert (source_file, recorded_by) == ("20261216_bill.pdf", 42)
    assert "ON CONFLICT (cost_key) DO NOTHING" in insert_sql and "false" in insert_sql  # is_mock


def test_the_row_key_is_the_bots_bill_id(stand_in):
    from buildadmin import bills
    conn = stand_in({**INVOICE_TYPES, "INSERT INTO costs": [{"cost_key": "x"}]})
    bill = make_bill(issuer="ΔΕΗ ΑΕ", amount="63,00", bill_type="electricity", issue_date="2026-11-23")
    # (the date window is checked against today, so keep the key check independent of it)
    key = bills.generate_bill_id("ΔΕΗ ΑΕ", "2026-11-23", "63,00")
    assert key == "273947df984f"
    bill["issue_date"] = recent().isoformat()
    db.save_cost(bill, "f.pdf")
    assert conn.statements[-1][1][0] == bills.generate_bill_id("ΔΕΗ ΑΕ", recent().isoformat(), "63,00")


def test_the_same_bill_twice_is_reported_as_not_inserted(stand_in):
    stand_in({**INVOICE_TYPES, "INSERT INTO costs": []})  # ON CONFLICT DO NOTHING returns no row
    assert db.save_cost(make_bill(), "f.pdf")[1] is False


def test_bill_types_without_an_invoice_type_are_filed_under_others(stand_in):
    conn = stand_in({**INVOICE_TYPES, "INSERT INTO costs": [{"cost_key": "x"}]})
    db.save_cost(make_bill(bill_type="petrol"), "f.pdf")
    lookups = [params for sql, params in conn.statements if "FROM invoice_types" in sql]
    assert lookups == [("petrol",), ("other",)]
    assert conn.statements[-1][1][5] == "Others"


def test_nothing_the_user_typed_is_put_into_the_sql_text(stand_in):
    conn = stand_in({**INVOICE_TYPES, "INSERT INTO costs": [{"cost_key": "x"}]})
    evil = "x'); DROP TABLE costs; --"
    db.save_cost(make_bill(issuer=evil), "'; DROP TABLE costs; --", 1)
    for sql, params in conn.statements:
        assert "DROP" not in sql
    assert evil in conn.statements[-1][1]


def test_an_invalid_bill_is_rejected_before_any_connection(monkeypatch):
    def refuse():
        raise AssertionError("connected for an invalid bill")

    monkeypatch.setattr(db, "connection", refuse)
    with pytest.raises(InvalidBillError) as error:
        db.save_cost(make_bill(issue_date="2020-01-01"), "f.pdf")
    assert "outside the accepted period" in error.value.problems[0]


def test_an_amount_with_a_comma_and_euro_sign_is_stored_as_a_number(stand_in):
    conn = stand_in({**INVOICE_TYPES, "INSERT INTO costs": [{"cost_key": "x"}]})
    db.save_cost(make_bill(amount="1.234,50 €"), "f.pdf")
    assert conn.statements[-1][1][3] == Decimal("1234.50")


# ---------------------------------------------------------------------------
# The fixed queries
# ---------------------------------------------------------------------------

SUMMARY = {"count(*) AS count": [{"count": 3, "total": Decimal("479.90")}]}
ROWS = [{"issued_date": date(2026, 9, 5), "issuer": "Example Cleaning Co", "total_amount": Decimal("180.00"),
         "invoice_type": "cleaning costs", "bill_type": "cleaning"}]


def test_list_query_runs_two_statements_with_parameters_only(stand_in):
    conn = stand_in({**SUMMARY, "ORDER BY": ROWS})
    result = db.run_query(QuerySpec("list_bills", "2026-09", "cleaning costs"))
    assert (result.count, result.total, result.rows) == (3, Decimal("479.90"), ROWS)
    summary, listing = conn.statements
    assert summary[1] == ("2026-09", "cleaning costs", "cleaning costs")
    assert listing[1] == ("2026-09", "cleaning costs", "cleaning costs", config.QUERY_ROW_LIMIT)
    assert "LIMIT %s" in listing[0] and "'2026-09'" not in listing[0] and "cleaning costs" not in listing[0]


def test_total_query_does_not_list_rows(stand_in):
    conn = stand_in(SUMMARY)
    result = db.run_query(QuerySpec("total", "2026-09", None))
    assert result.rows == [] and result.count == 3 and len(conn.statements) == 1
    assert conn.statements[0][1] == ("2026-09", None, None)


def test_nothing_found_gives_zero_and_no_rows(stand_in):
    stand_in({"count(*) AS count": [{"count": 0, "total": 0}], "ORDER BY": []})
    result = db.run_query(QuerySpec("list_bills", "2020-01", None))
    assert (result.count, result.total, result.rows) == (0, Decimal(0), [])


def test_the_queries_can_only_read():
    import inspect
    source = inspect.getsource(db.run_query)
    for word in ("INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "TRUNCATE"):
        assert word not in source.upper().replace("ORDER BY", "")


# ---------------------------------------------------------------------------
# Connections and failures
# ---------------------------------------------------------------------------

def test_an_unreachable_database_raises_database_unavailable():
    for call in (lambda: db.save_cost(make_bill(), "f.pdf"), lambda: db.run_query(QuerySpec("total", "2026-09"))):
        with pytest.raises(db.DatabaseUnavailable):
            call()  # the test guard points the settings at a port where nothing listens
    assert db.check_connection() is False


def test_the_error_message_does_not_contain_the_password():
    with pytest.raises(db.DatabaseUnavailable) as error:
        with db.connection():
            pass
    assert config.DB_PASSWORD not in str(error.value)


def test_the_connection_uses_the_settings_and_timeouts(monkeypatch):
    seen = {}

    def fake_connect(conninfo, **kwargs):
        seen.update(conninfo=conninfo, **kwargs)
        raise psycopg.OperationalError("refused")

    monkeypatch.setattr(db.psycopg, "connect", fake_connect)
    monkeypatch.setattr(config, "DB_HOST", "db.example")
    monkeypatch.setattr(config, "DB_PORT", 6543)
    monkeypatch.setattr(config, "DB_NAME", "building")
    monkeypatch.setattr(config, "DB_USER", "bot")
    monkeypatch.setattr(config, "DB_CONNECT_TIMEOUT_S", 2)
    monkeypatch.setattr(config, "DB_STATEMENT_TIMEOUT_S", 7)
    with pytest.raises(db.DatabaseUnavailable):
        with db.connection():
            pass
    for part in ("host=db.example", "port=6543", "dbname=building", "user=bot", "connect_timeout=2"):
        assert part in seen["conninfo"]
    assert seen["options"] == "-c statement_timeout=7000"


class StandInPsycopgConnection:
    def __init__(self):
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def close(self):
        self.closed = True


def test_a_lost_connection_during_work_becomes_database_unavailable_and_is_closed(monkeypatch):
    conn = StandInPsycopgConnection()
    monkeypatch.setattr(db.psycopg, "connect", lambda *a, **k: conn)
    with pytest.raises(db.DatabaseUnavailable):
        with db.connection():
            raise psycopg.OperationalError("server closed the connection")
    assert conn.closed


def test_other_errors_are_not_hidden_as_an_outage(monkeypatch):
    conn = StandInPsycopgConnection()
    monkeypatch.setattr(db.psycopg, "connect", lambda *a, **k: conn)
    with pytest.raises(ValueError):
        with db.connection():
            raise ValueError("a bug")
    assert conn.closed


def test_database_settings_have_sensible_defaults():
    import subprocess
    import sys
    import os
    clean = {k: v for k, v in os.environ.items() if not k.startswith(("DB_", "POSTGRES_"))}
    code = "from buildadmin import config as c; print(c.DB_HOST, c.DB_PORT, c.DB_NAME, c.DB_USER, repr(c.DB_PASSWORD), c.DB_CONNECT_TIMEOUT_S, c.DB_STATEMENT_TIMEOUT_S)"
    out = subprocess.run([sys.executable, "-c", code], env=clean, capture_output=True, text=True, check=True).stdout.split()
    assert out == ["127.0.0.1", "5432", "buildadmin", "buildadmin", "''", "3", "10"]
    code2 = "from buildadmin import config as c; print(c.DB_PASSWORD, c.DB_PORT)"
    out = subprocess.run([sys.executable, "-c", code2], env={**clean, "POSTGRES_PASSWORD": "pw", "DB_PORT": "5499"},
                         capture_output=True, text=True, check=True).stdout.split()
    assert out == ["pw", "5499"]

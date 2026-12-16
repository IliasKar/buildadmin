"""Tests against a real PostgreSQL (the `db` container), in a scratch database that is created and
dropped for each test. They are skipped unless asked for:

    set -a; . ./.env; set +a          # makes POSTGRES_PASSWORD available
    RUN_DB_TESTS=1 uv run pytest tests/test_db_integration.py
"""
import os
import uuid
from datetime import date
from decimal import Decimal
from pathlib import Path

import psycopg
import pytest

from buildadmin import bills, config, db, seed
from buildadmin.queries import QuerySpec
from helpers import make_bill, recent

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_DB_TESTS") != "1" or not os.environ.get("POSTGRES_PASSWORD"),
    reason="set RUN_DB_TESTS=1 and POSTGRES_PASSWORD to test against a real PostgreSQL")

SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"


@pytest.fixture
def scratch_db(monkeypatch):
    """A new empty database with the real schema and the invoice types; dropped afterwards."""
    password = os.environ["POSTGRES_PASSWORD"]
    name = "bot_test_" + uuid.uuid4().hex[:8]
    admin = psycopg.connect(host="127.0.0.1", port=5432, dbname="postgres", user="buildadmin", password=password, autocommit=True)
    admin.execute(f'CREATE DATABASE "{name}"')
    with psycopg.connect(host="127.0.0.1", port=5432, dbname=name, user="buildadmin", password=password, autocommit=True) as conn:
        conn.execute(SCHEMA.read_text(encoding="utf-8"))
        for invoice_type, issuer, bill_type, _ in seed.INVOICE_TYPES:
            conn.execute("INSERT INTO invoice_types (invoice_key, issuer, invoice_type, bill_type) VALUES (%s, %s, %s, %s)",
                         (seed.surrogate_key(issuer, invoice_type), issuer or None, invoice_type, bill_type))
    monkeypatch.setattr(config, "DB_PORT", 5432)
    monkeypatch.setattr(config, "DB_NAME", name)
    monkeypatch.setattr(config, "DB_PASSWORD", password)
    try:
        yield name
    finally:
        admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')
        admin.close()


def rows(sql, params=()):
    with db.connection() as conn:
        return conn.execute(sql, params).fetchall()


def test_save_cost_stores_every_field(scratch_db):
    bill = make_bill(bill_type="electricity", issuer="ΔΕΗ ΑΕ", amount="1.234,50 €")
    month, inserted = db.save_cost(bill, "f.pdf", 42)
    assert (month, inserted) == (recent().strftime("%Y-%m"), True)
    (row,) = rows("SELECT * FROM costs")
    assert row["cost_key"].strip() == bills.generate_bill_id("ΔΕΗ ΑΕ", recent().isoformat(), "1.234,50 €")
    assert (row["month"], row["issuer"], row["total_amount"], row["issued_date"]) == (month, "ΔΕΗ ΑΕ", Decimal("1234.50"), recent())
    assert (row["invoice_type"], row["is_mock"], row["source_file"], row["recorded_by"]) == ("electric power", False, "f.pdf", 42)
    assert row["recorded_at"] is not None


def test_the_same_bill_twice_is_one_row(scratch_db):
    assert db.save_cost(make_bill(), "a.pdf")[1] is True
    assert db.save_cost(make_bill(), "b.pdf")[1] is False
    assert len(rows("SELECT 1 FROM costs")) == 1


@pytest.mark.parametrize("bill_type, expected", [
    ("water", "water"), ("gas", "gas"), ("cleaning", "cleaning costs"), ("maintenance", "maintenance costs"),
    ("electricity", "electric power"), ("other", "Others"), ("petrol", "Others"), ("insurance", "Others"), ("elevator", "Others")])
def test_every_bill_type_finds_an_invoice_type(scratch_db, bill_type, expected):
    db.save_cost(make_bill(bill_type=bill_type), "f.pdf")
    assert rows("SELECT invoice_type FROM costs")[0]["invoice_type"] == expected


def test_text_with_sql_in_it_is_stored_as_plain_text(scratch_db):
    evil = "x'); DROP TABLE costs; --"
    db.save_cost(make_bill(issuer=evil), evil, 1)
    (row,) = rows("SELECT issuer, source_file FROM costs")
    assert (row["issuer"], row["source_file"]) == (evil, evil)


def test_negative_amounts_are_kept(scratch_db):
    db.save_cost(make_bill(amount="-12,30"), "f.pdf")
    assert rows("SELECT total_amount FROM costs")[0]["total_amount"] == Decimal("-12.30")


def seed_september(issuer_prefix="Company"):
    for n, (day, kind, amount) in enumerate([("2026-09-05", "cleaning", "180.00"), ("2026-09-12", "electricity", "59.90"),
                                             ("2026-09-20", "maintenance", "240.00"), ("2026-10-02", "water", "138.45")]):
        with db.connection() as conn:
            conn.execute("""INSERT INTO costs (cost_key, month, issuer, total_amount, issued_date, invoice_type)
                            VALUES (%s, %s, %s, %s, %s, %s)""",
                         (f"{n:012d}", day[:7], f"{issuer_prefix} {n}", Decimal(amount), date.fromisoformat(day),
                          {"cleaning": "cleaning costs", "electricity": "electric power", "maintenance": "maintenance costs", "water": "water"}[kind]))


def test_list_query_returns_the_months_bills_in_date_order_with_the_total(scratch_db):
    seed_september()
    result = db.run_query(QuerySpec("list_bills", "2026-09"))
    assert (result.count, result.total) == (3, Decimal("479.90"))
    assert [r["issued_date"].isoformat() for r in result.rows] == ["2026-09-05", "2026-09-12", "2026-09-20"]
    assert [r["bill_type"] for r in result.rows] == ["cleaning", "electricity", "maintenance"]


def test_the_type_filter_narrows_the_list_and_the_total(scratch_db):
    seed_september()
    result = db.run_query(QuerySpec("list_bills", "2026-09", "electric power"))
    assert (result.count, result.total, len(result.rows)) == (1, Decimal("59.90"), 1)
    assert db.run_query(QuerySpec("total", "2026-09", "water")).count == 0


def test_total_query_gives_the_sum_without_rows(scratch_db):
    seed_september()
    result = db.run_query(QuerySpec("total", "2026-09"))
    assert (result.count, result.total, result.rows) == (3, Decimal("479.90"), [])


def test_an_empty_month_gives_zero(scratch_db):
    result = db.run_query(QuerySpec("list_bills", "2020-01"))
    assert (result.count, result.total, result.rows) == (0, Decimal(0), [])


def test_the_list_is_limited_but_the_count_and_total_are_complete(scratch_db, monkeypatch):
    seed_september()
    monkeypatch.setattr(config, "QUERY_ROW_LIMIT", 2)
    result = db.run_query(QuerySpec("list_bills", "2026-09"))
    assert (result.count, result.total, len(result.rows)) == (3, Decimal("479.90"), 2)


def test_a_statement_that_takes_too_long_is_cut_off(scratch_db, monkeypatch):
    monkeypatch.setattr(config, "DB_STATEMENT_TIMEOUT_S", 1)
    with pytest.raises(db.DatabaseUnavailable):
        with db.connection() as conn:
            conn.execute("SELECT pg_sleep(3)")


def test_the_schema_rejects_what_the_bot_should_never_send(scratch_db):
    with pytest.raises(psycopg.errors.CheckViolation):
        with db.connection() as conn:
            conn.execute("""INSERT INTO costs (cost_key, month, issuer, total_amount, issued_date, invoice_type)
                            VALUES ('aaaaaaaaaaaa', '2026-12', 'x', 1, '2026-11-01', 'gas')""")  # month does not match the date


def test_check_connection_is_true_for_a_working_database(scratch_db):
    assert db.check_connection() is True

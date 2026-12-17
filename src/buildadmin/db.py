"""PostgreSQL access: saving confirmed bills and the fixed queries that answer questions.

Every statement is parameterised. Connections are opened per operation (a few per day) with
short timeouts. If the database cannot be reached, DatabaseUnavailable is raised and the caller
tells the administrator; nothing is lost because the bill stays pending.
"""
import logging
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from decimal import Decimal

import psycopg
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row

from . import config
from .bills import InvalidBillError, clean_amount, generate_bill_id, parse_amount, parse_issue_date, validate_bill
from .queries import QuerySpec

logger = logging.getLogger(__name__)


class DatabaseUnavailable(Exception):
    """The database could not be reached or did not answer in time."""


@dataclass
class QueryResult:
    count: int                # all bills that match
    total: Decimal            # their sum
    rows: list[dict]          # the first config.QUERY_ROW_LIMIT of them (empty for a 'total' query)
    admins: list[dict] = field(default_factory=list)  # active administrators (only for 'list_admins')


@contextmanager
def connection():
    """A connection that commits when the block ends normally and rolls back on an error."""
    conninfo = make_conninfo(
        host=config.DB_HOST, port=config.DB_PORT, dbname=config.DB_NAME, user=config.DB_USER,
        password=config.DB_PASSWORD, connect_timeout=config.DB_CONNECT_TIMEOUT_S)
    try:
        conn = psycopg.connect(
            conninfo, row_factory=dict_row,
            options=f"-c statement_timeout={config.DB_STATEMENT_TIMEOUT_S * 1000}")
    except psycopg.OperationalError as e:
        raise DatabaseUnavailable(str(e).strip()) from e
    try:
        with conn:
            yield conn
    except (psycopg.OperationalError, psycopg.InterfaceError) as e:  # connection lost, timeout
        raise DatabaseUnavailable(str(e).strip()) from e
    finally:
        conn.close()


def invoice_type_for(conn, bill_type: str) -> str:
    """The invoice type of a bill type. Bill types without an invoice type of their own
    (petrol, insurance, elevator) are filed under the one for 'other' (Others)."""
    for wanted in (bill_type, "other"):
        row = conn.execute("SELECT invoice_type FROM invoice_types WHERE bill_type = %s", (wanted,)).fetchone()
        if row:
            return row["invoice_type"]
    raise LookupError("invoice_types has no entry for 'other'")


def save_cost(bill: dict, source_file: str, recorded_by: int | None = None) -> tuple[str, bool]:
    """Insert a confirmed bill into costs. Returns (month, inserted); inserted is False when the
    same bill (same key) is already there. Raises InvalidBillError or DatabaseUnavailable."""
    problems = validate_bill(bill)
    if problems:
        raise InvalidBillError(problems)
    issued = parse_issue_date(bill["issue_date"]).date()
    amount = parse_amount(clean_amount(bill["amount"]))
    key = generate_bill_id(bill["issuer"], bill["issue_date"], bill["amount"])
    month = issued.strftime("%Y-%m")
    with connection() as conn:
        invoice_type = invoice_type_for(conn, bill["bill_type"])
        row = conn.execute(
            """INSERT INTO costs (cost_key, month, issuer, total_amount, issued_date, invoice_type, is_mock,
                                  source_file, recorded_at, recorded_by)
               VALUES (%s, %s, %s, %s, %s, %s, false, %s, now(), %s)
               ON CONFLICT (cost_key) DO NOTHING
               RETURNING cost_key""",
            (key, month, bill["issuer"], amount, issued, invoice_type, source_file, recorded_by)).fetchone()
    logger.info("Bill %s %s in the database (month %s)", key, "saved" if row else "already there", month)
    return month, row is not None


def run_query(spec: QuerySpec) -> QueryResult:
    """Run one of the fixed queries. The spec was checked by queries.parse_query."""
    started = time.perf_counter()
    if spec.query == "list_admins":
        with connection() as conn:
            admins = conn.execute(
                """SELECT admin_name, admin_surname, telegram_username FROM admins
                   WHERE is_active ORDER BY admin_surname, admin_name, admin_key""").fetchall()
        logger.info("Query list_admins: %d active administrators, %.0f ms",
                    len(admins), (time.perf_counter() - started) * 1000)
        return QueryResult(count=len(admins), total=Decimal(0), rows=[], admins=admins)
    filters = (spec.month, spec.invoice_type, spec.invoice_type)
    # `where` is a fixed text; the values are always passed as parameters
    where = "c.month = %s AND (%s::text IS NULL OR c.invoice_type = %s)"
    with connection() as conn:
        summary = conn.execute(
            f"SELECT count(*) AS count, coalesce(sum(c.total_amount), 0) AS total FROM costs c WHERE {where}",
            filters).fetchone()
        rows = []
        if spec.query == "list_bills":
            rows = conn.execute(
                f"""SELECT c.issued_date, c.issuer, c.total_amount, c.invoice_type, t.bill_type
                    FROM costs c JOIN invoice_types t ON t.invoice_type = c.invoice_type
                    WHERE {where}
                    ORDER BY c.issued_date, c.issuer, c.cost_key
                    LIMIT %s""",
                (*filters, config.QUERY_ROW_LIMIT)).fetchall()
    logger.info("Query %s month=%s type=%s: %d bills, %d listed, %.0f ms",
                spec.query, spec.month, spec.invoice_type, summary["count"], len(rows),
                (time.perf_counter() - started) * 1000)
    return QueryResult(count=summary["count"], total=Decimal(summary["total"]), rows=rows)


def check_connection() -> bool:
    """True if the database answers (used for a startup message only)."""
    try:
        with connection() as conn:
            conn.execute("SELECT 1")
        return True
    except DatabaseUnavailable:
        return False

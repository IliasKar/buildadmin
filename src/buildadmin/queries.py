"""The questions the bot can answer from the database.

The chat model turns a question into a request such as
    DATA_QUERY {"query": "list_bills", "month": "2026-09", "invoice_type": null}
and this module checks that request strictly. Only the queries listed here exist; the model never
writes SQL, and nothing it says is put into a query except as a checked parameter.
"""
import json
import re
from dataclasses import dataclass

from . import config

QUERY_MARKER = "DATA_QUERY"
QUERIES = ("list_bills", "total", "list_admins")  # show the bills of a month; add them up; the active administrators
MONTH_QUERIES = ("list_bills", "total")  # the queries that need a month

_MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
_REQUEST = re.compile(r"DATA_QUERY\s*(\{[^{}]*\})", re.S)


@dataclass(frozen=True)
class QuerySpec:
    query: str
    month: str = ""                 # YYYY-MM (empty for queries that need no month)
    invoice_type: str | None = None  # one of config.INVOICE_TYPE_NAMES, or None for all types


class QueryNotUnderstood(ValueError):
    """The model's request was not a valid query."""


def looks_like_query(reply: str) -> bool:
    """True if the model answered with a data request instead of text (valid or not)."""
    return reply.strip().strip("`").lstrip().startswith(QUERY_MARKER) and len(reply) < 500


def parse_query(reply: str) -> QuerySpec:
    """Check the model's request. Raises QueryNotUnderstood for anything that is not a known
    query with a valid month (the month is required) and a known invoice type (or none)."""
    match = _REQUEST.search(reply)
    if not match:
        raise QueryNotUnderstood("no request found")
    try:
        data = json.loads(match.group(1))
    except json.JSONDecodeError:
        raise QueryNotUnderstood("not valid JSON") from None
    if not isinstance(data, dict):
        raise QueryNotUnderstood("not an object")
    query = data.get("query")
    if query not in QUERIES:
        raise QueryNotUnderstood(f"unknown query {query!r}")
    if query == "list_admins":
        return QuerySpec(query=query)
    month = data.get("month")
    if not isinstance(month, str) or not _MONTH.match(month.strip()):
        raise QueryNotUnderstood(f"invalid month {month!r}")
    invoice_type = data.get("invoice_type")
    if invoice_type is not None:
        known = {name.casefold(): name for name in config.INVOICE_TYPE_NAMES}
        if not isinstance(invoice_type, str) or invoice_type.strip().casefold() not in known:
            raise QueryNotUnderstood(f"unknown invoice type {invoice_type!r}")
        invoice_type = known[invoice_type.strip().casefold()]
    return QuerySpec(query=query, month=month.strip(), invoice_type=invoice_type)

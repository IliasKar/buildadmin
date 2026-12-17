import pytest

from buildadmin import config, queries
from buildadmin.queries import QueryNotUnderstood, QuerySpec


def request(**fields):
    import json
    return "DATA_QUERY " + json.dumps({"query": "list_bills", "month": "2026-09", "invoice_type": None, **fields})


@pytest.mark.parametrize("reply, expected", [
    ('DATA_QUERY {"query": "list_bills", "month": "2026-09", "invoice_type": null}', QuerySpec("list_bills", "2026-09", None)),
    ('DATA_QUERY {"query":"total","month":"2026-11","invoice_type":"electric power"}', QuerySpec("total", "2026-11", "electric power")),
    ('DATA_QUERY {"query": "list_bills", "month": "2026-10", "invoice_type": "cleaning costs"}', QuerySpec("list_bills", "2026-10", "cleaning costs")),
    ('  DATA_QUERY   {"query": "total", "month": " 2026-01 ", "invoice_type": null}\n', QuerySpec("total", "2026-01", None)),
    ('DATA_QUERY {"query": "list_bills", "month": "2026-09"}', QuerySpec("list_bills", "2026-09", None)),  # type left out
    ('DATA_QUERY {"query": "total", "month": "2026-12", "invoice_type": "ELECTRIC POWER"}', QuerySpec("total", "2026-12", "electric power")),
    ('DATA_QUERY {"query": "total", "month": "2026-12", "invoice_type": "others"}', QuerySpec("total", "2026-12", "Others")),
    ('DATA_QUERY {"query": "total", "month": "2026-12", "invoice_type": null}\nHere are the totals.', QuerySpec("total", "2026-12", None)),
    ('DATA_QUERY {"query": "list_admins", "month": null, "invoice_type": null}', QuerySpec("list_admins")),
    ('DATA_QUERY {"query": "list_admins"}', QuerySpec("list_admins")),
    ('DATA_QUERY {"query": "list_admins", "month": "junk", "invoice_type": "heating"}', QuerySpec("list_admins")),  # ignored
])
def test_a_valid_request_is_accepted(reply, expected):
    assert queries.parse_query(reply) == expected


@pytest.mark.parametrize("reply", [
    "DATA_QUERY",
    "DATA_QUERY not json",
    "DATA_QUERY [1, 2]",
    'DATA_QUERY {"query": "list_bills"',                                                   # broken JSON
    'DATA_QUERY {"query": "drop_table", "month": "2026-09", "invoice_type": null}',        # unknown query
    'DATA_QUERY {"query": "list_bills", "month": null, "invoice_type": null}',            # the month is required
    'DATA_QUERY {"query": "list_bills", "invoice_type": null}',
    'DATA_QUERY {"query": "list_bills", "month": "2026-13", "invoice_type": null}',
    'DATA_QUERY {"query": "list_bills", "month": "2026-9", "invoice_type": null}',
    'DATA_QUERY {"query": "list_bills", "month": "September", "invoice_type": null}',
    'DATA_QUERY {"query": "list_bills", "month": 202609, "invoice_type": null}',
    'DATA_QUERY {"query": "list_bills", "month": "2026-09\'; DROP TABLE costs;--", "invoice_type": null}',
    'DATA_QUERY {"query": "list_bills", "month": "2026-09", "invoice_type": "heating"}',  # unknown type
    'DATA_QUERY {"query": "list_bills", "month": "2026-09", "invoice_type": 5}',
    'DATA_QUERY {"query": "list_bills", "month": "2026-09", "invoice_type": "gas\' OR \'1\'=\'1"}',
    'DATA_QUERY {"query": ["list_bills"], "month": "2026-09", "invoice_type": null}',
    "no marker here",
    "",
])
def test_anything_else_is_not_understood(reply):
    with pytest.raises(QueryNotUnderstood):
        queries.parse_query(reply)


def test_only_known_queries_and_types_exist():
    assert queries.QUERIES == ("list_bills", "total", "list_admins")
    assert set(config.INVOICE_TYPE_NAMES) == {"cleaning costs", "electric power", "gas", "maintenance costs", "water", "Others"}


@pytest.mark.parametrize("reply, expected", [
    ('DATA_QUERY {"query": "total", "month": "2026-09", "invoice_type": null}', True),
    ("  DATA_QUERY {}", True),
    ("```\nDATA_QUERY {}\n```", True),
    ("DATA_QUERY with no object at all", True),   # the model tried; parse_query will say it was not understood
    ("Here is DATA_QUERY in the middle", False),
    ("Normal answer about the elevator.", False),
    ("UPLOAD_REQUEST", False),
    ("DATA_QUERY " + "x" * 600, False),            # far too long to be a request
    ("", False),
])
def test_the_data_request_is_recognised_at_the_start_of_the_reply(reply, expected):
    assert queries.looks_like_query(reply) is expected


def test_a_request_wrapped_in_backticks_still_parses():
    reply = '```\nDATA_QUERY {"query": "total", "month": "2026-09", "invoice_type": null}\n```'
    assert queries.parse_query(reply) == QuerySpec("total", "2026-09", None)


def test_the_spec_cannot_be_changed_after_checking():
    spec = queries.parse_query(request())
    with pytest.raises(Exception):
        spec.month = "2000-01"

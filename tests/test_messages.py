"""The answers to data questions, built by the program from the query result."""
from datetime import date
from decimal import Decimal

import pytest

from buildadmin import config, messages
from buildadmin.db import QueryResult
from buildadmin.queries import QuerySpec

LANGUAGES = ["English", "Greek", "German", "French", "Italian", "Portuguese", "Spanish", "Hindi", "Thai", "Chinese"]


def row(day, issuer, amount, invoice_type="electric power"):
    return {"issued_date": date.fromisoformat(day), "issuer": issuer, "total_amount": Decimal(amount),
            "invoice_type": invoice_type, "bill_type": config.INVOICE_TYPE_BILL_TYPE[invoice_type]}


RESULT = QueryResult(count=2, total=Decimal("239.90"), rows=[
    row("2026-09-05", "Example Cleaning Co", "180.00", "cleaning costs"), row("2026-09-12", "ΔΕΗ ΑΕ", "59.90")])


def test_a_list_has_a_title_one_line_per_bill_and_a_summary_line():
    text = messages.msg_query_result(QuerySpec("list_bills", "2026-09"), RESULT, "English")
    assert text.splitlines() == [
        "📋 Bills for 2026-09",
        "",
        "• 2026-09-05  Example Cleaning Co  cleaning  180.00 €",
        "• 2026-09-12  ΔΕΗ ΑΕ  electricity  59.90 €",
        "",
        "Number of bills: 2, total: 239.90 €",
    ]


def test_a_list_in_greek_uses_greek_words_and_the_same_numbers():
    text = messages.msg_query_result(QuerySpec("list_bills", "2026-09"), RESULT, "Greek")
    assert text.startswith("📋 Λογαριασμοί για 2026-09")
    assert "• 2026-09-12  ΔΕΗ ΑΕ  ηλεκτρισμός  59.90 €" in text and "σύνολο: 239.90 €" in text


def test_a_total_question_gets_one_short_answer_without_a_list():
    text = messages.msg_query_result(QuerySpec("total", "2026-09"), QueryResult(2, Decimal("239.90"), []), "English")
    assert text == "💶 Total for 2026-09: 239.90 €\nNumber of bills: 2"


def test_the_type_filter_is_named_in_the_users_language():
    spec = QuerySpec("total", "2026-11", "electric power")
    result = QueryResult(1, Decimal("63"), [])
    assert "Total for 2026-11 (electricity): 63.00 €" in messages.msg_query_result(spec, result, "English")
    assert "Σύνολο για 2026-11 (ηλεκτρισμός): 63.00 €" in messages.msg_query_result(spec, result, "Greek")
    assert "(Strom)" in messages.msg_query_result(spec, result, "German")


def test_nothing_found_says_so_with_the_month_and_the_type():
    empty = QueryResult(0, Decimal(0), [])
    assert messages.msg_query_result(QuerySpec("list_bills", "2020-01"), empty, "English") == "No bills found for 2020-01."
    assert messages.msg_query_result(QuerySpec("total", "2020-01", "water"), empty, "English") == "No bills found for 2020-01 (water)."
    assert messages.msg_query_result(QuerySpec("list_bills", "2020-01"), empty, "Greek") == "Δεν βρέθηκαν λογαριασμοί για 2020-01."


def test_a_cut_list_says_how_many_are_not_shown():
    result = QueryResult(count=35, total=Decimal("700.00"), rows=[row("2026-09-01", "X", "20.00")] * 30)
    lines = messages.msg_query_result(QuerySpec("list_bills", "2026-09"), result, "English").splitlines()
    assert lines[-3:] == ["… and 5 more are not shown.", "", "Number of bills: 35, total: 700.00 €"]


def test_a_missing_issuer_is_shown_as_a_dash_and_amounts_have_two_decimals():
    result = QueryResult(1, Decimal("5"), [row("2026-09-01", "", "5", "gas")])
    assert "• 2026-09-01  —  gas  5.00 €" in messages.msg_query_result(QuerySpec("list_bills", "2026-09"), result, "English")


def test_a_full_page_of_bills_fits_in_one_telegram_message():
    long_row = row("2026-09-01", "A very long company name that goes on and on and on Ltd", "1234567.89", "maintenance costs")
    result = QueryResult(count=config.QUERY_ROW_LIMIT, total=Decimal("1"), rows=[long_row] * config.QUERY_ROW_LIMIT)
    for language in LANGUAGES:
        assert len(messages.msg_query_result(QuerySpec("list_bills", "2026-09"), result, language)) < 4096


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_answer_exists_in_every_language_without_leftover_placeholders(language):
    spec = QuerySpec("list_bills", "2026-09", "water")
    texts = [
        messages.msg_query_result(spec, RESULT, language),
        messages.msg_query_result(QuerySpec("total", "2026-09", "water"), RESULT, language),
        messages.msg_query_result(spec, QueryResult(0, Decimal(0), []), language),
        messages.msg_query_result(spec, QueryResult(40, Decimal(1), RESULT.rows), language),
        messages.msg_query_not_understood(language), messages.msg_query_failed(language),
        messages.msg_database_unavailable(language),
    ]
    for text in texts:
        assert text and "{" not in text and "}" not in text


def test_the_messages_that_ask_the_user_to_act_keep_the_keywords():
    for language in LANGUAGES:
        text = messages.msg_database_unavailable(language)
        assert "/cancel" in text and " ok" in text

ADMINS = [{"admin_name": "Ada", "admin_surname": "Example", "telegram_username": "ada_example"},
          {"admin_name": "Bob", "admin_surname": "Sample", "telegram_username": ""}]
def admins_result(admins):
    return QueryResult(count=len(admins), total=Decimal(0), rows=[], admins=admins)
def test_one_administrator_is_shown_with_the_telegram_username():
    text = messages.msg_query_result(QuerySpec("list_admins"), admins_result(ADMINS[:1]), "English")
    assert text == "👤 The current administrator of the building:\n\n• Ada Example (@ada_example)"
def test_several_administrators_get_the_plural_heading_and_a_missing_username_is_left_out():
    text = messages.msg_query_result(QuerySpec("list_admins"), admins_result(ADMINS), "English")
    assert text.splitlines() == ["👤 The current administrators of the building:", "", "• Ada Example (@ada_example)", "• Bob Sample"]
def test_no_active_administrator_has_its_own_message():
    assert messages.msg_query_result(QuerySpec("list_admins"), admins_result([]), "English") == "No active administrator is recorded."
@pytest.mark.parametrize("language", LANGUAGES)
def test_the_administrator_answers_exist_in_every_language(language):
    for result in (admins_result(ADMINS[:1]), admins_result(ADMINS), admins_result([])):
        assert messages.msg_query_result(QuerySpec("list_admins"), result, language)

from datetime import date, timedelta

import pytest

from buildadmin import bills
from helpers import make_bill


@pytest.mark.parametrize("raw, expected", [
    ("63,00", "63.00"),
    ("€ 63.00", "63.00"),
    ("1.234,00", "1234.00"),
    ("1,234.50", "1234.50"),
    ("€ 12,5", "12.50"),
    ("63", "63.00"),
    ("63.000", "63000.00"),
    ("1.234.567,89", "1234567.89"),
    ("-12,30", "-12.30"),
    ("63,00€", "63.00"),
    ("EUR 5.5", "5.50"),
])
def test_clean_amount(raw, expected):
    assert bills.clean_amount(raw) == expected


def test_clean_amount_unparsable_returns_input():
    assert bills.clean_amount("NOT_FOUND") == "NOT_FOUND"


@pytest.mark.parametrize("raw", ["11/11/2026", "2026-11-11", "11-11-2026", "11.11.2026"])
def test_parse_issue_date(raw):
    dt = bills.parse_issue_date(raw)
    assert (dt.year, dt.month, dt.day) == (2026, 11, 11)


def test_parse_issue_date_invalid():
    assert bills.parse_issue_date("NOT_FOUND") is None


FALLBACK = {"bill_type": "fb", "issuer": "fb", "issue_date": "fb", "amount": "fb"}


def test_parse_bill_json_plain_and_fenced():
    raw = '{"bill_type": "water", "issuer": "EYDAP", "issue_date": "01/11/2026", "amount": "10"}'
    expected = {"bill_type": "water", "issuer": "EYDAP", "issue_date": "2026-11-01", "amount": "10"}
    assert bills._parse_bill_json(raw, FALLBACK) == expected
    assert bills._parse_bill_json(f"```json\n{raw}\n```", FALLBACK) == expected


def test_parse_bill_json_missing_fields_and_garbage():
    out = bills._parse_bill_json('{"bill_type": "gas"}', FALLBACK)
    assert out == {"bill_type": "gas", "issuer": "", "issue_date": "", "amount": ""}
    assert bills._parse_bill_json("not json", FALLBACK) == FALLBACK


def test_generate_bill_id_is_stable_and_case_insensitive():
    a = bills.generate_bill_id("EYDAP", "01/11/2026", "10.00")
    assert a == bills.generate_bill_id(" eydap ", "01/11/2026", "10.00")
    assert a != bills.generate_bill_id("EYDAP", "01/11/2026", "11.00")
    assert len(a) == 12


def test_parse_bill_json_with_surrounding_text_and_non_objects():
    raw = 'Here you go:\n```json\n{"bill_type": "gas", "issuer": "X", "issue_date": "1", "amount": "2"}\n```\nDone.'
    assert bills._parse_bill_json(raw, FALLBACK)["issuer"] == "X"
    assert bills._parse_bill_json("[1, 2, 3]", FALLBACK) == FALLBACK
    assert bills._parse_bill_json('"just a string"', FALLBACK) == FALLBACK
    assert bills._parse_bill_json("", FALLBACK) == FALLBACK


def test_parse_bill_json_converts_non_string_values():
    out = bills._parse_bill_json('{"bill_type": "gas", "issuer": null, "issue_date": 5, "amount": 63.5}', FALLBACK)
    assert out["amount"] == "63.5" and out["issue_date"] == "5"


def test_bill_id_ignores_formatting_differences():
    base = bills.generate_bill_id("EYDAP", "05/11/2026", "63,00")
    assert base == bills.generate_bill_id("  eydap ", "2026-11-05", "63.00 €")
    assert base == bills.generate_bill_id("EYDAP", "05.11.2026", "€63")


def test_parse_correction_list():
    assert bills.parse_correction_list("water; EYDAP; 11-11-2026; 63,00") == {
        "bill_type": "water", "issuer": "EYDAP", "issue_date": "2026-11-11", "amount": "63,00"}
    assert bills.parse_correction_list("water - EYDAP - 11/11/2026 - 63") is None
    assert bills.parse_correction_list("change the date to 11-11-2026 - and amount; 5") is None
    assert bills.parse_correction_list("a; b; c; ") is None


@pytest.mark.parametrize("raw, expected", [
    ("ΔΕΗ (DEH A.E.)", "ΔΕΗ"),
    ("ΔΕΗ Α.Ε.", "ΔΕΗ Α.Ε."),
    ("ACME S.A. (Greece)", "ACME S.A."),
    ("A (B (C)) D", "A D"),
    ("(only parens)", "(only parens)"),
    ("  EYDAP  ", "EYDAP"),
])
def test_clean_issuer(raw, expected):
    assert bills.clean_issuer(raw) == expected


def test_parse_bill_json_cleans_issuer():
    raw = '{"bill_type": "x", "issuer": "ΔΕΗ (DEH A.E.)", "issue_date": "1", "amount": "2"}'
    assert bills._parse_bill_json(raw, FALLBACK)["issuer"] == "ΔΕΗ"


def test_correction_list_cleans_issuer():
    assert bills.parse_correction_list("x; ΔΕΗ (DEH); 1; 2")["issuer"] == "ΔΕΗ"


@pytest.mark.parametrize("raw, expected", [
    ("Electricity/Energy", "electricity"),
    ("WATER", "water"),
    ("petrol", "petrol"),
    ("Lift maintenance", "maintenance"),
    ("telecom", "other"),
    ("", "other"),
])
def test_normalize_bill_type(raw, expected):
    assert bills.normalize_bill_type(raw) == expected


def test_normalize_bill_empties_not_found_issuer_and_isoformats_date():
    out = bills.normalize_bill({"bill_type": "Gas", "issuer": "NOT_FOUND",
                            "issue_date": "23/11/2026", "amount": " 63,00€ "})
    assert out == {"bill_type": "gas", "issuer": "", "issue_date": "2026-11-23", "amount": "63,00€"}


def test_normalize_bill_strips_control_characters_in_issuer():
    out = bills.normalize_bill({"bill_type": "gas", "issuer": "ACME\nCorp\x00", "issue_date": "", "amount": ""})
    assert out["issuer"] == "ACME Corp"


def test_date_window_months_back():
    assert bills.date_window(date(2026, 12, 14), 6) == (date(2026, 6, 14), date(2026, 12, 14))
    assert bills.date_window(date(2026, 3, 31), 6) == (date(2025, 9, 30), date(2026, 3, 31))
    assert bills.date_window(date(2026, 8, 31), 6) == (date(2026, 2, 28), date(2026, 8, 31))


def test_validate_bill_ok_including_empty_issuer_and_negative_amount():
    assert bills.validate_bill(make_bill()) == []
    assert bills.validate_bill(make_bill(issuer="")) == []
    assert bills.validate_bill(make_bill(amount="-12,30")) == []
    assert bills.validate_bill(make_bill(amount="9999999")) == []


def test_validate_bill_date_window_edges():
    today = date(2026, 12, 14)
    earliest, latest = bills.date_window(today)
    assert bills.validate_bill(make_bill(issue_date=earliest.isoformat()), today) == []
    assert bills.validate_bill(make_bill(issue_date=latest.isoformat()), today) == []
    too_old = (earliest - timedelta(days=1)).isoformat()
    future = (latest + timedelta(days=1)).isoformat()
    assert "outside the accepted period" in bills.validate_bill(make_bill(issue_date=too_old), today)[0]
    assert "outside the accepted period" in bills.validate_bill(make_bill(issue_date=future), today)[0]


@pytest.mark.parametrize("overrides, fragment", [
    ({"issue_date": "NOT_FOUND"}, "Issue date"),
    ({"issue_date": ""}, "Issue date"),
    ({"amount": "NOT_FOUND"}, "Amount"),
    ({"amount": ""}, "Amount"),
    ({"bill_type": "telecom"}, "Bill type"),
    ({"issuer": "x" * 101}, "Issuer"),
])
def test_validate_bill_problems(overrides, fragment):
    problems = bills.validate_bill(make_bill(**overrides))
    assert len(problems) == 1 and fragment in problems[0]


def test_validate_bill_reports_every_problem():
    assert len(bills.validate_bill(make_bill(issue_date="x", amount="y", bill_type="z"))) == 3

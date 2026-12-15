from datetime import date, timedelta
import csv

import pytest

from buildadmin import config, bills, storage
from helpers import make_bill, recent


def test_save_to_csv_writes_once(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "EXPENSES_DIR", tmp_path)
    d = recent()
    bill = {"bill_type": "water", "issuer": "EYDAP", "issue_date": d.isoformat(), "amount": "10,50"}
    path, written = storage.save_to_csv(bill, "f.pdf")
    assert written and path.name == f"{d:%m}_{d:%Y}_building_expenses.csv"
    _, written_again = storage.save_to_csv(bill, "f.pdf")
    assert not written_again
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    assert len(rows) == 1 and rows[0]["amount"] == "10.50"


@pytest.mark.parametrize("raw, expected", [
    ("bill-10.pdf", "bill-10.pdf"),
    ("../../etc/passwd", "passwd.pdf"),
    ("..\\..\\evil.exe", "evil.pdf"),
    ("my bill (1).pdf", "my_bill_1.pdf"),
    ("λογαριασμός.pdf", "λογαριασμός.pdf"),
    ("", "document.pdf"),
    (None, "document.pdf"),
    ("...", "document.pdf"),
    ("a/b/", "document.pdf"),
])
def test_safe_upload_name(raw, expected):
    assert storage.safe_upload_name(raw, ".pdf") == expected


def test_safe_upload_name_limits_length():
    assert len(storage.safe_upload_name("x" * 500 + ".pdf", ".pdf")) <= 84


@pytest.mark.parametrize("value, expected", [
    ("=HYPERLINK(\"x\")", "'=HYPERLINK(\"x\")"),
    ("+cmd", "'+cmd"),
    ("-cmd", "'-cmd"),
    ("@sum", "'@sum"),
    ("normal", "normal"),
    ("-12.30", "-12.30"),
    ("63.00", "63.00"),
    ("", ""),
])
def test_sanitize_csv_cell(value, expected):
    assert storage.sanitize_csv_cell(value) == expected


def test_duplicate_detected_across_formats(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "EXPENSES_DIR", tmp_path)
    d = recent()
    bill = {"bill_type": "water", "issuer": "EYDAP", "issue_date": d.isoformat(), "amount": "10,50"}
    first, written = storage.save_to_csv(bill, "a.pdf")
    assert written
    same = {**bill, "issue_date": d.strftime("%d/%m/%Y"), "amount": "10.50", "issuer": "eydap"}
    path, written = storage.save_to_csv(same, "b.pdf")
    assert not written and path == first


def test_duplicate_found_in_other_month_file(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "EXPENSES_DIR", tmp_path)
    bill = {"bill_type": "water", "issuer": "EYDAP", "issue_date": recent().isoformat(), "amount": "1"}
    bill_id = bills.generate_bill_id(bill["issuer"], bill["issue_date"], bill["amount"])
    other = tmp_path / "01_2020_building_expenses.csv"
    other.write_text("id,bill_type,issuer,issue_date,amount,source_file,recorded_at\n"
                     f"{bill_id},water,EYDAP,x,1.00,f,t\n", encoding="utf-8")
    path, written = storage.save_to_csv(bill, "f.pdf")
    assert not written and path == other


def test_csv_injection_is_neutralised(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "EXPENSES_DIR", tmp_path)
    bill = {"bill_type": "other", "issuer": "=1+1", "issue_date": recent().isoformat(), "amount": "-5,00"}
    path, _ = storage.save_to_csv(bill, "@f.pdf")
    row = next(csv.DictReader(path.open(encoding="utf-8")))
    assert row["issuer"] == "'=1+1" and row["source_file"] == "'@f.pdf" and row["amount"] == "-5.00"


def test_save_to_csv_rejects_invalid_bill(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "EXPENSES_DIR", tmp_path)
    old = (date.today() - timedelta(days=400)).isoformat()
    with pytest.raises(bills.InvalidBillError) as exc:
        storage.save_to_csv(make_bill(issue_date=old), "f.pdf")
    assert "outside the accepted period" in exc.value.problems[0]
    assert list(tmp_path.iterdir()) == []

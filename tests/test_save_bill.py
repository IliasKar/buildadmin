"""storage.save_bill: the database first, the CSV file as a backup copy."""
import csv
import logging

import pytest

from buildadmin import bills, config, db, storage
from helpers import make_bill, recent


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "EXPENSES_DIR", tmp_path)
    return tmp_path


def csv_rows(folder):
    rows = []
    for path in sorted(folder.glob("*_building_expenses.csv")):
        with open(path, newline="", encoding="utf-8") as f:
            rows += list(csv.DictReader(f))
    return rows


def test_a_new_bill_goes_to_the_database_and_to_the_csv_copy(folder, fake_db):
    result = storage.save_bill(make_bill(), "f.pdf", 42)
    assert result == storage.SaveResult(month=recent().strftime("%Y-%m"), written=True)
    assert fake_db.calls == [("save", "EYDAP", "f.pdf", 42)]
    assert len(fake_db.costs) == 1
    (row,) = csv_rows(folder)
    assert (row["issuer"], row["source_file"]) == ("EYDAP", "f.pdf")


def test_the_database_row_and_the_csv_row_share_the_same_id(folder, fake_db):
    storage.save_bill(make_bill(), "f.pdf")
    (key,) = fake_db.costs
    assert csv_rows(folder)[0]["id"] == key


def test_the_same_bill_twice_is_a_duplicate_in_both_places(folder, fake_db):
    assert storage.save_bill(make_bill(), "a.pdf").written is True
    assert storage.save_bill(make_bill(), "b.pdf").written is False
    assert len(fake_db.costs) == 1 and len(csv_rows(folder)) == 1


def test_an_outage_saves_nothing_anywhere(folder, fake_db):
    fake_db.down = True
    with pytest.raises(db.DatabaseUnavailable):
        storage.save_bill(make_bill(), "f.pdf")
    assert fake_db.costs == {} and csv_rows(folder) == []


def test_after_the_outage_the_same_bill_can_be_saved(folder, fake_db):
    fake_db.down = True
    with pytest.raises(db.DatabaseUnavailable):
        storage.save_bill(make_bill(), "f.pdf")
    fake_db.down = False
    assert storage.save_bill(make_bill(), "f.pdf").written is True
    assert len(csv_rows(folder)) == 1


def test_a_failing_csv_copy_does_not_undo_the_database_save(folder, fake_db, monkeypatch, caplog):
    def broken(bill, source_file):
        raise OSError("disk full")

    monkeypatch.setattr(storage, "save_to_csv", broken)
    with caplog.at_level(logging.ERROR):
        result = storage.save_bill(make_bill(), "f.pdf")
    assert result.written is True and len(fake_db.costs) == 1
    assert "CSV copy" in caplog.text


def test_an_invalid_bill_is_saved_nowhere(folder, fake_db):
    with pytest.raises(bills.InvalidBillError):
        storage.save_bill(make_bill(issue_date="2020-01-01"), "f.pdf")
    assert fake_db.calls == [] and fake_db.costs == {} and csv_rows(folder) == []


def test_a_bill_missing_from_the_csv_is_added_even_if_the_database_already_has_it(folder, fake_db):
    fake_db.add(recent().isoformat(), "EYDAP", "10.00", "water")
    result = storage.save_bill(make_bill(), "f.pdf")
    assert result.written is False  # the database already had it
    assert len(csv_rows(folder)) == 1  # the backup copy is completed

import csv
import json
import re
from decimal import Decimal
from pathlib import Path

import pytest

from buildadmin import bills, seed

# Fictional building: 4 apartments. Codes are typed with Latin A, B and E on purpose, as in real lists.
APARTMENTS_TSV = (
    "apartment_code\towner\ttenant_surname\tthousandths\n"
    "A1\tALPHA ANNA\tTENANTOS\t250\n"
    "B2\tBETA BORIS 50%\tLODGERIDIS\t300\n"
    "B2\tGAMMA GINA 50%\tLODGERIDIS\t300\n"
    "E1\tDELTA DAN\t\t200\n"
    "E2\tALPHA ANNA\t\t250\n"
)
MAINTENANCE_TSV = (
    "maintenance_type\tname\tphone_1\tphone_2\n"
    "LIFT\tLIFTCO\t2100000001\t\n"
    "BOILER\tHEATCO\t6900000001\t6900000002\n"
)
ADMIN = {"name": "ADMINOS", "surname": "BOSS", "telegram_username": "boss", "telegram_user_id": 42, "is_active": True}


@pytest.fixture
def source(tmp_path):
    src = tmp_path / "source"
    src.mkdir()
    (src / "apartments.tsv").write_text(APARTMENTS_TSV, encoding="utf-8")
    (src / "maintenance.tsv").write_text(MAINTENANCE_TSV, encoding="utf-8")
    (src / "admin.json").write_text(json.dumps(ADMIN), encoding="utf-8")
    return src


@pytest.fixture
def expenses(tmp_path):
    folder = tmp_path / "expenses"
    folder.mkdir()
    return folder


def write_bill(folder, issuer, issued, amount, bill_type="electricity", name="11_2026_building_expenses.csv"):
    path = folder / name
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        if new:
            writer.writerow(["id", "bill_type", "issuer", "issue_date", "amount", "source_file", "recorded_at"])
        writer.writerow(["x", bill_type, issuer, issued, amount, "f.pdf", "t"])


def by(rows, column, value):
    return [row for row in rows if row[column] == value]


# ---------------------------------------------------------------------------
# Small rules
# ---------------------------------------------------------------------------

def test_surrogate_key_is_12_hex_and_ignores_case_and_spacing():
    key = seed.surrogate_key("Ilias", " Karalis ", "x")
    assert re.fullmatch(r"[0-9a-f]{12}", key)
    assert key == seed.surrogate_key("ILIAS", "karalis", "X")
    assert key != seed.surrogate_key("Ilias", "Karalis", "y")
    assert seed.surrogate_key("ab", "c") != seed.surrogate_key("a", "bc")


@pytest.mark.parametrize("raw, expected", [("A1", "Α1"), ("B2", "Β2"), ("E1", "Ε1"), ("Γ3", "Γ3"), (" ΣΤ1 ", "ΣΤ1"), ("a4", "Α4")])
def test_apartment_codes_use_greek_letters(raw, expected):
    assert seed.canonical_apartment_code(raw) == expected


def test_latin_code_for_usernames():
    assert seed.latin_code("Γ4") == "g4" and seed.latin_code("ΣΤ1") == "st1" and seed.latin_code("Α2") == "a2"


@pytest.mark.parametrize("raw, expected", [
    ("ΑΛΦΑΣ ΑΝΝΑ", ("ΑΛΦΑΣ", "ΑΝΝΑ", Decimal(100))),
    ("ΒΗΤΑΣ ΒΟΡΙΣ 50%", ("ΒΗΤΑΣ", "ΒΟΡΙΣ", Decimal(50))),
    ("  SMITH   JOHN  ", ("SMITH", "JOHN", Decimal(100))),
    ("MONONAME", ("MONONAME", "", Decimal(100))),
])
def test_parse_owner_surname_first_with_optional_share(raw, expected):
    assert seed.parse_owner(raw) == expected


def test_cost_contribution_is_the_thousandths_as_a_whole_number():
    assert seed.cost_contribution("24") == 24 and seed.cost_contribution("97") == 97
    assert seed.cost_contribution("41") == 41


def test_mock_first_name_is_stable_and_gendered():
    assert seed.mock_first_name("ΔΕΛΤΑΣ") == seed.mock_first_name("ΔΕΛΤΑΣ")
    assert seed.mock_first_name("ΕΨΙΛΟΝΟΥ") in seed.MOCK_FIRST_NAMES_F
    assert seed.mock_first_name("ΔΕΛΤΑΣ") in seed.MOCK_FIRST_NAMES_M


# ---------------------------------------------------------------------------
# The tables
# ---------------------------------------------------------------------------

EMPTY_TABLES = {"apartment_costs", "apartment_total_costs"}  # no data yet


def test_tables_have_the_declared_columns(source, expenses):
    tables = seed.build_tables(source, expenses)
    assert set(tables) == set(seed.TABLE_COLUMNS)
    for name, rows in tables.items():
        assert (rows or name in EMPTY_TABLES) and all(set(row) == set(seed.TABLE_COLUMNS[name]) for row in rows)


def test_apartments_one_row_per_apartment_with_cost_contributions(source, expenses):
    apartments = seed.build_tables(source, expenses)["apartments"]
    assert [a["apartment_code"] for a in apartments] == ["Α1", "Β2", "Ε1", "Ε2"]
    assert [a["cost_contribution"] for a in apartments] == [250, 300, 200, 250]
    assert sum(a["cost_contribution"] for a in apartments) == 1000


def test_co_owned_apartment_has_both_owners_with_shares(source, expenses):
    tables = seed.build_tables(source, expenses)
    (apartment,) = by(tables["apartments"], "apartment_code", "Β2")
    assert (apartment["owner_surname"], apartment["owner_name"]) == ("BETA", "BORIS")
    owners = by(tables["owners"], "related_apartment", "Β2")
    assert sorted((o["surname"], str(o["ownership_share"])) for o in owners) == [("BETA", "50"), ("GAMMA", "50")]
    assert len(by(tables["tenants"], "related_apartment", "Β2")) == 1


def test_person_owning_two_apartments_gets_two_ownership_records(source, expenses):
    owners = by(seed.build_tables(source, expenses)["owners"], "surname", "ALPHA")
    assert sorted(o["related_apartment"] for o in owners) == ["Α1", "Ε2"]
    assert len({o["owner_key"] for o in owners}) == 2


def test_status_rules(source, expenses):
    tables = seed.build_tables(source, expenses)
    status = {a["apartment_code"]: a["apartment_status"] for a in tables["apartments"]}
    owners = {o["related_apartment"]: o for o in tables["owners"]}
    assert status["Α1"] == "rented" and owners["Α1"]["is_occupant"] is False
    assert status["Ε1"] == "resident" and owners["Ε1"]["is_occupant"] is True
    # E2 is one of the two invented statuses
    assert status["Ε2"] == "closed" and owners["Ε2"]["is_mock"] is True and owners["Ε2"]["is_occupant"] is False
    assert owners["Ε1"]["is_mock"] is False
    assert "apartment_status" not in owners["Ε1"] and "apartment_status" not in tables["tenants"][0]
def test_the_status_can_be_set_in_the_source_file_including_not_contributing(source, expenses):
    text = APARTMENTS_TSV.replace("thousandths\n", "thousandths\tapartment_status\n").replace("\t200\n", "\t200\tnot_contributing\n")
    text = "\n".join(line if i == 0 or line.endswith("not_contributing") else line + "\t" for i, line in enumerate(text.splitlines())) + "\n"
    (source / "apartments.tsv").write_text(text, encoding="utf-8")
    status = {a["apartment_code"]: a["apartment_status"] for a in seed.build_tables(source, expenses)["apartments"]}
    assert status["Ε1"] == "not_contributing" and status["Α1"] == "rented" and status["Ε2"] == "closed"
def test_an_unknown_status_or_rented_without_a_tenant_is_refused(source, expenses):
    for bad in ("sleeping", "rented"):
        text = APARTMENTS_TSV.replace("thousandths\n", "thousandths\tapartment_status\n")
        text = "\n".join(line + ("\t" + bad if line.startswith("E1") else "\t") if i else line for i, line in enumerate(text.splitlines())) + "\n"
        (source / "apartments.tsv").write_text(text, encoding="utf-8")
        with pytest.raises(ValueError, match="Unknown apartment status" if bad == "sleeping" else "must go together"):
            seed.build_tables(source, expenses)
def test_a_former_owner_is_an_occupant_only_when_the_history_file_says_so(source, expenses):
    add_history(source, owners="A1\tOLD OWNER\t2020-01-01\t2022-01-01\ttrue\tfalse\nA1\tOLDER OWNER\t2018-01-01\t2019-01-01\t\tfalse\n")
    former = {o["surname"]: o for o in seed.build_tables(source, expenses)["owners"] if not o["is_current_owner"]}
    assert former["OLD"]["is_occupant"] is True and former["OLDER"]["is_occupant"] is False


def test_tenants_only_where_the_source_names_one_and_first_names_are_invented(source, expenses):
    tables = seed.build_tables(source, expenses)
    assert sorted(t["related_apartment"] for t in tables["tenants"]) == ["Α1", "Β2"]
    assert all(t["is_mock"] and t["name"] for t in tables["tenants"])
    (a1,) = by(tables["apartments"], "apartment_code", "Α1")
    assert (a1["tenant_surname"], a1["tenant_name"] != "") == ("TENANTOS", True)
    (e1,) = by(tables["apartments"], "apartment_code", "Ε1")
    assert (e1["tenant_name"], e1["tenant_surname"], e1["tenant_telegram_username"]) == ("", "", "")


def test_admin_row_and_key(source, expenses):
    (admin,) = seed.build_tables(source, expenses)["admins"]
    assert admin["admin_key"] == seed.surrogate_key("ADMINOS", "BOSS", "boss")
    assert (admin["telegram_username"], admin["telegram_user_id"], admin["is_active"], admin["is_mock"]) == ("boss", 42, True, False)


def test_owner_who_is_the_admin_gets_the_real_username_and_id(tmp_path, expenses):
    src = tmp_path / "s"
    src.mkdir()
    (src / "apartments.tsv").write_text("apartment_code\towner\ttenant_surname\tthousandths\nA1\tBOSS ADMINOS\t\t1000\n", encoding="utf-8")
    (src / "maintenance.tsv").write_text(MAINTENANCE_TSV, encoding="utf-8")
    (src / "admin.json").write_text(json.dumps(ADMIN), encoding="utf-8")
    tables = seed.build_tables(src, expenses)
    (apartment,) = tables["apartments"]
    (owner,) = tables["owners"]
    assert apartment["owner_telegram_username"] == "boss" and apartment["is_mock"] is False
    assert owner["telegram_user_id"] == 42


def test_other_owners_get_invented_usernames_and_no_telegram_id(source, expenses):
    tables = seed.build_tables(source, expenses)
    assert by(tables["apartments"], "apartment_code", "Α1")[0]["owner_telegram_username"] == "mock_owner_a1"
    assert by(tables["apartments"], "apartment_code", "Α1")[0]["tenant_telegram_username"] == "mock_tenant_a1"
    assert all(o["telegram_user_id"] == "" for o in tables["owners"])


def test_invoice_types(source, expenses):
    types = {t["invoice_type"]: t for t in seed.build_tables(source, expenses)["invoice_types"]}
    assert set(types) == {"cleaning costs", "electric power", "gas", "maintenance costs", "water", "Others"}
    assert (types["electric power"]["issuer"], types["electric power"]["bill_type"]) == ("ΔΕΗ", "electricity")
    assert types["cleaning costs"]["issuer"] == types["maintenance costs"]["issuer"] == "Example Cleaning Co"
    assert types["Others"]["issuer"] == "" and types["Others"]["bill_type"] == "other"
    assert types["water"]["is_mock"] is True and types["gas"]["is_mock"] is False


def test_maintenance_companies_keep_both_phone_numbers(source, expenses):
    companies = {c["name"]: c for c in seed.build_tables(source, expenses)["maintenance_companies"]}
    assert (companies["HEATCO"]["phone_1"], companies["HEATCO"]["phone_2"]) == ("6900000001", "6900000002")
    assert companies["LIFTCO"]["phone_2"] == "" and companies["LIFTCO"]["is_mock"] is False


# ---------------------------------------------------------------------------
# Costs
# ---------------------------------------------------------------------------

def test_real_saved_bill_is_a_cost_with_the_bots_own_id(source, expenses):
    write_bill(expenses, "ΔΕΗ ΑΕ", "2026-11-23", "63.00")
    real = by(seed.build_tables(source, expenses)["costs"], "is_mock", False)
    (cost,) = real
    assert cost["cost_key"] == bills.generate_bill_id("ΔΕΗ ΑΕ", "2026-11-23", "63.00")
    assert (cost["month"], cost["total_amount"], cost["invoice_type"]) == ("2026-11", "63.00", "electric power")


def test_mock_cost_is_skipped_when_a_real_one_exists_for_that_month_and_type(source, expenses):
    write_bill(expenses, "ΔΕΗ ΑΕ", "2026-11-23", "63.00")
    costs = seed.build_tables(source, expenses)["costs"]
    november_power = [c for c in costs if c["month"] == "2026-11" and c["invoice_type"] == "electric power"]
    assert len(november_power) == 1 and november_power[0]["is_mock"] is False


def test_mock_costs_cover_june_to_november_and_all_types(source, expenses):
    costs = seed.build_tables(source, expenses)["costs"]
    assert {c["month"] for c in costs} == {f"2026-{m:02d}" for m in range(6, 12)}
    assert {c["invoice_type"] for c in costs} == {"cleaning costs", "electric power", "gas", "maintenance costs", "water", "Others"}
    assert all(c["is_mock"] for c in costs)
    assert [c["month"] for c in costs] == sorted(c["month"] for c in costs)


def test_old_format_bills_are_read_and_duplicates_ignored(source, expenses):
    write_bill(expenses, "ΔΕΗ ΑΕ", "23/11/2026", "63,00", bill_type="Electricity")
    write_bill(expenses, "ΔΕΗ ΑΕ", "2026-11-23", "63.00", name="12_2026_building_expenses.csv")
    assert len(by(seed.build_tables(source, expenses)["costs"], "is_mock", False)) == 1


def test_bill_types_without_an_invoice_type_become_others(source, expenses):
    write_bill(expenses, "ΑΣΦΑΛΙΣΤΙΚΗ", "2026-09-02", "-30.50", bill_type="insurance")
    (cost,) = by(seed.build_tables(source, expenses)["costs"], "is_mock", False)
    assert cost["invoice_type"] == "Others" and cost["total_amount"] == "-30.50"


def test_unreadable_saved_bills_are_skipped(source, expenses):
    write_bill(expenses, "", "2026-11-23", "63.00")
    write_bill(expenses, "ΔΕΗ", "not a date", "63.00")
    write_bill(expenses, "ΔΕΗ", "2026-11-23", "n/a")
    assert by(seed.build_tables(source, expenses)["costs"], "is_mock", False) == []


# ---------------------------------------------------------------------------
# Validation and writing
# ---------------------------------------------------------------------------

def test_cost_contributions_must_add_up_to_1000(source, expenses):
    (source / "apartments.tsv").write_text(APARTMENTS_TSV.replace("\t200\n", "\t190\n"), encoding="utf-8")
    with pytest.raises(ValueError, match="not 1000"):
        seed.build_tables(source, expenses)


def test_owner_shares_of_an_apartment_must_add_up_to_100(source, expenses):
    (source / "apartments.tsv").write_text(APARTMENTS_TSV.replace("GAMMA GINA 50%", "GAMMA GINA 40%"), encoding="utf-8")
    with pytest.raises(ValueError, match="hold 90"):
        seed.build_tables(source, expenses)


def test_keys_are_unique_in_every_table(source, expenses):
    for name, rows in seed.build_tables(source, expenses).items():
        keys = [row[seed.TABLE_COLUMNS[name][0]] for row in rows]
        assert len(keys) == len(set(keys)), name


def test_csv_files_have_headers_empty_nulls_and_lowercase_booleans(source, expenses, tmp_path):
    tables = seed.build_tables(source, expenses)
    out = tmp_path / "out"
    paths = seed.write_tables(tables, out)
    assert set(paths) == set(seed.TABLE_COLUMNS)
    for name, path in paths.items():
        assert (path.stat().st_mode & 0o777) == 0o600
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))
        assert rows[0] == seed.TABLE_COLUMNS[name] and len(rows) == len(tables[name]) + 1
    with open(paths["apartments"], newline="", encoding="utf-8") as f:
        e1 = next(r for r in csv.DictReader(f) if r["apartment_code"] == "Ε1")
    assert e1["tenant_name"] == "" and e1["cost_contribution"] == "200" and e1["is_mock"] in ("true", "false")


def test_main_stops_without_source_files(monkeypatch, tmp_path):
    monkeypatch.setattr(seed.config, "DATA_DIR", tmp_path)
    with pytest.raises(SystemExit, match="Source files not found"):
        seed.main()


# ---------------------------------------------------------------------------
# The SQL schema stays in step with the CSV columns
# ---------------------------------------------------------------------------

SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"


def schema_columns():
    text = SCHEMA.read_text(encoding="utf-8")
    tables = {}
    for name, body in re.findall(r"CREATE TABLE (\w+) \((.*?)\n\);", text, re.S):
        columns = []
        for line in body.splitlines():
            line = line.strip()
            match = re.match(r"([a-z_0-9]+)\s+(char|text|boolean|bigint|smallint|integer|numeric|date|timestamptz)", line)
            if match:
                columns.append(match.group(1))
        tables[name] = columns
    return tables


def test_schema_columns_match_the_csv_columns_in_order():
    assert schema_columns() == seed.TABLE_COLUMNS


def test_schema_tables_are_declared_after_the_tables_they_reference():
    text = SCHEMA.read_text(encoding="utf-8")
    order = re.findall(r"CREATE TABLE (\w+)", text)
    references = 0
    for table, body in re.findall(r"CREATE TABLE (\w+) \((.*?)\n\);", text, re.S):
        for referenced in re.findall(r"REFERENCES (\w+)", body):
            references += 1
            assert order.index(referenced) < order.index(table), (table, referenced)
    assert references == 6  # owners, tenants, apartment_costs, apartment_total_costs to apartments; costs, apartment_costs to invoice_types


# ---------------------------------------------------------------------------
# Ownership and tenancy history, the current flags and the keys
# ---------------------------------------------------------------------------

def add_history(source, owners=None, tenants=None):
    if owners:
        header = "apartment_code\towner\towned_from\towned_until\tis_occupant\tis_mock\n"
        (source / "ownership_history.tsv").write_text(header + owners, encoding="utf-8")
    if tenants:
        header = "apartment_code\ttenant_surname\ttenant_name\trented_from\trented_until\tis_mock\n"
        (source / "tenancy_history.tsv").write_text(header + tenants, encoding="utf-8")


def test_current_owners_are_flagged_current_without_end_date(source, expenses):
    owners = seed.build_tables(source, expenses)["owners"]
    assert all(o["is_current_owner"] is True and o["owned_until"] == "" for o in owners)


def test_former_owner_keeps_a_row_with_flag_false_and_dates(source, expenses):
    add_history(source, owners="E1\tOLD OWNER\t2018-05-01\t2024-12-31\tresident\ttrue\n")
    owners = seed.build_tables(source, expenses)["owners"]
    former, current = by(owners, "related_apartment", "Ε1")
    assert former["is_current_owner"] is False
    assert (former["surname"], former["owned_from"], former["owned_until"], former["is_mock"]) == ("OLD", "2018-05-01", "2024-12-31", True)
    assert current["is_current_owner"] is True and current["surname"] == "DELTA"
    assert former["owner_key"] != current["owner_key"]


def test_apartment_shows_the_current_owner_not_the_former_one(source, expenses):
    add_history(source, owners="E1\tOLD OWNER\t2018-05-01\t2024-12-31\tresident\tfalse\n")
    (apartment,) = by(seed.build_tables(source, expenses)["apartments"], "apartment_code", "Ε1")
    assert (apartment["owner_surname"], apartment["owner_name"]) == ("DELTA", "DAN")


def test_former_owners_do_not_count_toward_the_100_percent(source, expenses):
    add_history(source, owners="E1\tOLD OWNER 50%\t2018-05-01\t2024-12-31\tresident\tfalse\n")
    seed.build_tables(source, expenses)  # the current owner still holds 100% and the history is ignored


def test_same_person_owning_the_same_apartment_twice_gets_two_keys(source, expenses):
    add_history(source, owners="E1\tDELTA DAN\t2010-01-01\t2015-12-31\tresident\tfalse\n")
    owners = by(seed.build_tables(source, expenses)["owners"], "related_apartment", "Ε1")
    assert [o["is_current_owner"] for o in owners] == [False, True]
    assert owners[0]["owner_key"] == seed.surrogate_key("DELTA", "DAN", "Ε1", 1)
    assert owners[1]["owner_key"] == seed.surrogate_key("DELTA", "DAN", "Ε1", 2)


def test_key_does_not_depend_on_dates_or_the_flag(source, expenses):
    before = {o["related_apartment"] + o["surname"]: o["owner_key"] for o in seed.build_tables(source, expenses)["owners"]}
    text = APARTMENTS_TSV.replace("apartment_code\towner\ttenant_surname\tthousandths",
                                  "apartment_code\towner\ttenant_surname\tthousandths\towned_from")
    text = "\n".join(line + ("\t2020-01-01" if i else "") for i, line in enumerate(text.splitlines())) + "\n"
    (source / "apartments.tsv").write_text(text, encoding="utf-8")
    after_tables = seed.build_tables(source, expenses)
    after = {o["related_apartment"] + o["surname"]: o["owner_key"] for o in after_tables["owners"]}
    assert after == before  # filling in a date later does not change any key
    assert all(o["owned_from"] == "2020-01-01" for o in after_tables["owners"])


def test_keys_follow_the_documented_formula(source, expenses):
    (owner,) = by(seed.build_tables(source, expenses)["owners"], "related_apartment", "Ε1")
    assert owner["owner_key"] == seed.surrogate_key("DELTA", "DAN", "Ε1", 1)
    (tenant,) = by(seed.build_tables(source, expenses)["tenants"], "related_apartment", "Α1")
    assert tenant["tenant_key"] == seed.surrogate_key("TENANTOS", tenant["name"], "Α1", 1)


def test_former_owner_needs_an_end_date(source, expenses):
    add_history(source, owners="E1\tOLD OWNER\t2018-05-01\t\tresident\tfalse\n")
    with pytest.raises(ValueError, match="needs an owned_until date"):
        seed.build_tables(source, expenses)


def test_dates_must_be_valid_and_in_order(source, expenses):
    add_history(source, owners="E1\tOLD OWNER\t01/05/2018\t2024-12-31\tresident\tfalse\n")
    with pytest.raises(ValueError, match="is not a date"):
        seed.build_tables(source, expenses)
    add_history(source, owners="E1\tOLD OWNER\t2025-01-01\t2024-12-31\tresident\tfalse\n")
    with pytest.raises(ValueError, match="owned_from is after owned_until"):
        seed.build_tables(source, expenses)




def test_former_tenant_keeps_a_row_and_the_current_tenant_is_flagged(source, expenses):
    add_history(source, tenants="A1\tOLDTENANT\tPETROS\t2020-01-01\t2024-08-31\tfalse\n")
    tables = seed.build_tables(source, expenses)
    former, current = by(tables["tenants"], "related_apartment", "Α1")
    assert (former["surname"], former["name"], former["is_current_tenant"], former["rented_until"], former["is_mock"]) == (
        "OLDTENANT", "PETROS", False, "2024-08-31", False)
    assert current["is_current_tenant"] is True and current["surname"] == "TENANTOS"
    (apartment,) = by(tables["apartments"], "apartment_code", "Α1")
    assert apartment["tenant_surname"] == "TENANTOS"


def test_former_tenant_without_a_first_name_gets_an_invented_one(source, expenses):
    add_history(source, tenants="A1\tOLDTENANT\t\t2020-01-01\t2024-08-31\tfalse\n")
    former = by(by(seed.build_tables(source, expenses)["tenants"], "related_apartment", "Α1"), "is_current_tenant", False)[0]
    assert former["name"] and former["is_mock"] is True


def test_former_tenant_in_an_apartment_without_a_current_tenant(source, expenses):
    add_history(source, tenants="E1\tOLDTENANT\tPETROS\t2020-01-01\t2024-08-31\tfalse\n")
    tables = seed.build_tables(source, expenses)
    (former,) = by(tables["tenants"], "related_apartment", "Ε1")
    assert former["is_current_tenant"] is False
    (apartment,) = by(tables["apartments"], "apartment_code", "Ε1")
    assert apartment["tenant_surname"] == ""


def test_validation_rejects_inconsistent_flags_and_two_current_rows(source, expenses):
    tables = seed.build_tables(source, expenses)
    owner = by(tables["owners"], "related_apartment", "Ε1")[0]
    owner["is_current_owner"] = False  # flag says former, but there is no end date
    with pytest.raises(ValueError, match="does not match owned_until"):
        seed.validate_tables(tables)
    owner["is_current_owner"] = True
    tenant = tables["tenants"][0]
    clone = dict(tenant, tenant_key="zzzzzzzzzzzz", surname="SECOND")
    tables["tenants"].append(clone)
    with pytest.raises(ValueError, match="2 current tenants"):
        seed.validate_tables(tables)


def test_history_files_are_optional(source, expenses):
    assert not (source / "ownership_history.tsv").exists() and not (source / "tenancy_history.tsv").exists()
    assert seed.build_tables(source, expenses)["owners"]


def test_csv_has_the_new_columns_with_dates_empty_when_unknown(source, expenses, tmp_path):
    add_history(source, owners="E1\tOLD OWNER\t2018-05-01\t2024-12-31\tresident\ttrue\n")
    paths = seed.write_tables(seed.build_tables(source, expenses), tmp_path / "out")
    with open(paths["owners"], newline="", encoding="utf-8") as f:
        rows = {(r["related_apartment"], r["surname"]): r for r in csv.DictReader(f)}
    assert rows[("Ε1", "OLD")]["is_current_owner"] == "false" and rows[("Ε1", "OLD")]["owned_until"] == "2024-12-31"
    assert rows[("Ε1", "DELTA")]["is_current_owner"] == "true" and rows[("Ε1", "DELTA")]["owned_from"] == ""


# ---------------------------------------------------------------------------
# The costs table now also holds who and when, and the bot's invoice-type mapping matches the seed
# ---------------------------------------------------------------------------

def test_real_costs_carry_the_source_file_and_time_from_the_csv_and_invented_ones_do_not(source, expenses):
    write_bill(expenses, "ΔΕΗ ΑΕ", "2026-11-23", "63.00")
    costs = seed.build_tables(source, expenses)["costs"]
    (real,) = by(costs, "is_mock", False)
    assert (real["source_file"], real["recorded_at"], real["recorded_by"]) == ("f.pdf", "t", "")
    invented = by(costs, "is_mock", True)
    assert invented and all((c["source_file"], c["recorded_at"], c["recorded_by"]) == ("", "", "") for c in invented)


def test_the_costs_csv_has_the_audit_columns_after_is_mock(source, expenses, tmp_path):
    assert seed.TABLE_COLUMNS["costs"][-4:] == ["is_mock", "source_file", "recorded_at", "recorded_by"]
    paths = seed.write_tables(seed.build_tables(source, expenses), tmp_path / "out")
    with open(paths["costs"], newline="", encoding="utf-8") as f:
        assert next(csv.reader(f)) == seed.TABLE_COLUMNS["costs"]


def test_the_invoice_types_the_bot_knows_are_the_ones_the_seed_creates():
    from buildadmin import config
    assert config.INVOICE_TYPE_BILL_TYPE == {name: bill_type for name, _, bill_type, _ in seed.INVOICE_TYPES}
    assert config.INVOICE_TYPE_NAMES == tuple(name for name, *_ in seed.INVOICE_TYPES)


def test_the_allocation_tables_are_written_as_header_only_files(source, expenses, tmp_path):
    paths = seed.write_tables(seed.build_tables(source, expenses), tmp_path / "out")
    for name in EMPTY_TABLES:
        assert paths[name].read_text(encoding="utf-8") == ",".join(seed.TABLE_COLUMNS[name]) + "\n"

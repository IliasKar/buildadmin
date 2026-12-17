"""Prototype seed data: builds the building's tables as CSV files for a later database import.

Run with `uv run python -m buildadmin.seed`. It reads, from the data directory,
  seed/source/apartments.tsv        apartment code, current owner(s), tenant surname, thousandths
                                    (optional columns: owned_from, rented_from, apartment_status)
  seed/source/ownership_history.tsv optional: former owners (apartment_code, owner, owned_from,
                                    owned_until, is_occupant, is_mock)
  seed/source/tenancy_history.tsv   optional: former tenants (apartment_code, tenant_surname,
                                    tenant_name, rented_from, rented_until, is_mock)
  seed/source/maintenance.tsv       maintenance type, name, phone numbers
  seed/source/admin.json            the administrator
  building_expenses/*.csv           the bills saved by the bot (real costs)
and writes one CSV per table to seed/. The source files and the output are private data in
the git-ignored data directory. This module only holds the rules and the invented (mock)
values. Rows that contain an invented value have is_mock = true. Delete this module and
the mock values when the database becomes the source of truth.
"""
import csv
import hashlib
import json
import os
import re
import sys
import unicodedata
from datetime import date
from decimal import Decimal
from pathlib import Path

from . import config
from .bills import generate_bill_id, parse_amount, parse_issue_date

TABLE_COLUMNS = {
    "admins": ["admin_key", "admin_name", "admin_surname", "is_active", "telegram_username",
               "telegram_user_id", "is_mock"],
    "apartments": ["apartment_key", "apartment_code", "owner_name", "owner_surname", "tenant_name",
                   "tenant_surname", "cost_contribution", "apartment_status", "owner_telegram_username",
                   "tenant_telegram_username", "is_mock"],
    "owners": ["owner_key", "name", "surname", "related_apartment", "is_occupant",
               "ownership_share", "is_current_owner", "owned_from", "owned_until", "telegram_user_id",
               "is_mock"],
    "tenants": ["tenant_key", "name", "surname", "related_apartment",
                "is_current_tenant", "rented_from", "rented_until", "telegram_user_id", "is_mock"],
    "invoice_types": ["invoice_key", "issuer", "invoice_type", "bill_type", "is_mock"],
    "costs": ["cost_key", "month", "issuer", "total_amount", "issued_date", "invoice_type", "is_mock",
              "source_file", "recorded_at", "recorded_by"],
    "apartment_costs": ["cost_key", "month", "year", "apartment_code", "occupant_name", "cost_name", "cost_amount",
                        "amount_tenant", "amount_owner", "is_mock"],
    "apartment_total_costs": ["total_key", "month", "year", "apartment_code", "occupant_name", "total_cost_amount",
                              "amount_tenant", "amount_owner", "is_mock"],
    "maintenance_companies": ["company_key", "maintenance_type", "name", "phone_1", "phone_2", "is_mock"],
}

# closed:   not rented and the owner asked to close the heating (gas); counts half of its cost contribution
# empty:    nobody lives there, neither the owner nor a tenant
# rented:   a tenant lives there
# resident: the owner lives there
# not_contributing: pays nothing; its costs are shared by the other apartments
STATUSES = ("closed", "empty", "not_contributing", "rented", "resident")

# Invoice types: (invoice type, issuer, bill type used by the bot, issuer is invented)
INVOICE_TYPES = [
    ("cleaning costs", "Example Cleaning Co", "cleaning", False),
    ("electric power", "ΔΕΗ", "electricity", False),
    ("gas", "ΦΥΣΙΚΟ ΑΕΡΙΟ", "gas", False),
    ("maintenance costs", "Example Cleaning Co", "maintenance", False),
    ("water", "ΕΥΔΑΠ", "water", True),
    ("Others", "", "other", False),
]
# The bot's bill types that have no invoice type of their own are "Others"
BILL_TYPE_TO_INVOICE_TYPE = {bill_type: invoice_type for invoice_type, _, bill_type, _ in INVOICE_TYPES}

# Invented costs (invoice type, month, issuer as billed, amount, day of month)
MOCK_COSTS = [
    ("electric power", "2026-06", "ΔΕΗ ΑΕ", "58.20", 12),
    ("electric power", "2026-07", "ΔΕΗ ΑΕ", "64.75", 14),
    ("electric power", "2026-08", "ΔΕΗ ΑΕ", "71.30", 11),
    ("electric power", "2026-09", "ΔΕΗ ΑΕ", "59.90", 13),
    ("electric power", "2026-10", "ΔΕΗ ΑΕ", "57.40", 15),
    ("electric power", "2026-11", "ΔΕΗ ΑΕ", "61.10", 12),
    ("water", "2026-06", "ΕΥΔΑΠ", "142.60", 9),
    ("water", "2026-08", "ΕΥΔΑΠ", "156.10", 10),
    ("water", "2026-10", "ΕΥΔΑΠ", "138.45", 9),
    ("cleaning costs", "2026-06", "Example Cleaning Co", "180.00", 5),
    ("cleaning costs", "2026-07", "Example Cleaning Co", "180.00", 5),
    ("cleaning costs", "2026-08", "Example Cleaning Co", "180.00", 5),
    ("cleaning costs", "2026-09", "Example Cleaning Co", "180.00", 5),
    ("cleaning costs", "2026-10", "Example Cleaning Co", "180.00", 5),
    ("cleaning costs", "2026-11", "Example Cleaning Co", "180.00", 5),
    ("maintenance costs", "2026-07", "Example Cleaning Co", "95.00", 20),
    ("maintenance costs", "2026-09", "Example Cleaning Co", "240.00", 18),
    ("maintenance costs", "2026-11", "Example Cleaning Co", "120.50", 8),
    ("gas", "2026-10", "ΦΥΣΙΚΟ ΑΕΡΙΟ", "415.30", 22),
    ("gas", "2026-11", "ΦΥΣΙΚΟ ΑΕΡΙΟ", "1032.80", 21),
    ("Others", "2026-08", "Various", "60.00", 25),
]

# Invented first names for the tenants, whose first names are not known
MOCK_FIRST_NAMES_M = ["ΑΛΕΞΑΝΔΡΟΣ", "ΝΙΚΟΛΑΟΣ", "ΠΑΝΑΓΙΩΤΗΣ", "ΣΤΑΥΡΟΣ", "ΔΗΜΗΤΡΗΣ", "ΒΑΣΙΛΗΣ", "ΧΡΗΣΤΟΣ", "ΙΩΑΝΝΗΣ"]
MOCK_FIRST_NAMES_F = ["ΜΑΡΙΑ", "ΕΛΕΝΗ", "ΑΝΝΑ", "ΣΟΦΙΑ"]

_LOOKALIKE_TO_GREEK = str.maketrans("ABEZHIKMNOPTYX", "ΑΒΕΖΗΙΚΜΝΟΡΤΥΧ")
_TRANSLITERATION = {"Α": "a", "Β": "b", "Γ": "g", "Δ": "d", "Ε": "e", "Ζ": "z", "Η": "h", "Ι": "i", "Κ": "k",
                    "Λ": "l", "Μ": "m", "Ν": "n", "Ξ": "x", "Ο": "o", "Π": "p", "Ρ": "r", "Σ": "s", "Τ": "t",
                    "Υ": "y", "Φ": "f", "Χ": "x", "Ψ": "ps", "Ω": "o"}
_SHARE = re.compile(r"\s+(\d{1,3})%$")


# ---------------------------------------------------------------------------
# Small rules
# ---------------------------------------------------------------------------

def surrogate_key(*parts) -> str:
    """12 hex characters of a SHA-256 over the parts, lowercased with spaces collapsed."""
    text = "|".join(" ".join(str(part).casefold().split()) for part in parts)
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def canonical_apartment_code(raw: str) -> str:
    """Upper case, with Latin look-alike letters turned into the Greek ones (A1 -> Α1, B2 -> Β2)."""
    return unicodedata.normalize("NFC", raw.strip().upper()).translate(_LOOKALIKE_TO_GREEK)


def latin_code(code: str) -> str:
    """Latin spelling of an apartment code, for invented Telegram user names (Γ4 -> g4)."""
    return "".join(_TRANSLITERATION.get(ch, ch.lower()) for ch in code)


def parse_owner(raw: str) -> tuple[str, str, Decimal]:
    """'SURNAME NAME [50%]' (Greek lists put the surname first) -> (surname, name, share in percent)."""
    text = " ".join(raw.split())
    share = Decimal(100)
    match = _SHARE.search(text)
    if match:
        share = Decimal(match.group(1))
        text = text[:match.start()]
    surname, _, name = text.partition(" ")
    return surname, name, share


def cost_contribution(thousandths: str) -> int:
    """The apartment's share of the common costs, in thousandths (whole numbers adding up to 1000)."""
    return int(thousandths)


def mock_first_name(surname: str) -> str:
    """Deterministic invented first name; feminine-looking surnames (ending in ΟΥ) get a female name."""
    pool = MOCK_FIRST_NAMES_F if surname.endswith("ΟΥ") else MOCK_FIRST_NAMES_M
    return pool[int(surrogate_key(surname), 16) % len(pool)]


def parse_date(value: str | None, what: str) -> str:
    """ISO date text, or '' when empty (unknown or still open). Raises ValueError for anything else."""
    value = (value or "").strip()
    if not value:
        return ""
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise ValueError(f"{what}: {value!r} is not a date (use YYYY-MM-DD)") from None


def parse_flag(value: str | None, default: bool) -> bool:
    value = (value or "").strip().lower()
    return default if not value else value in ("true", "1", "yes")


def assign_period(counters: dict, *natural_key) -> int:
    """1 the first time this person is recorded for this apartment, 2 the second time, and so on.
    It goes into the key, so the same person owning or renting the same apartment twice gets
    two different keys, and the key does not depend on any date or flag."""
    counters[natural_key] = counters.get(natural_key, 0) + 1
    return counters[natural_key]


# Two invented statuses so that the 'closed' and 'empty' cases can be tried. Owners of rows that
# use them are marked is_mock.
STATUS_OVERRIDES = {canonical_apartment_code(code): status
                    for code, status in {"Δ1": "empty", "E2": "closed"}.items()}


# ---------------------------------------------------------------------------
# Reading the source files
# ---------------------------------------------------------------------------

def read_tsv(path: Path, required: bool = True) -> list[dict]:
    path = Path(path)
    if not path.exists() and not required:
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return [row for row in csv.DictReader(f, delimiter="\t") if any((v or "").strip() for v in row.values())]


def read_saved_bills(expenses_dir: Path) -> list[dict]:
    """The bills saved by the bot, newest format or old, without duplicates."""
    bills, seen = [], set()
    for path in sorted(Path(expenses_dir).glob("*_building_expenses.csv")):
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                issued = parse_issue_date(row.get("issue_date") or "")
                amount = parse_amount(row.get("amount") or "")
                if not row.get("issuer") or issued is None or amount is None:
                    continue
                issued_iso = issued.strftime("%Y-%m-%d")
                amount_text = f"{amount:.2f}"
                key = generate_bill_id(row["issuer"], issued_iso, amount_text)
                if key not in seen:
                    seen.add(key)
                    bills.append({"key": key, "issuer": row["issuer"].strip(), "issued_date": issued_iso,
                                  "amount": amount_text, "bill_type": (row.get("bill_type") or "other").lower(),
                                  "source_file": (row.get("source_file") or "").strip(),
                                  "recorded_at": (row.get("recorded_at") or "").strip()})
    return bills


# ---------------------------------------------------------------------------
# Building the tables
# ---------------------------------------------------------------------------

def build_tables(source_dir: Path, expenses_dir: Path) -> dict[str, list[dict]]:
    source_dir = Path(source_dir)
    admin_source = json.loads((source_dir / "admin.json").read_text(encoding="utf-8"))
    admin_person = (admin_source["surname"].casefold(), admin_source["name"].casefold())
    admin_id = admin_source.get("telegram_user_id") or ""

    admins = [{
        "admin_key": surrogate_key(admin_source["name"], admin_source["surname"], admin_source["telegram_username"]),
        "admin_name": admin_source["name"], "admin_surname": admin_source["surname"],
        "is_active": bool(admin_source.get("is_active", True)),
        "telegram_username": admin_source["telegram_username"],
        "telegram_user_id": admin_id, "is_mock": False,
    }]

    # Current owners and tenants, grouped by apartment (an apartment can have several owners)
    apartments_source: dict[str, list[dict]] = {}
    for row in read_tsv(source_dir / "apartments.tsv"):
        apartments_source.setdefault(canonical_apartment_code(row["apartment_code"]), []).append(row)

    former_owners: dict[str, list[dict]] = {}
    for row in read_tsv(source_dir / "ownership_history.tsv", required=False):
        former_owners.setdefault(canonical_apartment_code(row["apartment_code"]), []).append(row)
    former_tenants: dict[str, list[dict]] = {}
    for row in read_tsv(source_dir / "tenancy_history.tsv", required=False):
        former_tenants.setdefault(canonical_apartment_code(row["apartment_code"]), []).append(row)

    apartments, owners, tenants = [], [], []
    owner_periods: dict = {}
    tenant_periods: dict = {}
    for code, rows in apartments_source.items():
        first = rows[0]
        tenant_surname = (first.get("tenant_surname") or "").strip()
        tenant_name = mock_first_name(tenant_surname) if tenant_surname else ""
        given_status = (first.get("apartment_status") or "").strip()
        status = given_status or ("rented" if tenant_surname else STATUS_OVERRIDES.get(code, "resident"))
        status_is_mock = code in STATUS_OVERRIDES and not given_status and not tenant_surname
        surname, name, _ = parse_owner(first["owner"])
        is_admin = (surname.casefold(), name.casefold()) == admin_person
        owner_username = admin_source["telegram_username"] if is_admin else f"mock_owner_{latin_code(code)}"
        tenant_username = f"mock_tenant_{latin_code(code)}" if tenant_surname else ""
        apartments.append({
            "apartment_key": surrogate_key(code), "apartment_code": code,
            "owner_name": name, "owner_surname": surname,
            "tenant_name": tenant_name, "tenant_surname": tenant_surname,
            "cost_contribution": cost_contribution(first["thousandths"]), "apartment_status": status,
            "owner_telegram_username": owner_username, "tenant_telegram_username": tenant_username,
            "is_mock": bool(tenant_surname) or not is_admin,
        })

        # Owners: former ones first (oldest first), the current ones last
        records = []
        for row in sorted(former_owners.get(code, []), key=lambda r: parse_date(r.get("owned_from"), "owned_from")):
            o_surname, o_name, share = parse_owner(row["owner"])
            until = parse_date(row.get("owned_until"), f"{code} owned_until")
            if not until:
                raise ValueError(f"Former owner {o_surname} of apartment {code} needs an owned_until date")
            records.append((o_surname, o_name, share, parse_date(row.get("owned_from"), f"{code} owned_from"), until,
                            parse_flag(row.get("is_occupant"), False), parse_flag(row.get("is_mock"), False)))
        for row in rows:
            o_surname, o_name, share = parse_owner(row["owner"])
            records.append((o_surname, o_name, share, parse_date(row.get("owned_from"), f"{code} owned_from"), "",
                            status == "resident", status_is_mock))
        for o_surname, o_name, share, since, until, o_occupant, o_mock in records:
            period = assign_period(owner_periods, o_surname.casefold(), o_name.casefold(), code)
            owners.append({
                "owner_key": surrogate_key(o_surname, o_name, code, period), "name": o_name, "surname": o_surname,
                "related_apartment": code, "is_occupant": o_occupant,
                "ownership_share": share, "is_current_owner": until == "", "owned_from": since, "owned_until": until,
                "telegram_user_id": admin_id if (o_surname.casefold(), o_name.casefold()) == admin_person else "",
                "is_mock": o_mock,
            })

        # Tenants: former ones first, the current one last
        t_records = []
        for row in sorted(former_tenants.get(code, []), key=lambda r: parse_date(r.get("rented_from"), "rented_from")):
            t_surname = row["tenant_surname"].strip()
            given = (row.get("tenant_name") or "").strip()
            until = parse_date(row.get("rented_until"), f"{code} rented_until")
            if not until:
                raise ValueError(f"Former tenant {t_surname} of apartment {code} needs a rented_until date")
            t_records.append((t_surname, given or mock_first_name(t_surname),
                              parse_date(row.get("rented_from"), f"{code} rented_from"), until,
                              parse_flag(row.get("is_mock"), False) or not given))
        if tenant_surname:
            t_records.append((tenant_surname, tenant_name, parse_date(first.get("rented_from"), f"{code} rented_from"),
                              "", True))
        for t_surname, t_name, since, until, t_mock in t_records:
            period = assign_period(tenant_periods, t_surname.casefold(), t_name.casefold(), code)
            tenants.append({
                "tenant_key": surrogate_key(t_surname, t_name, code, period), "name": t_name, "surname": t_surname,
                "related_apartment": code, "is_current_tenant": until == "",
                "rented_from": since, "rented_until": until, "telegram_user_id": "", "is_mock": t_mock,
            })

    invoice_types = [{
        "invoice_key": surrogate_key(issuer, invoice_type), "issuer": issuer, "invoice_type": invoice_type,
        "bill_type": bill_type, "is_mock": is_mock,
    } for invoice_type, issuer, bill_type, is_mock in INVOICE_TYPES]

    costs = []
    real = read_saved_bills(expenses_dir)
    covered = set()
    for bill in real:
        invoice_type = BILL_TYPE_TO_INVOICE_TYPE.get(bill["bill_type"], "Others")
        month = bill["issued_date"][:7]
        covered.add((month, invoice_type))
        costs.append({"cost_key": bill["key"], "month": month, "issuer": bill["issuer"],
                      "total_amount": bill["amount"], "issued_date": bill["issued_date"],
                      "invoice_type": invoice_type, "is_mock": False,
                      "source_file": bill["source_file"], "recorded_at": bill["recorded_at"], "recorded_by": ""})
    for invoice_type, month, issuer, amount, day in MOCK_COSTS:
        if (month, invoice_type) in covered:
            continue  # a real bill exists for this month and type
        issued = f"{month}-{day:02d}"
        costs.append({"cost_key": generate_bill_id(issuer, issued, amount), "month": month, "issuer": issuer,
                      "total_amount": amount, "issued_date": issued, "invoice_type": invoice_type,
                      "is_mock": True, "source_file": "", "recorded_at": "", "recorded_by": ""})
    costs.sort(key=lambda c: (c["month"], c["invoice_type"], c["issued_date"]))

    companies = []
    for row in read_tsv(source_dir / "maintenance.tsv"):
        companies.append({
            "company_key": surrogate_key(row["maintenance_type"], row["name"]),
            "maintenance_type": row["maintenance_type"].strip(), "name": row["name"].strip(),
            "phone_1": (row.get("phone_1") or "").strip(), "phone_2": (row.get("phone_2") or "").strip(),
            "is_mock": False,
        })

    tables = {"admins": admins, "apartments": apartments, "owners": owners, "tenants": tenants,
              "invoice_types": invoice_types, "costs": costs, "maintenance_companies": companies,
              "apartment_costs": [], "apartment_total_costs": []}  # no data yet
    validate_tables(tables)
    return tables


def validate_tables(tables: dict[str, list[dict]]) -> None:
    """Raise ValueError if the tables are inconsistent."""
    total = sum(a["cost_contribution"] for a in tables["apartments"])
    if total != 1000:
        raise ValueError(f"The apartments' cost contributions add up to {total}, not 1000")
    for name, rows in tables.items():
        key_column = TABLE_COLUMNS[name][0]
        keys = [row[key_column] for row in rows]
        if len(keys) != len(set(keys)):
            raise ValueError(f"Duplicate keys in {name}")
        for row in rows:
            missing = set(TABLE_COLUMNS[name]) - set(row)
            if missing:
                raise ValueError(f"{name} row without {sorted(missing)}")
    codes = {a["apartment_code"] for a in tables["apartments"]}
    for table in ("owners", "tenants"):
        unknown = {r["related_apartment"] for r in tables[table]} - codes
        if unknown:
            raise ValueError(f"{table} refer to unknown apartments {sorted(unknown)}")
    for apartment in tables["apartments"]:
        if apartment["apartment_status"] not in STATUSES:
            raise ValueError(f"Unknown apartment status {apartment['apartment_status']!r}")
        if (apartment["apartment_status"] == "rented") != bool(apartment["tenant_surname"]):
            raise ValueError(f"Apartment {apartment['apartment_code']}: the status 'rented' and a current tenant must go together")

    # Owners: only the current ones carry the 100 percent, and nobody is current twice
    for owner in tables["owners"]:
        if owner["is_current_owner"] != (owner["owned_until"] == ""):
            raise ValueError(f"Owner {owner['surname']}: is_current_owner does not match owned_until")
        if owner["owned_from"] and owner["owned_until"] and owner["owned_from"] > owner["owned_until"]:
            raise ValueError(f"Owner {owner['surname']} of {owner['related_apartment']}: owned_from is after owned_until")
    for code in codes:
        current = [o for o in tables["owners"] if o["related_apartment"] == code and o["is_current_owner"]]
        shares = sum(o["ownership_share"] for o in current)
        if shares != 100:
            raise ValueError(f"The current owners of apartment {code} hold {shares}%, not 100%")
        people = [(o["surname"].casefold(), o["name"].casefold()) for o in current]
        if len(people) != len(set(people)):
            raise ValueError(f"A person is a current owner of apartment {code} twice")

    # Tenants: at most one current tenant per apartment, and it is the one the apartment shows
    for tenant in tables["tenants"]:
        if tenant["is_current_tenant"] != (tenant["rented_until"] == ""):
            raise ValueError(f"Tenant {tenant['surname']}: is_current_tenant does not match rented_until")
        if tenant["rented_from"] and tenant["rented_until"] and tenant["rented_from"] > tenant["rented_until"]:
            raise ValueError(f"Tenant {tenant['surname']} of {tenant['related_apartment']}: rented_from is after rented_until")
    for apartment in tables["apartments"]:
        current = [t for t in tables["tenants"] if t["related_apartment"] == apartment["apartment_code"] and t["is_current_tenant"]]
        if len(current) > 1:
            raise ValueError(f"Apartment {apartment['apartment_code']} has {len(current)} current tenants")
        shown = apartment["tenant_surname"]
        if (current[0]["surname"] if current else "") != shown:
            raise ValueError(f"Apartment {apartment['apartment_code']} shows a different tenant than its current one")

    types = {t["invoice_type"] for t in tables["invoice_types"]}
    unknown_types = {c["invoice_type"] for c in tables["costs"]} - types
    if unknown_types:
        raise ValueError(f"costs refer to unknown invoice types {sorted(unknown_types)}")


# ---------------------------------------------------------------------------
# Writing
# ---------------------------------------------------------------------------

def _cell(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return "" if value is None else str(value)


def write_tables(tables: dict[str, list[dict]], out_dir: Path) -> dict[str, Path]:
    """One UTF-8 CSV per table with a header row. Empty cells are NULLs for a database import."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    paths = {}
    for name, rows in tables.items():
        path = out_dir / f"{name}.csv"
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(TABLE_COLUMNS[name])
            for row in rows:
                writer.writerow([_cell(row[column]) for column in TABLE_COLUMNS[name]])
        os.chmod(path, 0o600)
        paths[name] = path
    return paths


def main() -> None:
    seed_dir = config.DATA_DIR / "seed"
    source_dir = seed_dir / "source"
    if not (source_dir / "apartments.tsv").exists():
        raise SystemExit(f"Source files not found in {source_dir}")
    tables = build_tables(source_dir, config.EXPENSES_DIR)
    paths = write_tables(tables, seed_dir)
    for name, path in paths.items():
        mock = sum(1 for row in tables[name] if row["is_mock"])
        print(f"{path}: {len(tables[name])} rows ({mock} with invented values)")
    print("Cost contributions add up to 1000.")


if __name__ == "__main__":
    sys.exit(main())

"""Saving confirmed bills to the monthly CSV files and naming uploaded files."""

import csv
import logging
import re
from datetime import datetime
from pathlib import Path

from . import config
from .bills import InvalidBillError, clean_amount, generate_bill_id, parse_issue_date, validate_bill

logger = logging.getLogger(__name__)


_NUMBER_RE = re.compile(r"-?\d+(\.\d+)?")


def sanitize_csv_cell(value: str) -> str:
    """Prevent spreadsheet formula injection: prefix cells starting with = + - @ (or a
    control character) with an apostrophe. Plain numbers, including negatives, are kept."""
    value = str(value)
    if value and value[0] in "=+-@\t\r" and not _NUMBER_RE.fullmatch(value):
        return "'" + value
    return value


def find_existing_bill(bill_id: str) -> Path | None:
    """Return the CSV file containing this bill, searching all months, or None."""
    for csv_path in sorted(config.EXPENSES_DIR.glob("*_building_expenses.csv")):
        with open(csv_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("id") == bill_id:
                    return csv_path
                # Rows written before key normalisation have an older id formula
                legacy_match = generate_bill_id(
                    (row.get("issuer") or "").lstrip("'"),
                    (row.get("issue_date") or "").lstrip("'"),
                    row.get("amount") or "",
                ) == bill_id
                if legacy_match:
                    return csv_path
    return None


def save_to_csv(bill: dict, source_file: str) -> tuple[Path, bool]:
    """Append the bill record to the correct monthly CSV file, creating it if needed.
    Returns (csv_path, was_written). was_written is False if the same bill already
    exists in any monthly file; csv_path is then the file that holds it.
    Raises InvalidBillError if the bill fails validation."""
    problems = validate_bill(bill)
    if problems:
        raise InvalidBillError(problems)
    bill_id = generate_bill_id(bill["issuer"], bill["issue_date"], bill["amount"])
    existing = find_existing_bill(bill_id)
    if existing:
        logger.warning("Duplicate bill id %s in %s - skipping write", bill_id, existing)
        return existing, False

    dt = parse_issue_date(bill["issue_date"])  # valid: checked above
    csv_path = config.EXPENSES_DIR / f"{dt.strftime('%m')}_{dt.strftime('%Y')}_building_expenses.csv"
    file_exists = csv_path.exists()

    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=config.CSV_HEADERS)
        if not file_exists:
            writer.writeheader()
        writer.writerow({
            "id":          bill_id,
            "bill_type":   sanitize_csv_cell(bill["bill_type"]),
            "issuer":      sanitize_csv_cell(bill["issuer"]),
            "issue_date":  sanitize_csv_cell(bill["issue_date"]),
            "amount":      sanitize_csv_cell(clean_amount(bill["amount"])),
            "source_file": sanitize_csv_cell(source_file),
            "recorded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
    logger.info("Bill saved to %s", csv_path)
    return csv_path, True


def safe_upload_name(original_name: str | None, extension: str) -> str:
    """Build a safe file name from a sender-supplied name.
    Drops any directory part, replaces unsafe characters, limits the length and
    forces the extension that matches the verified MIME type."""
    name = (original_name or "").replace("\\", "/").split("/")[-1]
    stem = Path(name).stem
    stem = re.sub(r"[^\w\-]+", "_", stem).strip("_.")[:80]
    return f"{stem or 'document'}{extension}"

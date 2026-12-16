"""Bill rules without I/O: normalising fields, validating them and parsing amounts and dates."""

import calendar
import hashlib
import json
import logging
import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from . import config
from .translations import BILL_TYPE_NAMES, TRANSLATIONS, bill_type_name, t

logger = logging.getLogger(__name__)


BILL_FIELDS = ("bill_type", "issuer", "issue_date", "amount")


def clean_issuer(issuer: str) -> str:
    """Remove parenthesised text such as 'ΔΕΗ (DEH A.E.)' -> 'ΔΕΗ'. Legal forms outside
    parentheses are kept. If nothing is left, the original text is returned."""
    cleaned = issuer
    previous = None
    while previous != cleaned:  # handles nested parentheses
        previous = cleaned
        cleaned = re.sub(r"\([^()]*\)", "", cleaned)
    cleaned = " ".join(cleaned.split())
    return cleaned or issuer.strip()


def _fold(text: str) -> str:
    """Lower case without accents, for matching names ('Νερό' and 'ΝΕΡΟ' both give 'νερο')."""
    decomposed = unicodedata.normalize("NFD", text.casefold())
    return unicodedata.normalize("NFC", "".join(ch for ch in decomposed if not unicodedata.combining(ch))).strip()


def normalize_bill_type(raw: str) -> str:
    """Map free text from the LLM or the user to one of BILL_TYPES ('other' if unknown).
    The English type words and the type names of every supported language are recognised.
    An exact name wins; otherwise the longest name found inside the text."""
    text = _fold(raw)
    names = [(_fold(bill_type), bill_type) for bill_type in config.BILL_TYPES]
    for bill_type, translated in BILL_TYPE_NAMES.items():
        names += [(_fold(name), bill_type) for name in translated.values()]
    for name, bill_type in names:
        if name == text:
            return bill_type
    inside = [(len(name), -index, bill_type) for index, (name, bill_type) in enumerate(names) if name and name in text]
    return max(inside)[2] if inside else "other"


def normalize_bill(bill: dict) -> dict:
    """Bring LLM or user supplied bill fields into the canonical storage format:
    known bill type, issuer without parentheses (empty if not found), ISO date."""
    issuer = re.sub(r"[\x00-\x1f\x7f]", " ", str(bill.get("issuer", "")))
    issuer = clean_issuer(issuer) if issuer.strip() else ""
    if issuer.upper() == "NOT_FOUND":
        issuer = ""
    raw_date = str(bill.get("issue_date", "")).strip()
    parsed = parse_issue_date(raw_date)
    return {
        "bill_type":  normalize_bill_type(str(bill.get("bill_type", ""))),
        "issuer":     issuer,
        "issue_date": parsed.strftime("%Y-%m-%d") if parsed else raw_date,
        "amount":     str(bill.get("amount", "")).strip(),
    }


def date_window(today: date | None = None, months: int | None = None) -> tuple[date, date]:
    """Return (earliest, latest) accepted bill dates: `months` months back up to today."""
    today = today or date.today()
    months = config.BILL_DATE_WINDOW_MONTHS if months is None else months
    year, month = today.year, today.month - months
    while month < 1:
        month += 12
        year -= 1
    day = min(today.day, calendar.monthrange(year, month)[1])
    return date(year, month, day), today


class Problem(str):
    """A validation problem. As a string it is the English text (for logs and tests);
    `render(lang)` gives the text in the user's language."""

    def __new__(cls, key: str, **params):
        obj = super().__new__(cls, t(key, "English", **_problem_params(key, params, "English")))
        obj.key, obj.params = key, params
        return obj

    def render(self, lang: str) -> str:
        return t(self.key, lang, **_problem_params(self.key, self.params, lang))


def _problem_params(key: str, params: dict, lang: str) -> dict:
    if key == "v4_type_invalid":
        return {**params, "types": ", ".join(bill_type_name(bt, lang) for bt in config.BILL_TYPES)}
    return params


class InvalidBillError(ValueError):
    """Raised when a bill that fails validation is about to be saved."""

    def __init__(self, problems: list[Problem]):
        super().__init__("; ".join(problems))
        self.problems = problems


def validate_bill(bill: dict, today: date | None = None) -> list[Problem]:
    """Return a list of problems. Empty list means valid.
    An empty issuer is allowed; it is stored as an empty value."""
    problems = []
    if bill.get("bill_type") not in config.BILL_TYPES:
        problems.append(Problem("v4_type_invalid"))
    issuer = bill.get("issuer", "")
    if len(issuer) > config.MAX_ISSUER_LENGTH:
        problems.append(Problem("v5_issuer_long", max=config.MAX_ISSUER_LENGTH))
    parsed = parse_issue_date(str(bill.get("issue_date", "")))
    if parsed is None:
        problems.append(Problem("v1_date_invalid"))
    else:
        earliest, latest = date_window(today)
        if not earliest <= parsed.date() <= latest:
            problems.append(Problem(
                "v2_date_range", date=parsed.date().isoformat(),
                from_date=earliest.isoformat(), to_date=latest.isoformat()))
    if parse_amount(str(bill.get("amount", ""))) is None:
        problems.append(Problem("v3_amount_invalid"))
    return problems


def _parse_bill_json(raw: str, fallback: dict) -> dict:
    """Parse a JSON bill object from LLM output. Returns fallback on failure.
    Tolerates markdown fences and text around the JSON object."""
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    try:
        data = json.loads(match.group(0)) if match else None
    except json.JSONDecodeError:
        data = None
    if not isinstance(data, dict):
        logger.warning("Could not parse JSON object from LLM output: %r", raw)
        return fallback
    return normalize_bill({field: data.get(field, "") for field in BILL_FIELDS})


def parse_issue_date(issue_date: str):
    """Try to parse the issue date string into a datetime. Returns None if it fails."""
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d.%m.%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(issue_date.strip(), fmt)
        except ValueError:
            continue
    return None


def parse_amount(raw: str) -> Decimal | None:
    """Parse a money string such as '63,00€', '1.234,50' or '1,234.50' into a Decimal.
    Returns None if it cannot be parsed.
    Rules: when both separators appear, the last one is the decimal separator.
    A single separator followed by 1-2 digits is a decimal separator; followed by
    exactly 3 digits (or repeated) it is a thousands separator (European convention),
    so '63.000' is read as 63000."""
    text = re.sub(r"[^\d.,\-]", "", raw)
    negative = text.startswith("-")
    text = text.replace("-", "")
    if not text or not re.fullmatch(r"[\d.,]+", text) or not any(c.isdigit() for c in text):
        return None
    last_dot, last_comma = text.rfind("."), text.rfind(",")
    if last_dot >= 0 and last_comma >= 0:
        decimal_sep = "." if last_dot > last_comma else ","
    else:
        sep = "." if last_dot >= 0 else "," if last_comma >= 0 else None
        if sep is None:
            decimal_sep = None
        elif text.count(sep) > 1:
            decimal_sep = None
        else:
            decimals = len(text) - text.rfind(sep) - 1
            decimal_sep = sep if decimals in (1, 2) else None
    if decimal_sep:
        integer, _, fraction = text.rpartition(decimal_sep)
        integer = re.sub(r"[.,]", "", integer)
        text = f"{integer or '0'}.{fraction}"
    else:
        text = re.sub(r"[.,]", "", text)
    try:
        value = Decimal(text).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None
    return -value if negative else value


def clean_amount(raw: str) -> str:
    """Normalise an amount to a string with two decimals and a dot, e.g. '63.00'.
    Falls back to the original string if parsing fails."""
    value = parse_amount(raw)
    if value is None:
        logger.warning("Could not parse amount %r, saving as-is", raw)
        return raw.strip()
    return f"{value:.2f}"


def generate_bill_id(issuer: str, issue_date: str, amount: str) -> str:
    """Generate a short deterministic surrogate key from issuer, issue_date and amount.
    Inputs are normalised first so formatting differences (case, spacing, '63,00' vs
    '63.00', '05/11/2026' vs '2026-11-05') do not produce different keys."""
    dt = parse_issue_date(issue_date)
    date_part = dt.strftime("%Y-%m-%d") if dt else issue_date.strip().lower()
    issuer_part = " ".join(issuer.casefold().split())
    raw = f"{issuer_part}|{date_part}|{clean_amount(amount)}"
    return hashlib.sha256(raw.encode()).hexdigest()[:12]


def parse_correction_list(text: str) -> dict | None:
    """Parse 'type; issuer; date; amount' into a bill dict. Returns None if the text
    is not in that format (it then goes to the LLM as a free-text correction)."""
    parts = [p.strip() for p in text.split(";")]
    if len(parts) != config.BILL_FIELD_COUNT or not all(parts):
        return None
    return normalize_bill(dict(zip(BILL_FIELDS, parts)))


_SUMMARY_LABEL = re.compile(r"^\d+\.\s*(.+?)\s*[:：]\s*\{(\w+)\}\s*$")


def _field_labels() -> dict[str, str]:
    """Folded field label -> bill field, taken from the summary the bot itself shows, in every language."""
    labels = {}
    for text in TRANSLATIONS["bill_summary"].values():
        for line in text.splitlines():
            match = _SUMMARY_LABEL.match(line.strip())
            if match and match.group(2) in BILL_FIELDS:
                labels[_fold(match.group(1))] = match.group(2)
    return labels


def _labelled_fields(text: str) -> dict[str, str]:
    """Fields found in lines such as '2. Issuer: ACME', '**Amount:** 25,00' or 'Εκδότης: ΕΥΔΑΠ'."""
    labels = _field_labels()
    found = {}
    for line in text.splitlines():
        line = re.sub(r"^[\s>*•\-\d.)]+", "", line)  # list numbers and bullets
        match = re.match(r"(.+?)\s*[:：]\s*(.*)$", line)
        if not match:
            continue
        field = labels.get(_fold(match.group(1).strip("*_ ")))
        value = match.group(2).strip("*_ ").strip()
        if field and value and field not in found:
            found[field] = value
    return found


def parse_manual_bill(text: str) -> dict | None:
    """A bill typed in the chat, for the program to handle without the model. Two formats:
      type; issuer; date; amount            (at least three of the four parts filled in)
      lines with the labels the bot shows   (at least three of the four fields), in any supported language
    Returns the normalised bill (a missing field is empty, validation reports it), or None for ordinary chat."""
    parts = [p.strip() for p in text.split(";")]
    if len(parts) == config.BILL_FIELD_COUNT and sum(1 for p in parts if p) >= 3:
        bill = normalize_bill(dict(zip(BILL_FIELDS, parts)))
        # Ordinary text with semicolons is not a bill: it needs a date or an amount
        if parse_issue_date(bill["issue_date"]) or parse_amount(bill["amount"]) is not None:
            return bill
        return None
    fields = _labelled_fields(text)
    if len(fields) >= 3:
        return normalize_bill({field: fields.get(field, "") for field in BILL_FIELDS})
    return None

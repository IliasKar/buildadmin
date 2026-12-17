from datetime import date, timedelta
from types import SimpleNamespace
import time as _time

import pymupdf


def recent(days_ago: int = 10) -> date:
    return date.today() - timedelta(days=days_ago)


def make_bill(**overrides):
    bill = {"bill_type": "water", "issuer": "EYDAP", "issue_date": recent().isoformat(), "amount": "10.00"}
    bill.update(overrides)
    return bill


def make_pdf(path, pages):
    doc = pymupdf.open()
    for _ in range(pages):
        doc.new_page()
    doc.save(path)
    doc.close()


class FakeMessage:
    def __init__(self, text="", document=None, photo=None):
        self.text, self.document, self.photo, self.caption = text, document, photo, None
        self.replies = []

    async def reply_text(self, text):
        self.replies.append(text)


class FakeBot:
    async def send_chat_action(self, **kw):
        pass


def make_update(message):
    return SimpleNamespace(message=message, effective_chat=SimpleNamespace(id=1),
                           effective_user=SimpleNamespace(id=42))


def make_context(user_data=None):
    return SimpleNamespace(user_data=user_data if user_data is not None else {"preferred_language": "English"},
                           bot=FakeBot())


def pending_ctx(**extra):
    data = {"preferred_language": "English",
            "pending_bill": {"bill": make_bill(), "source_file": "f.pdf", "updated_at": _time.time()}}
    data.update(extra)
    return make_context(data)


class FakeDb:
    """Stands in for buildadmin.db: an in-memory costs table. Set `down = True` for an outage.
    `calls` records what the bot asked for, in order."""

    def __init__(self):
        from buildadmin import config
        self.costs = {}
        self.admins = []  # dicts with admin_name, admin_surname, telegram_username, is_active
        self.down = False
        self.calls = []
        self._invoice_type_of = {bill_type: name for name, bill_type in config.INVOICE_TYPE_BILL_TYPE.items()}

    def _unavailable(self):
        from buildadmin import db
        return db.DatabaseUnavailable("fake database is down")

    def add(self, issued_date, issuer, amount, invoice_type="electric power"):
        """Preload a bill for the query tests. `issued_date` is YYYY-MM-DD."""
        from decimal import Decimal
        from buildadmin import bills
        key = bills.generate_bill_id(issuer, issued_date, str(amount))
        self.costs[key] = {"month": issued_date[:7], "issued_date": date.fromisoformat(issued_date), "issuer": issuer,
                           "total_amount": Decimal(str(amount)), "invoice_type": invoice_type,
                           "source_file": "preloaded", "recorded_by": None}
        return key

    def save_cost(self, bill, source_file, recorded_by=None):
        from buildadmin import bills
        problems = bills.validate_bill(bill)
        if problems:
            raise bills.InvalidBillError(problems)  # like the real one: no contact with the database
        self.calls.append(("save", bill["issuer"], source_file, recorded_by))
        if self.down:
            raise self._unavailable()
        issued = bills.parse_issue_date(bill["issue_date"]).date()
        key = bills.generate_bill_id(bill["issuer"], bill["issue_date"], bill["amount"])
        month = issued.strftime("%Y-%m")
        if key in self.costs:
            return month, False
        self.costs[key] = {"month": month, "issued_date": issued, "issuer": bill["issuer"],
                           "total_amount": bills.parse_amount(bills.clean_amount(bill["amount"])),
                           "invoice_type": self._invoice_type_of.get(bill["bill_type"], "Others"),
                           "source_file": source_file, "recorded_by": recorded_by}
        return month, True

    def run_query(self, spec):
        from decimal import Decimal
        from buildadmin import config, db
        self.calls.append(("query", spec.query, spec.month, spec.invoice_type))
        if self.down:
            raise self._unavailable()
        if spec.query == "list_admins":
            admins = [a for a in self.admins if a["is_active"]]
            return db.QueryResult(count=len(admins), total=Decimal(0), rows=[], admins=admins)
        matching = sorted(
            ((key, row) for key, row in self.costs.items()
             if row["month"] == spec.month and spec.invoice_type in (None, row["invoice_type"])),
            key=lambda item: (item[1]["issued_date"], item[1]["issuer"], item[0]))
        rows = []
        if spec.query == "list_bills":
            rows = [{"issued_date": r["issued_date"], "issuer": r["issuer"], "total_amount": r["total_amount"],
                     "invoice_type": r["invoice_type"], "bill_type": config.INVOICE_TYPE_BILL_TYPE[r["invoice_type"]]}
                    for _, r in matching[:config.QUERY_ROW_LIMIT]]
        return db.QueryResult(count=len(matching), total=sum((r["total_amount"] for _, r in matching), Decimal(0)), rows=rows)


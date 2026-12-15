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

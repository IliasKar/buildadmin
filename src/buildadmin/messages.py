"""User-facing messages. The texts live in translations.py."""

from . import config
from .bills import Problem
from .queries import QuerySpec
from .translations import bill_type_name, t



def msg_file_saved(filename: str, lang: str) -> str:
    return t("file_saved", lang, filename=filename)


def msg_analysing(lang: str) -> str:
    return t("analysing", lang)


def msg_ocr_failed(lang: str) -> str:
    return t("ocr_failed", lang)


def msg_ocr_error(lang: str) -> str:
    return t("ocr_error", lang)


def msg_unsupported_file(lang: str) -> str:
    return t("unsupported_file", lang)


def msg_image_saved(filename: str, lang: str) -> str:
    return t("image_saved", lang, filename=filename)


def _bill_params(bill: dict, lang: str) -> dict:
    return {**bill, "bill_type": bill_type_name(bill["bill_type"], lang)}


def msg_bill_summary(bill: dict, lang: str) -> str:
    return t("bill_summary", lang, **_bill_params(bill, lang))


def msg_confirmation(lang: str) -> str:
    return t("confirmation", lang)


def msg_saved_ok(bill: dict, month: str, lang: str) -> str:
    return t("saved_ok", lang, month=month, **_bill_params(bill, lang))


def msg_duplicate(bill: dict, month: str, lang: str) -> str:
    return t("duplicate", lang, month=month, **_bill_params(bill, lang))


def msg_validation_warning(problems: list, lang: str) -> str:
    lines = "\n".join(
        f"• {p.render(lang) if isinstance(p, Problem) else p}" for p in problems)
    return t("validation_warning", lang, problems=lines)


def msg_file_too_large(lang: str) -> str:
    return t("file_too_large", lang, max_mb=config.MAX_FILE_MB)


def msg_too_many_pages(lang: str) -> str:
    return t("too_many_pages", lang, max_pages=config.MAX_PDF_PAGES)


def msg_image_too_large(lang: str) -> str:
    return t("image_too_large", lang)


def msg_ocr_timeout(lang: str) -> str:
    return t("ocr_timeout", lang)


def msg_file_queued(filename: str, position: int, lang: str) -> str:
    return t("file_queued", lang, filename=filename, position=position)


def msg_queue_full(lang: str) -> str:
    return t("queue_full", lang, max_files=config.MAX_QUEUED_FILES)


def msg_next_file(filename: str, lang: str) -> str:
    return t("next_file", lang, filename=filename)


def msg_pending_reminder(lang: str) -> str:
    return t("pending_reminder", lang)


def msg_pending_expired(lang: str) -> str:
    return t("pending_expired", lang, hours=config.PENDING_EXPIRY_HOURS)


def msg_cancelled(lang: str) -> str:
    return t("cancelled", lang)


def msg_nothing_to_cancel(lang: str) -> str:
    return t("nothing_to_cancel", lang)


def msg_database_unavailable(lang: str) -> str:
    return t("database_unavailable", lang)


def msg_query_failed(lang: str) -> str:
    return t("query_failed", lang)


def msg_query_not_understood(lang: str) -> str:
    return t("query_not_understood", lang)


def msg_query_result(spec: QuerySpec, result, lang: str) -> str:
    """The answer to a data question, built by the program from the query result.
    Amounts are in euro. At most config.QUERY_ROW_LIMIT bills are listed."""
    if spec.query == "list_admins":
        if not result.admins:
            return t("query_no_admins", lang)
        lines = [t("query_admin_title" if len(result.admins) == 1 else "query_admins_title", lang), ""]
        for admin in result.admins:
            username = f" (@{admin['telegram_username']})" if admin["telegram_username"] else ""
            lines.append(f"• {admin['admin_name']} {admin['admin_surname']}{username}")
        return "\n".join(lines)
    kind = f" ({bill_type_name(config.INVOICE_TYPE_BILL_TYPE[spec.invoice_type], lang)})" if spec.invoice_type else ""
    total = f"{result.total:.2f}"
    if result.count == 0:
        return t("query_no_bills", lang, month=spec.month, filter=kind)
    if spec.query == "total":
        return t("query_total_title", lang, month=spec.month, filter=kind, total=total, count=result.count)
    lines = [t("query_bills_title", lang, month=spec.month, filter=kind), ""]
    for row in result.rows:
        lines.append(f"• {row['issued_date'].isoformat()}  {row['issuer'] or '—'}  "
                     f"{bill_type_name(row['bill_type'], lang)}  {row['total_amount']:.2f} €")
    if result.count > len(result.rows):
        lines.append(t("query_truncated", lang, more=result.count - len(result.rows)))
    lines += ["", t("query_count_line", lang, count=result.count, total=total)]
    return "\n".join(lines)


# Static (not LLM-translated) because it is used when the LLM itself may be unavailable.
UNAVAILABLE_TEXT = (
    "⚠ Ο βοηθός δεν είναι διαθέσιμος αυτή τη στιγμή. Δοκιμάστε ξανά αργότερα.\n"
    "⚠ The assistant is temporarily unavailable. Please try again later."
)


def unavailable_text(user_data: dict) -> str:
    """Notice in the user's stored language, or the bilingual text if none is stored."""
    lang = user_data.get(config.PREFERRED_LANG_KEY)
    return t("unavailable", lang) if lang else UNAVAILABLE_TEXT

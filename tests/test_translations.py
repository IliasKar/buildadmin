import re
from datetime import date, timedelta

import pytest

from buildadmin import bills, config, messages
from buildadmin import translations as tr

LANGS = sorted(set(tr.LANG_CODES.values()))
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def test_every_message_exists_in_every_language():
    for key, texts in tr.TRANSLATIONS.items():
        assert set(texts) == set(LANGS), key
        assert all(text.strip() for text in texts.values()), key


def test_placeholders_match_english():
    for key, texts in tr.TRANSLATIONS.items():
        expected = sorted(PLACEHOLDER.findall(texts["en"]))
        for lang, text in texts.items():
            assert sorted(PLACEHOLDER.findall(text)) == expected, (key, lang)


def test_no_stray_braces():
    for key, texts in tr.TRANSLATIONS.items():
        for lang, text in texts.items():
            assert re.sub(r"\{\w+\}", "", text).count("{") == 0, (key, lang)
            assert re.sub(r"\{\w+\}", "", text).count("}") == 0, (key, lang)


def test_keywords_are_kept_in_every_language():
    for lang in LANGS:
        assert re.search(r"\bok\b", tr.TRANSLATIONS["confirmation"][lang]), lang
        for key in ("file_queued", "pending_reminder"):
            assert "/cancel" in tr.TRANSLATIONS[key][lang] and re.search(r"\bok\b", tr.TRANSLATIONS[key][lang])


def test_every_message_formats_with_its_placeholders():
    for key, texts in tr.TRANSLATIONS.items():
        params = {name: "X" for name in PLACEHOLDER.findall(texts["en"])}
        for lang in tr.LANG_CODES:
            assert tr.t(key, lang, **params)


def test_fallback_to_english():
    assert tr.t("cancelled", "Klingon") == tr.TRANSLATIONS["cancelled"]["en"]
    assert tr.t("cancelled", None) == tr.TRANSLATIONS["cancelled"]["en"]
    assert tr.t("cancelled", "el") == tr.TRANSLATIONS["cancelled"]["el"]
    assert tr.t("cancelled", "Greek") == tr.TRANSLATIONS["cancelled"]["el"]


def test_missing_language_entry_falls_back(monkeypatch):
    monkeypatch.setitem(tr.TRANSLATIONS, "cancelled", {"en": "english only"})
    assert tr.t("cancelled", "German") == "english only"


def test_bill_type_names():
    assert set(tr.BILL_TYPE_NAMES) == set(config.BILL_TYPES)
    for names in tr.BILL_TYPE_NAMES.values():
        assert set(names) == set(LANGS)
    assert tr.bill_type_name("water", "Greek") == "νερό"
    assert tr.bill_type_name("water", "Klingon") == "water"
    assert tr.bill_type_name("unknown-type", "Greek") == "unknown-type"


def test_placeholder_values_with_braces_are_safe():
    assert "{x}" in tr.t("file_saved", "English", filename="{x}")


def test_problem_is_english_string_and_renders_translated():
    old = (date.today() - timedelta(days=400)).isoformat()
    bill = {"bill_type": "water", "issuer": "x", "issue_date": old, "amount": "1"}
    (problem,) = bills.validate_bill(bill)
    assert isinstance(problem, str) and "outside the accepted period" in problem
    assert problem.render("Greek").startswith("Η ημερομηνία έκδοσης")
    assert old in problem.render("German")


def test_invalid_type_problem_lists_translated_names():
    (problem,) = bills.validate_bill({"bill_type": "x", "issuer": "", "issue_date": date.today().isoformat(), "amount": "1"})
    assert problem.startswith("Bill type must be one of: electricity, water")
    assert "νερό" in problem.render("Greek") and "ηλεκτρισμός" in problem.render("Greek")


def test_summary_and_saved_messages_use_translated_type():
    bill = {"bill_type": "electricity", "issuer": "ΔΕΗ", "issue_date": "2026-11-23", "amount": "63.00"}
    assert "Bill type: electricity" in messages.msg_bill_summary(bill, "English")
    assert "Τύπος λογαριασμού: ηλεκτρισμός" in messages.msg_bill_summary(bill, "Greek")
    assert "ηλεκτρισμός, ΔΕΗ, 2026-11-23, 63.00" in messages.msg_saved_ok(bill, "11_2026.csv", "Greek")
    assert "Strom" in messages.msg_duplicate(bill, "11_2026.csv", "German")


@pytest.mark.parametrize("lang", sorted(tr.LANG_CODES))
def test_all_msg_functions_work_in_every_language(lang):
    bill = {"bill_type": "water", "issuer": "EYDAP", "issue_date": "2026-11-01", "amount": "5.00"}
    problems = bills.validate_bill({**bill, "issue_date": "x", "amount": "y"})
    outputs = [
        messages.msg_file_saved("a.pdf", lang), messages.msg_image_saved("a.jpg", lang), messages.msg_analysing(lang),
        messages.msg_ocr_failed(lang), messages.msg_ocr_error(lang), messages.msg_unsupported_file(lang),
        messages.msg_bill_summary(bill, lang), messages.msg_confirmation(lang), messages.msg_saved_ok(bill, "f.csv", lang),
        messages.msg_duplicate(bill, "f.csv", lang), messages.msg_validation_warning(problems, lang),
        messages.msg_file_too_large(lang), messages.msg_too_many_pages(lang), messages.msg_image_too_large(lang),
        messages.msg_ocr_timeout(lang), messages.msg_file_queued("a.pdf", 2, lang), messages.msg_queue_full(lang),
        messages.msg_next_file("a.pdf", lang), messages.msg_pending_reminder(lang), messages.msg_pending_expired(lang),
        messages.msg_cancelled(lang), messages.msg_nothing_to_cancel(lang),
    ]
    assert all(o and "{" not in o for o in outputs)


def test_manual_entry_instructions_keep_ok_in_latin_letters_in_every_language():
    for language, text in tr.TRANSLATIONS["manual_entry_instructions"].items():
        assert re.search(r"\bok\b", text), language


def test_the_examples_in_the_manual_entry_instructions_work_when_copied_in_every_language():
    from buildadmin import bills
    for language, text in tr.TRANSLATIONS["manual_entry_instructions"].items():
        example_lines = [line for line in text.splitlines() if line.count(";") == 3 and not line.startswith("•")]
        assert len(example_lines) == 1, language
        for typed in (example_lines[0], text):  # the one-line example, and the four labelled lines inside the message
            bill = bills.parse_manual_bill(typed)
            assert bill is not None, (language, typed[:60])
            assert (bill["bill_type"], bill["issuer"], bill["issue_date"], bill["amount"]) == (
                "water", "ΕΥΔΑΠ", "2026-11-22", "25,00"), (language, bill)

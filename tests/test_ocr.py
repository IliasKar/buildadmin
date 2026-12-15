import pytest

from buildadmin import config, ocr, handlers
from helpers import make_pdf


def test_pdf_with_too_many_pages_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MAX_PDF_PAGES", 3)
    pdf = tmp_path / "big.pdf"
    make_pdf(pdf, 4)
    with pytest.raises(ocr.TooManyPagesError):
        ocr.extract_text_from_pdf(pdf)


def test_pdf_at_page_limit_is_accepted(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MAX_PDF_PAGES", 3)
    monkeypatch.setattr(ocr.pytesseract, "image_to_string", lambda *a, **k: "text")
    pdf = tmp_path / "ok.pdf"
    make_pdf(pdf, 3)
    assert ocr.extract_text_from_pdf(pdf).count("text") == 3


def test_ocr_receives_timeout_and_render_is_capped(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(config, "MAX_RENDER_SIDE_PX", 500)
    monkeypatch.setattr(ocr.pytesseract, "image_to_string",
                        lambda img, **k: seen.append((img.size, k["timeout"])) or "")
    pdf = tmp_path / "p.pdf"
    make_pdf(pdf, 1)
    ocr.extract_text_from_pdf(pdf)
    (width, height), timeout = seen[0]
    assert max(width, height) <= 500 and timeout == config.OCR_PAGE_TIMEOUT_S


def test_corrupt_pdf_raises(tmp_path):
    bad = tmp_path / "bad.pdf"
    bad.write_bytes(b"not a pdf")
    with pytest.raises(Exception):
        ocr.extract_text_from_pdf(bad)


def test_oversized_image_is_rejected(tmp_path, monkeypatch):
    from PIL import Image
    monkeypatch.setattr(config, "MAX_IMAGE_PIXELS", 1000)
    img = tmp_path / "big.png"
    Image.new("RGB", (100, 100)).save(img)
    with pytest.raises(ocr.ImageTooLargeError):
        handlers.extract_text_from_image(img)

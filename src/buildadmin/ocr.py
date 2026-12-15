"""Text extraction from PDFs and images with Tesseract, with resource limits."""

from pathlib import Path

import pymupdf
import pytesseract
from PIL import Image

from . import config


OCR_LANGS = "eng+ell+deu+fra+ita+por+spa"


class DocumentLimitError(Exception):
    """Base class for documents rejected because they exceed a resource limit."""


class TooManyPagesError(DocumentLimitError):
    pass


class ImageTooLargeError(DocumentLimitError):
    pass


def extract_text_from_image(image_path: Path) -> str:
    """Run Tesseract OCR on an image file."""
    with Image.open(image_path) as img:  # opening reads only the header
        if img.width * img.height > config.MAX_IMAGE_PIXELS:
            raise ImageTooLargeError(f"{img.width}x{img.height} pixels")
        return pytesseract.image_to_string(
            img.convert("RGB"), lang=OCR_LANGS, timeout=config.OCR_PAGE_TIMEOUT_S)


def extract_text_from_pdf(pdf_path: Path) -> str:
    """Render each PDF page to an image and run Tesseract OCR on it."""
    with pymupdf.open(pdf_path) as doc:
        if doc.needs_pass:
            raise ValueError("PDF is password protected")
        if len(doc) > config.MAX_PDF_PAGES:
            raise TooManyPagesError(f"{len(doc)} pages")
        full_text = []
        for page in doc:
            longest_side = max(page.rect.width, page.rect.height) or 1
            zoom = min(2.0, config.MAX_RENDER_SIDE_PX / longest_side)
            pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            full_text.append(pytesseract.image_to_string(
                img, lang=OCR_LANGS, timeout=config.OCR_PAGE_TIMEOUT_S))
    return "\n".join(full_text)

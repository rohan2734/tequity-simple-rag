from __future__ import annotations

import io


def extract_text(content: str | bytes, filename: str = "") -> str:
    """
    Extract plain text from content.
    - If bytes and filename ends with .pdf → PyMuPDF, OCR fallback if empty
    - Otherwise treat as plain text string
    """
    if isinstance(content, bytes) and filename.lower().endswith(".pdf"):
        return _extract_pdf(content)
    if isinstance(content, bytes):
        return content.decode("utf-8", errors="replace")
    return content


def _extract_pdf(pdf_bytes: bytes) -> str:
    try:
        import fitz  # PyMuPDF
    except ImportError:
        raise RuntimeError("PyMuPDF not installed; cannot process PDF files")

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages: list[str] = []
    for page in doc:
        text = page.get_text("text")
        pages.append(text)
    full_text = "\n".join(pages)

    if full_text.strip():
        return full_text

    # Fallback: OCR
    return _ocr_pdf(doc)


def _ocr_pdf(doc) -> str:
    try:
        import pytesseract
        from PIL import Image
        import fitz
    except ImportError:
        return ""

    pages: list[str] = []
    for page in doc:
        pix = page.get_pixmap(dpi=200)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        text = pytesseract.image_to_string(img)
        pages.append(text)
    return "\n".join(pages)

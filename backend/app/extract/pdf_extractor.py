from pathlib import Path

from pydantic import BaseModel


class TextBlock(BaseModel):
    """Extracted text block with document, page, and bounding box provenance."""

    doc: str
    page: int
    bbox: tuple[float, float, float, float]
    text: str


def extract_pdf_blocks_with_warnings(
    pdf_path: str,
    low_text_threshold: int = 50,
) -> tuple[list[TextBlock], int, list[str]]:
    """Extract text blocks page-by-page using PyMuPDF, recording low-text and failure warnings."""
    try:
        import pymupdf  # type: ignore
    except ImportError:
        return [], 0, ["PyMuPDF is not installed"]

    blocks: list[TextBlock] = []
    warnings: list[str] = []
    doc_name = Path(pdf_path).name
    page_count = 0

    try:
        document = pymupdf.open(pdf_path)
    except Exception as exc:
        return [], 0, [f"{doc_name}: extraction failed on page 1 ({type(exc).__name__})"]

    with document:
        page_count = len(document)
        for page_index in range(page_count):
            page_num = page_index + 1
            try:
                page = document[page_index]
                page_chars = 0
                for x0, y0, x1, y1, text, *_ in page.get_text("blocks"):
                    cleaned = str(text).strip()
                    if cleaned:
                        page_chars += len(cleaned)
                        blocks.append(
                            TextBlock(
                                doc=doc_name,
                                page=page_num,
                                bbox=(round(float(x0), 2), round(float(y0), 2), round(float(x1), 2), round(float(y1), 2)),
                                text=cleaned,
                            )
                        )
                if page_chars < low_text_threshold:
                    warnings.append(f"{doc_name}: low-text page {page_num} ({page_chars} chars)")
            except Exception as exc:
                warnings.append(f"{doc_name}: extraction failed on page {page_num} ({type(exc).__name__})")

    return blocks, page_count, warnings


def extract_pdf_blocks(pdf_path: str) -> list[TextBlock]:
    """Extract text blocks with bounding boxes using PyMuPDF when available."""
    blocks, _, _ = extract_pdf_blocks_with_warnings(pdf_path)
    return blocks

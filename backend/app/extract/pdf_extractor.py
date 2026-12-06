from pydantic import BaseModel


class TextBlock(BaseModel):
    """Extracted text block with document, page, and bounding box provenance."""

    doc: str
    page: int
    bbox: tuple[float, float, float, float]
    text: str


def extract_pdf_blocks(pdf_path: str) -> list[TextBlock]:
    """Extract text blocks with bounding boxes using PyMuPDF (fitz) when available."""
    try:
        import fitz  # type: ignore
    except ImportError:
        return []

    blocks: list[TextBlock] = []
    with fitz.open(pdf_path) as document:
        for page_index, page in enumerate(document, start=1):
            for x0, y0, x1, y1, text, *_ in page.get_text("blocks"):
                cleaned = text.strip()
                if cleaned:
                    blocks.append(
                        TextBlock(
                            doc=pdf_path,
                            page=page_index,
                            bbox=(round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)),
                            text=cleaned,
                        )
                    )
    return blocks

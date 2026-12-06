from typing import Any


def extract_tables_from_pdf(pdf_path: str) -> list[dict[str, Any]]:
    """Extract tables as page-indexed records using pdfplumber when available."""
    try:
        import pdfplumber  # type: ignore
    except ImportError:
        return []

    results: list[dict[str, Any]] = []
    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages, start=1):
            for idx, table in enumerate(page.extract_tables() or [], start=1):
                results.append({"doc": pdf_path, "page": page_num, "table_index": idx, "rows": table})
    return results

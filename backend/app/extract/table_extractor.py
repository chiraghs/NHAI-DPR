from pathlib import Path
from typing import Any


def _round_bbox(bbox: Any) -> list[float] | None:
    if not bbox or len(bbox) != 4:
        return None
    return [round(float(coord), 2) for coord in bbox]


def extract_tables_with_warnings(pdf_path: str) -> tuple[list[dict[str, Any]], int, list[str]]:
    """Extract tables with page, table bbox, and row bboxes using pdfplumber, recording per-page warnings."""
    try:
        import pdfplumber  # type: ignore
    except ImportError:
        return [], 0, ["pdfplumber is not installed"]

    results: list[dict[str, Any]] = []
    warnings: list[str] = []
    doc_name = Path(pdf_path).name
    page_count = 0

    try:
        pdf = pdfplumber.open(pdf_path)
    except Exception as exc:
        return [], 0, [f"{doc_name}: extraction failed on page 1 ({exc})"]

    with pdf:
        page_count = len(pdf.pages)
        for page_num, page in enumerate(pdf.pages, start=1):
            try:
                found_tables = page.find_tables() or []
                for idx, table in enumerate(found_tables, start=1):
                    rows = table.extract() or []
                    row_bboxes = [_round_bbox(getattr(row, "bbox", None)) for row in (table.rows or [])]
                    results.append(
                        {
                            "doc": doc_name,
                            "page": page_num,
                            "table_index": idx,
                            "bbox": _round_bbox(getattr(table, "bbox", None)),
                            "row_bboxes": row_bboxes,
                            "rows": rows,
                        }
                    )
            except Exception as exc:
                warnings.append(f"{doc_name}: extraction failed on page {page_num} ({exc})")

    return results, page_count, warnings


def extract_tables_from_pdf(pdf_path: str) -> list[dict[str, Any]]:
    """Extract tables as page-indexed records using pdfplumber when available."""
    results, _, _ = extract_tables_with_warnings(pdf_path)
    return results

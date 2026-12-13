from pathlib import Path
from typing import Any


def _round_bbox(bbox: Any) -> list[float] | None:
    if not bbox or len(bbox) != 4:
        return None
    return [round(float(coord), 2) for coord in bbox]


def _extract_tables_pymupdf_fallback(pdf_path: str) -> tuple[list[dict[str, Any]], int, list[str]]:
    """Fallback table extractor using PyMuPDF page.find_tables() when pdfplumber/pdfminer fails."""
    try:
        import pymupdf  # type: ignore
    except ImportError:
        return [], 0, [f"{Path(pdf_path).name}: PyMuPDF fallback unavailable"]

    results: list[dict[str, Any]] = []
    warnings: list[str] = []
    doc_name = Path(pdf_path).name
    page_count = 0

    try:
        doc = pymupdf.open(pdf_path)
    except Exception as exc:
        return [], 0, [f"{doc_name}: extraction failed on page 1 ({exc})"]

    with doc:
        page_count = len(doc)
        for page_idx in range(page_count):
            page_num = page_idx + 1
            try:
                page = doc[page_idx]
                finder = page.find_tables()
                for t_idx, tbl in enumerate(getattr(finder, "tables", []) or [], start=1):
                    rows = tbl.extract() or []
                    row_bboxes = [_round_bbox(getattr(r, "bbox", None)) for r in (getattr(tbl, "rows", None) or [])]
                    results.append(
                        {
                            "doc": doc_name,
                            "page": page_num,
                            "table_index": t_idx,
                            "bbox": _round_bbox(getattr(tbl, "bbox", None)),
                            "row_bboxes": row_bboxes,
                            "rows": rows,
                            "extractor": "pymupdf_fallback",
                        }
                    )
            except Exception as exc:
                warnings.append(f"{doc_name}: PyMuPDF table fallback failed on page {page_num} ({type(exc).__name__})")

    return results, page_count, warnings


def extract_tables_with_warnings(pdf_path: str) -> tuple[list[dict[str, Any]], int, list[str]]:
    """Extract tables via pdfplumber with automatic PyMuPDF fallback on pdfminer errors."""
    try:
        import pdfplumber  # type: ignore
    except ImportError:
        return _extract_tables_pymupdf_fallback(pdf_path)

    results: list[dict[str, Any]] = []
    warnings: list[str] = []
    doc_name = Path(pdf_path).name
    page_count = 0

    pdf = None
    try:
        pdf = pdfplumber.open(pdf_path)
        pages = list(pdf.pages)
        page_count = len(pages)
        for page_num, page in enumerate(pages, start=1):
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
                            "extractor": "pdfplumber",
                        }
                    )
            except Exception as exc:
                warnings.append(
                    f"{doc_name}: pdfplumber failed on page {page_num} ({type(exc).__name__}), using PyMuPDF fallback"
                )
                fb_tables, _, fb_warnings = _extract_tables_pymupdf_fallback(pdf_path)
                results.extend([t for t in fb_tables if t["page"] == page_num])
                warnings.extend(fb_warnings)
    except Exception as exc:
        warnings.append(
            f"{doc_name}: pdfplumber failed ({type(exc).__name__}: {str(exc)[:80]}), using PyMuPDF fallback"
        )
        fb_tables, fb_pages, fb_warnings = _extract_tables_pymupdf_fallback(pdf_path)
        return fb_tables, fb_pages, warnings + fb_warnings
    finally:
        if pdf is not None:
            try:
                pdf.close()
            except Exception:
                # Some malformed PDFs raise PdfminerException during close()
                pass

    return results, page_count, warnings


def extract_tables_from_pdf(pdf_path: str) -> list[dict[str, Any]]:
    """Extract tables as page-indexed records using pdfplumber (with PyMuPDF fallback)."""
    results, _, _ = extract_tables_with_warnings(pdf_path)
    return results

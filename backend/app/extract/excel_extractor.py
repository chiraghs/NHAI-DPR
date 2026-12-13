import re
from pathlib import Path
from typing import Any

SHEET_SYNONYMS: dict[str, str] = {
    "abs-": "abstract",
    "abs.": "abstract",
    "abs ": "abstract",
    "mes-": "measurement",
    "mes.": "measurement",
    "mes ": "measurement",
    "meas.": "measurement",
    "recap": "recap",
    "tcs schedule": "tcs_schedule",
    "lane configuration": "lane_config",
    "minor bridge": "structure",
    "major bridge": "structure",
    "culvert": "structure",
    "cd works": "structure",
    "grade sep": "structure",
    "railway structures": "structure",
    "hcr": "curve_horizontal",
    "vcr": "curve_vertical",
}

_HEADER_HINTS = {
    "abstract": {"sr", "quantity", "qty", "rate", "amount", "description", "unit"},
    "measurement": {"s no", "sr", "description", "nos", "length", "width", "depth", "quantity", "unit"},
    "recap": {"sr", "description", "amount", "old amount", "diff"},
    "tcs_schedule": {"chainage", "length", "tcs"},
    "lane_config": {"tcs", "length", "lhs", "rhs", "median"},
    "structure": {"chainage", "structure", "span", "width", "type", "proposal"},
    "curve_horizontal": {"radius", "start station", "end station", "length", "type"},
    "curve_vertical": {"pvi", "grade", "k value", "length"},
}


def route_sheet_name(sheet_name: str) -> str:
    """Route an Excel sheet name to a canonical parser category, or 'unknown'."""
    norm = re.sub(r"\s+", " ", sheet_name.strip().lower())
    for pattern, kind in SHEET_SYNONYMS.items():
        if pattern in norm or norm.startswith(pattern.strip()):
            return kind
    return "unknown"


def _detect_header_row(rows: list[list[Any]], kind: str) -> int:
    hints = _HEADER_HINTS.get(kind, set())
    best_idx = 0
    best_score = -1
    for idx, row in enumerate(rows[:10]):
        text_cells = [str(c).strip().lower() for c in row if isinstance(c, str) and c.strip() and not c.startswith("=")]
        if len(text_cells) < 3:
            continue
        blob = " | ".join(text_cells)
        score = sum(1 for h in hints if h in blob)
        if score > best_score:
            best_score = score
            best_idx = idx
    return best_idx


def extract_workbook_structured(xlsx_path: str) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Load workbook twice (formulas + cached values), route sheets, and warn on unknown sheets."""
    try:
        import openpyxl  # type: ignore
        from openpyxl.utils import get_column_letter  # type: ignore
    except ImportError:
        return {}, ["openpyxl is not installed"]

    path = Path(xlsx_path)
    if not path.exists():
        return {}, [f"{path.name}: file not found"]

    wb_f = openpyxl.load_workbook(path, read_only=True, data_only=False)
    wb_v = openpyxl.load_workbook(path, read_only=True, data_only=True)
    routed: dict[str, dict[str, Any]] = {}
    warnings: list[str] = []

    try:
        for sheet_name in wb_f.sheetnames:
            kind = route_sheet_name(sheet_name)
            if kind == "unknown":
                warnings.append(f"{path.name} [{sheet_name}]: not parsed (unknown sheet pattern)")
                continue

            ws_f = wb_f[sheet_name]
            ws_v = wb_v[sheet_name]
            formula_rows: list[list[Any]] = []
            value_rows: list[list[Any]] = []
            row_numbers: list[int] = []

            for r_idx, (fr, vr) in enumerate(
                zip(ws_f.iter_rows(values_only=True), ws_v.iter_rows(values_only=True)),
                start=1,
            ):
                if any(c is not None and str(c).strip() != "" for c in fr) or any(
                    c is not None and str(c).strip() != "" for c in vr
                ):
                    formula_rows.append(list(fr))
                    value_rows.append(list(vr))
                    row_numbers.append(r_idx)

            if not value_rows:
                warnings.append(f"{path.name} [{sheet_name}]: empty sheet")
                continue

            header_pos = _detect_header_row(value_rows, kind)
            header_row_num = row_numbers[header_pos]
            headers = [str(c).replace("\n", " ").strip() if c is not None else "" for c in value_rows[header_pos]]
            col_letters = [get_column_letter(i) for i in range(1, len(headers) + 1)]

            routed[sheet_name] = {
                "doc": path.name,
                "sheet": sheet_name,
                "kind": kind,
                "header_pos": header_pos,
                "header_row_num": header_row_num,
                "headers": headers,
                "col_letters": col_letters,
                "formula_rows": formula_rows,
                "value_rows": value_rows,
                "row_numbers": row_numbers,
            }
    finally:
        wb_f.close()
        wb_v.close()

    return routed, warnings


def extract_excel_rows(xlsx_path: str) -> list[dict[str, Any]]:
    """Extract worksheet rows from Excel files with sheet and cell provenance."""
    try:
        import openpyxl  # type: ignore
    except ImportError:
        return []

    path = Path(xlsx_path)
    if not path.exists():
        return []

    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    extracted: list[dict[str, Any]] = []
    try:
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
                values = [cell for cell in row]
                if any(v is not None and str(v).strip() != "" for v in values):
                    extracted.append(
                        {
                            "doc": path.name,
                            "sheet": sheet_name,
                            "row": row_idx,
                            "ref": f"{sheet_name}!A{row_idx}",
                            "values": values,
                        }
                    )
    finally:
        wb.close()
    return extracted

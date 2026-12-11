from pathlib import Path
from typing import Any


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

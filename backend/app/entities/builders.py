import re
from typing import Any

from app.entities.models import BOQItem, ChainageSegment, Structure
from app.normalize.chainage import parse_chainage_to_metres
from app.normalize.names import normalize_structure_type
from app.normalize.units import normalize_unit, parse_indian_number

# Header synonym maps for detecting table schemas and column indices.
BOQ_SYNONYMS: dict[str, set[str]] = {
    "code": {"item", "item no", "item code", "code", "boq code", "sl no", "sr no", "sl"},
    "description": {"description", "item description", "particulars", "work item", "description of work"},
    "unit": {"unit", "uom", "units"},
    "qty": {"qty", "quantity", "est qty", "estimated qty"},
    "rate": {"rate", "unit rate", "rate (rs)", "rate inr"},
    "amount": {"amount", "total", "total amount", "amount (rs)", "cost"},
}

STRUCTURE_SYNONYMS: dict[str, set[str]] = {
    "structure_id": {"id", "structure id", "str id", "bridge no", "sl no", "sr no", "code"},
    "structure_type": {"type", "structure type", "category", "structure", "type of structure"},
    "chainage": {"chainage", "proposed chainage", "location", "ch", "km", "chainage (km)"},
    "span_arrangement": {"span", "spans", "span arrangement", "span config"},
    "width_m": {"width", "width (m)", "deck width", "overall width"},
    "vertical_clearance_m": {"vertical clearance", "clearance", "vc", "vertical clearance (m)"},
}

SEGMENT_SYNONYMS: dict[str, set[str]] = {
    "segment_id": {"segment", "segment id", "package", "stretch", "id", "sl no", "sr no"},
    "start": {"start", "from", "from km", "from chainage", "start chainage", "start km", "ch from"},
    "end": {"end", "to", "to km", "to chainage", "end chainage", "end km", "ch to"},
    "stated_length_m": {"length", "stated length", "length (m)", "length (km)", "len"},
}

_CHAINAGE_RANGE_RE = re.compile(
    r"(?P<seg>(?:seg(?:ment)?|pkg|package|stretch)[-\s]*[A-Za-z0-9]+)?"
    r"[^\d]{0,30}?"
    r"(?P<start>(?:km\s*)?\d+\s*[+/]\s*\d+(?:\.\d+)?)"
    r"\s*(?:to|[-–—])\s*"
    r"(?P<end>(?:km\s*)?\d+\s*[+/]\s*\d+(?:\.\d+)?)",
    re.IGNORECASE,
)


def _norm_header(value: Any) -> str:
    text = str(value or "").strip().lower()
    text = re.sub(r"[.:()/_-]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _match_header_row(row: list[Any], synonyms: dict[str, set[str]]) -> dict[str, int]:
    mapping: dict[str, int] = {}
    for col_idx, cell in enumerate(row):
        norm = _norm_header(cell)
        if not norm:
            continue
        for field, aliases in synonyms.items():
            if field in mapping:
                continue
            if norm in aliases or any(alias in norm for alias in aliases if len(alias) >= 4):
                mapping[field] = col_idx
                break
    return mapping


def detect_table_schema(rows: list[list[Any]]) -> tuple[str | None, int, dict[str, int]]:
    """Detect whether a table is boq, structure, or segment using header synonym maps."""
    for row_idx, row in enumerate(rows[:5]):
        boq_map = _match_header_row(row, BOQ_SYNONYMS)
        if {"description", "qty", "rate", "amount"}.issubset(boq_map.keys()):
            return "boq", row_idx, boq_map

        struct_map = _match_header_row(row, STRUCTURE_SYNONYMS)
        if {"structure_type", "chainage"}.issubset(struct_map.keys()):
            return "structure", row_idx, struct_map

        seg_map = _match_header_row(row, SEGMENT_SYNONYMS)
        if {"start", "end"}.issubset(seg_map.keys()):
            return "segment", row_idx, seg_map

    return None, -1, {}


def _cell(row: list[Any], col_map: dict[str, int], field: str, fallback_idx: int | None = None) -> Any:
    idx = col_map.get(field, fallback_idx)
    if idx is None or idx >= len(row):
        return None
    return row[idx]


def build_boq_items_from_rows(
    rows: list[dict[str, Any]],
    col_map: dict[str, int] | None = None,
) -> list[BOQItem]:
    """Convert raw extracted table/Excel rows into normalized BOQItem entities."""
    items: list[BOQItem] = []
    for entry in rows:
        vals = entry.get("values") or entry.get("rows") or []
        if col_map:
            code_val = _cell(vals, col_map, "code", 0)
            desc_val = _cell(vals, col_map, "description")
            unit_val = _cell(vals, col_map, "unit")
            qty_val = _cell(vals, col_map, "qty")
            rate_val = _cell(vals, col_map, "rate")
            amount_val = _cell(vals, col_map, "amount")
        else:
            if len(vals) < 6:
                continue
            code_val, desc_val, unit_val, qty_val, rate_val, amount_val = vals[:6]

        try:
            code = str(code_val).strip()
            desc = str(desc_val).strip()
            unit = normalize_unit(str(unit_val))
            qty = parse_indian_number(str(qty_val))
            rate = parse_indian_number(str(rate_val))
            amount = parse_indian_number(str(amount_val))
        except (ValueError, TypeError):
            continue
        if not code or not desc or code.lower() in {"item", "code", "sl", "sl.no", "item no"}:
            continue
        items.append(
            BOQItem(
                code=code,
                description=desc,
                unit=unit,
                qty=qty,
                rate=rate,
                amount=amount,
                doc=str(entry.get("doc", "BOQ.xlsx")),
                page=int(entry.get("page", entry.get("row", 1))),
                ref=str(entry.get("ref", f"row {entry.get('row', 1)}")),
                bbox=entry.get("bbox"),
            )
        )
    return items


def build_structures_from_rows(
    rows: list[dict[str, Any]],
    col_map: dict[str, int] | None = None,
) -> list[Structure]:
    """Convert raw schedule rows into normalized Structure entities."""
    structures: list[Structure] = []
    for idx, entry in enumerate(rows, start=1):
        vals = entry.get("values") or []
        if col_map:
            st_id_val = _cell(vals, col_map, "structure_id")
            st_type_val = _cell(vals, col_map, "structure_type")
            ch_val = _cell(vals, col_map, "chainage")
            span_val = _cell(vals, col_map, "span_arrangement")
            width_val = _cell(vals, col_map, "width_m")
            vc_val = _cell(vals, col_map, "vertical_clearance_m")
        else:
            if len(vals) < 3:
                continue
            st_id_val, st_type_val, ch_val = vals[0], vals[1], vals[2]
            span_val = vals[3] if len(vals) > 3 else None
            width_val = vals[4] if len(vals) > 4 else None
            vc_val = vals[5] if len(vals) > 5 else None

        try:
            st_id = str(st_id_val).strip() if st_id_val is not None and str(st_id_val).strip() else f"STR-{idx:03d}"
            st_type = normalize_structure_type(str(st_type_val))
            ch_m = parse_chainage_to_metres(str(ch_val))
            span = str(span_val).strip() if span_val is not None and str(span_val).strip() else None
            width = parse_indian_number(str(width_val)) if width_val is not None and str(width_val).strip() else None
            vc = parse_indian_number(str(vc_val)) if vc_val is not None and str(vc_val).strip() else None
        except (ValueError, TypeError):
            continue
        structures.append(
            Structure(
                structure_id=st_id,
                structure_type=st_type,
                chainage_m=ch_m,
                span_arrangement=span,
                width_m=width,
                vertical_clearance_m=vc,
                doc=str(entry.get("doc", "TechSchedule.pdf")),
                page=int(entry.get("page", 1)),
                ref=str(entry.get("ref", f"row {idx}")),
                bbox=entry.get("bbox"),
            )
        )
    return structures


def build_segments_from_rows(
    rows: list[dict[str, Any]],
    col_map: dict[str, int] | None = None,
) -> list[ChainageSegment]:
    """Convert raw chainage table rows into ChainageSegment entities."""
    segments: list[ChainageSegment] = []
    for idx, entry in enumerate(rows, start=1):
        vals = entry.get("values") or []
        if col_map:
            seg_id_val = _cell(vals, col_map, "segment_id")
            start_val = _cell(vals, col_map, "start")
            end_val = _cell(vals, col_map, "end")
            stated_val = _cell(vals, col_map, "stated_length_m")
        else:
            if len(vals) < 3:
                continue
            seg_id_val, start_val, end_val = vals[0], vals[1], vals[2]
            stated_val = vals[3] if len(vals) > 3 else None

        try:
            seg_id = str(seg_id_val).strip() if seg_id_val is not None and str(seg_id_val).strip() else f"SEG-{idx:03d}"
            start_m = parse_chainage_to_metres(str(start_val))
            end_m = parse_chainage_to_metres(str(end_val))
            stated = parse_indian_number(str(stated_val)) if stated_val is not None and str(stated_val).strip() else None
        except (ValueError, TypeError):
            continue
        segments.append(
            ChainageSegment(
                segment_id=seg_id,
                start_m=start_m,
                end_m=end_m,
                stated_length_m=stated,
                doc=str(entry.get("doc", "MainReport.pdf")),
                page=int(entry.get("page", 1)),
                ref=str(entry.get("ref", seg_id)),
                bbox=entry.get("bbox"),
            )
        )
    return segments


def build_entities_from_table(table: dict[str, Any]) -> tuple[str | None, list[Any]]:
    """Build normalized entities from a pdfplumber table record with row-level provenance."""
    rows = table.get("rows") or []
    if not rows:
        return None, []
    kind, header_idx, col_map = detect_table_schema(rows)
    if not kind:
        return None, []

    row_bboxes = table.get("row_bboxes") or []
    table_bbox = table.get("bbox")
    table_index = table.get("table_index", 1)
    doc = table.get("doc", "document.pdf")
    page = int(table.get("page", 1))

    data_entries: list[dict[str, Any]] = []
    for data_idx in range(header_idx + 1, len(rows)):
        row_bbox = row_bboxes[data_idx] if data_idx < len(row_bboxes) and row_bboxes[data_idx] else table_bbox
        data_entries.append(
            {
                "doc": doc,
                "page": page,
                "ref": f"Table {table_index}, row {data_idx + 1}",
                "bbox": row_bbox,
                "values": rows[data_idx],
            }
        )

    if kind == "boq":
        return kind, build_boq_items_from_rows(data_entries, col_map=col_map)
    if kind == "structure":
        return kind, build_structures_from_rows(data_entries, col_map=col_map)
    if kind == "segment":
        return kind, build_segments_from_rows(data_entries, col_map=col_map)
    return None, []


def extract_chainage_segments_from_blocks(blocks: list[Any]) -> list[ChainageSegment]:
    """Regex fallback: extract chainage ranges from PyMuPDF TextBlock objects with bbox provenance."""
    segments: list[ChainageSegment] = []
    idx = 1
    for block in blocks:
        text = getattr(block, "text", "")
        if not text:
            continue
        for match in _CHAINAGE_RANGE_RE.finditer(text):
            try:
                start_m = parse_chainage_to_metres(match.group("start"))
                end_m = parse_chainage_to_metres(match.group("end"))
            except ValueError:
                continue
            seg_id = (match.group("seg") or f"SEG-TXT-{idx:03d}").strip()
            segments.append(
                ChainageSegment(
                    segment_id=seg_id,
                    start_m=start_m,
                    end_m=end_m,
                    doc=str(getattr(block, "doc", "MainReport.pdf")),
                    page=int(getattr(block, "page", 1)),
                    ref="Text block chainage fallback",
                    bbox=list(getattr(block, "bbox", [])) or None,
                )
            )
            idx += 1
    return segments

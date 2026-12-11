from typing import Any

from app.entities.models import BOQItem, ChainageSegment, Structure
from app.normalize.chainage import parse_chainage_to_metres
from app.normalize.names import normalize_structure_type
from app.normalize.units import normalize_unit, parse_indian_number


def build_boq_items_from_rows(rows: list[dict[str, Any]]) -> list[BOQItem]:
    """Convert raw extracted table/Excel rows into normalized BOQItem entities."""
    items: list[BOQItem] = []
    for entry in rows:
        vals = entry.get("values") or entry.get("rows") or []
        if len(vals) < 6:
            continue
        try:
            code = str(vals[0]).strip()
            desc = str(vals[1]).strip()
            unit = normalize_unit(str(vals[2]))
            qty = parse_indian_number(str(vals[3]))
            rate = parse_indian_number(str(vals[4]))
            amount = parse_indian_number(str(vals[5]))
        except (ValueError, TypeError):
            continue
        if not code or not desc or code.lower() in {"item", "code", "sl", "sl.no"}:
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


def build_structures_from_rows(rows: list[dict[str, Any]]) -> list[Structure]:
    """Convert raw schedule rows into normalized Structure entities."""
    structures: list[Structure] = []
    for idx, entry in enumerate(rows, start=1):
        vals = entry.get("values") or []
        if len(vals) < 3:
            continue
        try:
            st_id = str(vals[0]).strip() or f"STR-{idx:03d}"
            st_type = normalize_structure_type(str(vals[1]))
            ch_m = parse_chainage_to_metres(str(vals[2]))
            span = str(vals[3]).strip() if len(vals) > 3 and vals[3] is not None else None
            width = float(vals[4]) if len(vals) > 4 and vals[4] is not None else None
        except (ValueError, TypeError):
            continue
        structures.append(
            Structure(
                structure_id=st_id,
                structure_type=st_type,
                chainage_m=ch_m,
                span_arrangement=span,
                width_m=width,
                doc=str(entry.get("doc", "TechSchedule.pdf")),
                page=int(entry.get("page", 1)),
                ref=str(entry.get("ref", f"row {idx}")),
                bbox=entry.get("bbox"),
            )
        )
    return structures


def build_segments_from_rows(rows: list[dict[str, Any]]) -> list[ChainageSegment]:
    """Convert raw chainage table rows into ChainageSegment entities."""
    segments: list[ChainageSegment] = []
    for idx, entry in enumerate(rows, start=1):
        vals = entry.get("values") or []
        if len(vals) < 3:
            continue
        try:
            seg_id = str(vals[0]).strip() or f"SEG-{idx:03d}"
            start_m = parse_chainage_to_metres(str(vals[1]))
            end_m = parse_chainage_to_metres(str(vals[2]))
            stated = float(vals[3]) if len(vals) > 3 and vals[3] is not None else None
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

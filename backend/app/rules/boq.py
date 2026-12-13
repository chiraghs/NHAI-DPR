import collections
import re
from difflib import SequenceMatcher
from typing import Any

from openpyxl.utils import column_index_from_string, get_column_letter

from app.core.config import settings
from app.entities.models import BOQItem
from app.observations.models import EvidenceItem, Observation

try:
    from rapidfuzz import fuzz
except ImportError:
    fuzz = None  # type: ignore

_CELL_REF_RE = re.compile(r"(?:'[^']+'!|[A-Za-z0-9_]+!)?(\$?)([A-Z]{1,3})(\$?)(\d+)")


def _similarity_score(a: str, b: str) -> float:
    if fuzz is not None:
        return float(fuzz.token_sort_ratio(a, b))
    return SequenceMatcher(None, sorted(a.split()), sorted(b.split())).ratio() * 100.0


def formula_to_r1c1(formula: str, base_row: int, base_col: int) -> str:
    """Convert an A1-style Excel formula to a relative R1C1-style signature."""
    if not isinstance(formula, str) or not formula.startswith("="):
        return "CONST"

    normalized = formula.lstrip("=+").strip()

    def _repl(match: re.Match[str]) -> str:
        prefix = match.group(0)
        sheet_part = ""
        if "!" in prefix:
            sheet_part = prefix.split("!")[0] + "!"
        abs_col, col_str, abs_row, row_str = match.group(1), match.group(2), match.group(3), match.group(4)
        col_idx = column_index_from_string(col_str)
        row_idx = int(row_str)
        r_part = f"R{row_idx}" if abs_row else f"R[{row_idx - base_row}]"
        c_part = f"C{col_idx}" if abs_col else f"C[{col_idx - base_col}]"
        return f"{sheet_part}{r_part}{c_part}"

    return _CELL_REF_RE.sub(_repl, normalized)


def check_boq_items(
    items: list[BOQItem],
    amount_tolerance: float | None = None,
    duplicate_threshold: float | None = None,
) -> list[Observation]:
    """Check BOQ arithmetic (qty * rate == amount) and near-duplicate descriptions."""
    tol = settings.BOQ_AMOUNT_TOLERANCE if amount_tolerance is None else amount_tolerance
    dup_thresh = settings.BOQ_DUPLICATE_THRESHOLD if duplicate_threshold is None else duplicate_threshold
    observations: list[Observation] = []
    obs_idx = 1

    for item in items:
        expected = item.qty * item.rate
        if abs(expected - item.amount) > tol:
            observations.append(
                Observation(
                    id=f"OBS-XL001-{obs_idx:03d}",
                    category="BOQ & Estimate",
                    severity="Major",
                    title="BOQ line-item arithmetic mismatch",
                    finding=(
                        f"XL-001: Item {item.code}: {item.qty} × {item.rate:.2f} = {expected:,.2f}, "
                        f"but stated amount is {item.amount:,.2f}."
                    ),
                    evidence=[
                        EvidenceItem(
                            doc=item.doc,
                            page=item.page,
                            ref=item.ref or item.code,
                            value=f"qty={item.qty}, rate={item.rate}, amount={item.amount}",
                            bbox=item.bbox,
                        )
                    ],
                    requirement="MoRTH / NHAI BOQ Arithmetic Check (XL-001)",
                    suggested_action="Recalculate line-item amount and update BOQ subtotal.",
                )
            )
            obs_idx += 1

    for i, first in enumerate(items):
        for second in items[i + 1 :]:
            score = _similarity_score(first.description.lower(), second.description.lower())
            if score >= dup_thresh and first.unit == second.unit:
                observations.append(
                    Observation(
                        id=f"OBS-BOQ-{obs_idx:03d}",
                        category="BOQ & Estimate",
                        severity="Minor",
                        title="Potential duplicate BOQ item",
                        finding=(
                            f"Items {first.code} and {second.code} have {score:.0f}% description "
                            f"similarity with matching unit ({first.unit})."
                        ),
                        evidence=[
                            EvidenceItem(doc=first.doc, page=first.page, ref=first.ref or first.code, value=first.description, bbox=first.bbox),
                            EvidenceItem(doc=second.doc, page=second.page, ref=second.ref or second.code, value=second.description, bbox=second.bbox),
                        ],
                        requirement="NHAI BOQ Non-Duplication Check",
                        suggested_action="Confirm whether items belong to distinct packages or merge duplicates.",
                        confidence=round(score / 100.0, 2),
                    )
                )
                obs_idx += 1

    return observations


def _to_float(value: Any) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    if isinstance(value, str):
        cleaned = value.strip().replace(",", "")
        if not cleaned or cleaned.startswith("="):
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None
    return None


def _find_col(headers: list[str], terms: tuple[str, ...]) -> int | None:
    for idx, h in enumerate(headers):
        low = h.lower().strip()
        if any(t in low for t in terms):
            return idx
    return None


def check_excel_sheet_rules(sheet_data: dict[str, Any]) -> list[Observation]:
    """Run XL-001 through XL-006 on a routed Excel sheet dict from extract_workbook_structured."""
    doc = sheet_data["doc"]
    sheet = sheet_data["sheet"]
    kind = sheet_data["kind"]
    headers: list[str] = sheet_data["headers"]
    header_pos: int = sheet_data["header_pos"]
    f_rows: list[list[Any]] = sheet_data["formula_rows"]
    v_rows: list[list[Any]] = sheet_data["value_rows"]
    row_nums: list[int] = sheet_data["row_numbers"]

    observations: list[Observation] = []
    idx = 1

    # XL-005: Formulas missing cached values
    for pos in range(header_pos + 1, len(f_rows)):
        r_num = row_nums[pos]
        fr, vr = f_rows[pos], v_rows[pos]
        for c_idx, fc in enumerate(fr):
            vc = vr[c_idx] if c_idx < len(vr) else None
            if isinstance(fc, str) and fc.startswith("=") and vc is None:
                cell_ref = f"{sheet}!{get_column_letter(c_idx + 1)}{r_num}"
                observations.append(
                    Observation(
                        id=f"OBS-XL005-{idx:03d}",
                        category="Excel Audit",
                        severity="Minor",
                        title="Formula missing cached value",
                        finding=f"XL-005: Cell {cell_ref} contains a formula with no cached value.",
                        evidence=[EvidenceItem(doc=doc, page=1, ref=cell_ref, value=fc[:80])],
                        requirement="Workbook Calculation Integrity (XL-005)",
                        suggested_action="Recalculate and re-save workbook before appraisal.",
                    )
                )
                idx += 1

    # XL-003: R1C1-style dominant formula pattern deviation per column
    if kind in {"abstract", "measurement", "recap"}:
        max_cols = max((len(r) for r in f_rows[header_pos + 1 :]), default=0)
        for c_idx in range(max_cols):
            col_entries: list[tuple[int, str, str, Any]] = []
            for pos in range(header_pos + 1, len(f_rows)):
                fr = f_rows[pos]
                vr = v_rows[pos]
                if c_idx >= len(fr):
                    continue
                fc = fr[c_idx]
                vc = vr[c_idx] if c_idx < len(vr) else None
                if isinstance(fc, str) and fc.startswith("="):
                    sig = formula_to_r1c1(fc, row_nums[pos], c_idx + 1)
                    col_entries.append((row_nums[pos], sig, fc, vc))
                elif isinstance(fc, (int, float)) and not isinstance(fc, bool):
                    col_entries.append((row_nums[pos], "CONST", str(fc), vc))

            formula_sigs = [e[1] for e in col_entries if e[1] != "CONST"]
            if len(formula_sigs) < 3:
                continue
            dominant, dom_count = collections.Counter(formula_sigs).most_common(1)[0]
            if dom_count / max(len(col_entries), 1) < settings.FORMULA_DOMINANCE_MIN_RATIO:
                continue

            col_letter = get_column_letter(c_idx + 1)
            for r_num, sig, raw_fc, _vc in col_entries:
                if sig != dominant:
                    cell_ref = f"{sheet}!{col_letter}{r_num}"
                    kind_label = "hardcoded constant" if sig == "CONST" else f"formula pattern '{sig}'"
                    observations.append(
                        Observation(
                            id=f"OBS-XL003-{idx:03d}",
                            category="Excel Audit",
                            severity="Major",
                            title="Formula pattern inconsistency",
                            finding=(
                                f"XL-003: Cell {cell_ref} uses {kind_label}, deviating from "
                                f"dominant column pattern '{dominant}'."
                            ),
                            evidence=[EvidenceItem(doc=doc, page=1, ref=cell_ref, value=raw_fc[:80])],
                            requirement="Spreadsheet Formula Consistency (XL-003)",
                            suggested_action="Verify whether hardcoded override or altered formula is intentional.",
                        )
                    )
                    idx += 1

    # XL-001: Abstract sheet Qty * Rate == Amount
    if kind == "abstract":
        qty_c = _find_col(headers, ("quantity", "qty"))
        rate_c = _find_col(headers, ("rate",))
        amt_c = _find_col(headers, ("amount",))
        if qty_c is not None and rate_c is not None and amt_c is not None:
            for pos in range(header_pos + 1, len(v_rows)):
                vr = v_rows[pos]
                if max(qty_c, rate_c, amt_c) >= len(vr):
                    continue
                qty = _to_float(vr[qty_c])
                rate = _to_float(vr[rate_c])
                amt = _to_float(vr[amt_c])
                if qty is None or rate is None or amt is None:
                    continue
                expected = qty * rate
                if abs(expected - amt) > settings.BOQ_AMOUNT_TOLERANCE:
                    r_num = row_nums[pos]
                    cell_ref = f"{sheet}!{get_column_letter(amt_c + 1)}{r_num}"
                    observations.append(
                        Observation(
                            id=f"OBS-XL001-{idx:03d}",
                            category="BOQ & Estimate",
                            severity="Major",
                            title="BOQ line-item arithmetic mismatch",
                            finding=(
                                f"XL-001: {cell_ref} shows {amt:,.2f}, expected {qty} × {rate:.2f} = {expected:,.2f}."
                            ),
                            evidence=[
                                EvidenceItem(
                                    doc=doc,
                                    page=1,
                                    ref=cell_ref,
                                    value=f"qty={qty}, rate={rate}, amount={amt}",
                                )
                            ],
                            requirement="MoRTH / NHAI BOQ Arithmetic Check (XL-001)",
                            suggested_action="Reconcile formula or rate/quantity input.",
                        )
                    )
                    idx += 1

    # XL-002: Measurement sheet Nos * L * W * D == Quantity
    if kind == "measurement":
        nos_c = _find_col(headers, ("nos",))
        len_c = _find_col(headers, ("length",))
        wid_c = _find_col(headers, ("width",))
        dep_c = _find_col(headers, ("depth",))
        qty_c = _find_col(headers, ("quantity", "qty"))
        if nos_c is not None and len_c is not None and wid_c is not None and dep_c is not None and qty_c is not None:
            for pos in range(header_pos + 1, len(v_rows)):
                vr = v_rows[pos]
                if max(nos_c, len_c, wid_c, dep_c, qty_c) >= len(vr):
                    continue
                dims = [_to_float(vr[c]) for c in (nos_c, len_c, wid_c, dep_c)]
                qty = _to_float(vr[qty_c])
                if qty is None or any(d is None for d in dims):
                    continue
                expected = dims[0] * dims[1] * dims[2] * dims[3]  # type: ignore[operator]
                if abs(expected - qty) > settings.BOQ_AMOUNT_TOLERANCE:
                    r_num = row_nums[pos]
                    cell_ref = f"{sheet}!{get_column_letter(qty_c + 1)}{r_num}"
                    observations.append(
                        Observation(
                            id=f"OBS-XL002-{idx:03d}",
                            category="BOQ & Estimate",
                            severity="Major",
                            title="Measurement quantity product mismatch",
                            finding=f"XL-002: {cell_ref} states {qty:,.2f}, expected product {expected:,.2f}.",
                            evidence=[EvidenceItem(doc=doc, page=1, ref=cell_ref, value=f"qty={qty}, expected={expected:.2f}")],
                            requirement="Measurement Sheet Arithmetic Check (XL-002)",
                            suggested_action="Verify Nos × L × W × D formula.",
                        )
                    )
                    idx += 1

    # XL-004 (RECAP subtotal recomputation) & XL-006 (Rs. vs Rs. Cr.)
    if kind == "recap":
        desc_c = _find_col(headers, ("description",))
        amt_rs_c = _find_col(headers, ("amount (rs.)", "amount(rs"))
        if amt_rs_c is None:
            amt_rs_c = _find_col(headers, ("amount",))
        amt_cr_c = _find_col(headers, ("cr",))

        if amt_rs_c is not None:
            component_sum = 0.0
            component_count = 0
            for pos in range(header_pos + 1, len(v_rows)):
                vr = v_rows[pos]
                r_num = row_nums[pos]
                label = str(vr[desc_c]).strip().lower() if desc_c is not None and desc_c < len(vr) and vr[desc_c] is not None else ""
                amt_rs = _to_float(vr[amt_rs_c]) if amt_rs_c < len(vr) else None

                # XL-006: Rs. to Rs. Cr. check
                if amt_rs is not None and amt_cr_c is not None and amt_cr_c < len(vr):
                    amt_cr = _to_float(vr[amt_cr_c])
                    if amt_cr is not None and abs((amt_rs / 1e7) - amt_cr) > max(settings.RECAP_SUBTOTAL_TOLERANCE / 1e7, 1e-4):
                        cell_ref = f"{sheet}!{get_column_letter(amt_cr_c + 1)}{r_num}"
                        observations.append(
                            Observation(
                                id=f"OBS-XL006-{idx:03d}",
                                category="BOQ & Estimate",
                                severity="Minor",
                                title="RECAP Crore conversion mismatch",
                                finding=f"XL-006: {cell_ref} shows {amt_cr:.4f} Cr vs {amt_rs / 1e7:.4f} Cr from Rs. column.",
                                evidence=[EvidenceItem(doc=doc, page=1, ref=cell_ref, value=f"rs={amt_rs}, cr={amt_cr}")],
                                requirement="RECAP Unit Conversion Check (XL-006)",
                                suggested_action="Ensure Rs. Cr. column equals Amount(Rs.) / 10^7.",
                            )
                        )
                        idx += 1

                if "total" in label and amt_rs is not None and component_count > 0:
                    if abs(component_sum - amt_rs) > settings.RECAP_SUBTOTAL_TOLERANCE:
                        cell_ref = f"{sheet}!{get_column_letter(amt_rs_c + 1)}{r_num}"
                        observations.append(
                            Observation(
                                id=f"OBS-XL004-{idx:03d}",
                                category="BOQ & Estimate",
                                severity="Critical",
                                title="RECAP subtotal mismatch",
                                finding=(
                                    f"XL-004: {cell_ref} states total {amt_rs:,.2f}, "
                                    f"but component rows sum to {component_sum:,.2f}."
                                ),
                                evidence=[
                                    EvidenceItem(
                                        doc=doc,
                                        page=1,
                                        ref=cell_ref,
                                        value=f"stated={amt_rs}, recomputed={component_sum}",
                                    )
                                ],
                                requirement="RECAP Subtotal Reconciliation (XL-004)",
                                suggested_action="Verify SUM range and included component sheets.",
                            )
                        )
                        idx += 1
                    component_sum = 0.0
                    component_count = 0
                elif amt_rs is not None:
                    component_sum += amt_rs
                    component_count += 1

    return observations

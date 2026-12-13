import math
import re
from typing import Any

from openpyxl.utils import get_column_letter

from app.core.config import settings
from app.entities.models import DesignParam, Structure
from app.normalize.chainage import format_chainage, parse_chainage_to_metres
from app.observations.builder import lookup_requirement
from app.observations.models import EvidenceItem, Observation
from app.observations.severity import compute_severity

_FLOAT_RE = re.compile(r"[-+]?\d+(?:\.\d+)?")


def _parse_metric(value: Any) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    if value is None:
        return None
    text = str(value).strip().replace(",", "")
    if m := _FLOAT_RE.search(text):
        return float(m.group(0))
    return None


def _col_idx(headers: list[str], terms: tuple[str, ...]) -> int | None:
    for i, h in enumerate(headers):
        low = h.lower().strip()
        if any(t in low for t in terms):
            return i
    return None


def check_curve_sheet_rules(sheet_data: dict[str, Any]) -> list[Observation]:
    """Implement CV-001 (curve/tangent arithmetic) and CV-002 (chainage continuity) on HCR sheets.

    No IRC radius-vs-design-speed checks are added here until clauses.yaml has verified values.
    """
    doc = sheet_data["doc"]
    sheet = sheet_data["sheet"]
    headers: list[str] = sheet_data["headers"]
    header_pos: int = sheet_data["header_pos"]
    v_rows: list[list[Any]] = sheet_data["value_rows"]
    row_nums: list[int] = sheet_data["row_numbers"]

    r_col = _col_idx(headers, ("radius",))
    len_col = _col_idx(headers, ("length",))
    delta_col = _col_idx(headers, ("delta", "deflection", "angle"))
    tan_col = _col_idx(headers, ("tangent",))
    start_col = _col_idx(headers, ("start station", "start chainage", "from"))
    end_col = _col_idx(headers, ("end station", "end chainage", "to"))

    observations: list[Observation] = []
    curves: list[tuple[int, float, float, float | None, str]] = []
    idx = 1

    for pos in range(header_pos + 1, len(v_rows)):
        vr = v_rows[pos]
        r_num = row_nums[pos]
        radius = _parse_metric(vr[r_col]) if r_col is not None and r_col < len(vr) else None
        length = _parse_metric(vr[len_col]) if len_col is not None and len_col < len(vr) else None
        delta_deg = _parse_metric(vr[delta_col]) if delta_col is not None and delta_col < len(vr) else None
        tangent = _parse_metric(vr[tan_col]) if tan_col is not None and tan_col < len(vr) else None

        # CV-001: Curve length = pi*R*delta/180 and Tangent length = R*tan(delta/2)
        if radius is not None and radius > 0 and delta_deg is not None and delta_deg > 0:
            if length is not None:
                expected_len = math.pi * radius * delta_deg / 180.0
                if abs(expected_len - length) > settings.CURVE_LENGTH_TOLERANCE_M:
                    cell_ref = f"{sheet}!{get_column_letter(len_col + 1)}{r_num}"
                    observations.append(
                        Observation(
                            id=f"OBS-CV001-{idx:03d}",
                            category="Geometry",
                            severity="Major",
                            title="Curve length arithmetic mismatch",
                            finding=(
                                f"CV-001: {cell_ref} states L={length:.3f} m vs "
                                f"pi*R*delta/180 = {expected_len:.3f} m (R={radius:.3f}, delta={delta_deg:.4f}°)."
                            ),
                            evidence=[
                                EvidenceItem(
                                    doc=doc,
                                    page=1,
                                    ref=cell_ref,
                                    value=f"R={radius}, delta={delta_deg}, L={length}",
                                )
                            ],
                            requirement="Horizontal Curve Geometry Arithmetic (CV-001)",
                            suggested_action="Verify radius, deflection angle, and curve length in alignment software.",
                        )
                    )
                    idx += 1

            if tangent is not None:
                expected_tan = radius * math.tan(math.radians(delta_deg / 2.0))
                if abs(expected_tan - tangent) > settings.CURVE_TANGENT_TOLERANCE_M:
                    cell_ref = f"{sheet}!{get_column_letter(tan_col + 1)}{r_num}"
                    observations.append(
                        Observation(
                            id=f"OBS-CV001-{idx:03d}",
                            category="Geometry",
                            severity="Major",
                            title="Curve tangent length mismatch",
                            finding=(
                                f"CV-001: {cell_ref} states T={tangent:.3f} m vs "
                                f"R*tan(delta/2) = {expected_tan:.3f} m."
                            ),
                            evidence=[EvidenceItem(doc=doc, page=1, ref=cell_ref, value=f"R={radius}, delta={delta_deg}, T={tangent}")],
                            requirement="Horizontal Curve Geometry Arithmetic (CV-001)",
                            suggested_action="Verify tangent length calculation against curve deflection angle.",
                        )
                    )
                    idx += 1

        # Collect stations for CV-002
        if start_col is not None and end_col is not None and max(start_col, end_col) < len(vr):
            try:
                start_m = parse_chainage_to_metres(str(vr[start_col]).replace("m", "").strip())
                end_m = parse_chainage_to_metres(str(vr[end_col]).replace("m", "").strip())
                ref = f"{sheet}!{get_column_letter(start_col + 1)}{r_num}"
                curves.append((r_num, start_m, end_m, length, ref))
            except ValueError:
                pass

    # CV-002: start + length = end; ordered and non-overlapping
    for r_num, start_m, end_m, length, ref in curves:
        if length is not None and abs((start_m + length) - end_m) > settings.CHAINAGE_TOLERANCE_M:
            observations.append(
                Observation(
                    id=f"OBS-CV002-{idx:03d}",
                    category="Geometry",
                    severity="Major",
                    title="Curve station continuity mismatch",
                    finding=(
                        f"CV-002: {ref} start ({format_chainage(start_m)}) + length ({length:.2f} m) "
                        f"!= end ({format_chainage(end_m)})."
                    ),
                    evidence=[EvidenceItem(doc=doc, page=1, ref=ref, value=f"start={start_m}, length={length}, end={end_m}")],
                    requirement="Alignment Chainage Continuity (CV-002)",
                    suggested_action="Check station equation or curve length entry.",
                )
            )
            idx += 1

    for (r1, s1, e1, _l1, ref1), (r2, s2, e2, _l2, ref2) in zip(curves, curves[1:]):
        if s2 < e1 - settings.CHAINAGE_TOLERANCE_M:
            observations.append(
                Observation(
                    id=f"OBS-CV002-{idx:03d}",
                    category="Geometry",
                    severity="Critical",
                    title="Overlapping or out-of-order curve stations",
                    finding=(
                        f"CV-002: Curve at {ref2} starts at {format_chainage(s2)} "
                        f"before previous curve at {ref1} ends ({format_chainage(e1)})."
                    ),
                    evidence=[
                        EvidenceItem(doc=doc, page=1, ref=ref1, value=format_chainage(e1)),
                        EvidenceItem(doc=doc, page=1, ref=ref2, value=format_chainage(s2)),
                    ],
                    requirement="Alignment Chainage Continuity (CV-002)",
                    suggested_action="Verify curve ordering and eliminate overlap.",
                )
            )
            idx += 1

    return observations


def check_geometry_params(
    params: list[DesignParam],
    structures: list[Structure] | None = None,
    *,
    min_horizontal_radius_m: float = 400.0,
    max_ruling_gradient_pct: float = 3.3,
    min_vup_clearance_m: float = 5.5,
) -> list[Observation]:
    """Check design parameters and structure clearances (provisional thresholds pending clauses.yaml)."""
    observations: list[Observation] = []
    idx = 1

    for param in params:
        key = param.name.lower().strip()
        if key in {"minimum_horizontal_radius", "horizontal_radius"} and param.value < min_horizontal_radius_m:
            sev = compute_severity(
                "Major",
                deviation_ratio=(min_horizontal_radius_m - param.value) / min_horizontal_radius_m,
                safety_relevant=True,
            )
            observations.append(
                Observation(
                    id=f"OBS-GEO-{idx:03d}",
                    category="Geometry",
                    severity=sev,
                    title="Horizontal curve radius below design threshold",
                    finding=f"Horizontal radius {param.value} {param.unit} is below threshold {min_horizontal_radius_m} m.",
                    evidence=[
                        EvidenceItem(
                            doc=param.doc,
                            page=param.page,
                            ref=param.ref or param.name,
                            value=f"{param.value} {param.unit}",
                            bbox=param.bbox,
                        )
                    ],
                    requirement=lookup_requirement("GEO-001", "Clause reference pending verification"),
                    suggested_action="Increase curve radius or document speed-restricted transition.",
                )
            )
            idx += 1
        elif key in {"ruling_gradient", "gradient"} and param.value > max_ruling_gradient_pct:
            observations.append(
                Observation(
                    id=f"OBS-GEO-{idx:03d}",
                    category="Geometry",
                    severity="Major",
                    title="Gradient exceeds ruling limit",
                    finding=f"Gradient {param.value}% exceeds ruling limit {max_ruling_gradient_pct}%.",
                    evidence=[
                        EvidenceItem(
                            doc=param.doc,
                            page=param.page,
                            ref=param.ref or param.name,
                            value=f"{param.value}%",
                            bbox=param.bbox,
                        )
                    ],
                    requirement=lookup_requirement("GEO-002", "Clause reference pending verification"),
                    suggested_action="Flatten vertical profile or justify exceptional gradient.",
                )
            )
            idx += 1

    for st in structures or []:
        if (
            st.structure_type in {"Vehicular Underpass", "Light Vehicular Underpass"}
            and st.vertical_clearance_m is not None
            and st.vertical_clearance_m < min_vup_clearance_m
        ):
            observations.append(
                Observation(
                    id=f"OBS-STR-{idx:03d}",
                    category="Structures",
                    severity="Critical",
                    title="Underpass vertical clearance below minimum",
                    finding=(
                        f"{st.structure_type} ({st.structure_id}) at {format_chainage(st.chainage_m)} "
                        f"has vertical clearance {st.vertical_clearance_m} m (< {min_vup_clearance_m} m)."
                    ),
                    evidence=[
                        EvidenceItem(
                            doc=st.doc,
                            page=st.page,
                            ref=st.ref or st.structure_id,
                            value=f"{st.vertical_clearance_m} m",
                            bbox=st.bbox,
                        )
                    ],
                    requirement=lookup_requirement("STR-001", "Clause reference pending verification"),
                    suggested_action="Increase deck soffit elevation or depress cross-road profile.",
                )
            )
            idx += 1

    return observations

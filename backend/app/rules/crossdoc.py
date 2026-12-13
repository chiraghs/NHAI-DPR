from typing import Any

from app.core.config import settings
from app.entities.models import Structure
from app.normalize.chainage import format_chainage
from app.observations.models import EvidenceItem, Observation


def check_cross_document_consistency(
    schedule_structures: list[Structure] | None = None,
    drawing_structures: list[Structure] | None = None,
    *,
    chainage_tolerance_m: float = 25.0,
) -> list[Observation]:
    """Compare structures between Technical Schedule and GAD/drawings for mismatches."""
    if not schedule_structures or not drawing_structures:
        return []

    observations: list[Observation] = []
    idx = 1

    for sched in schedule_structures:
        candidates = [d for d in drawing_structures if d.structure_id == sched.structure_id]
        if not candidates:
            candidates = [
                d
                for d in drawing_structures
                if d.structure_type == sched.structure_type and abs(d.chainage_m - sched.chainage_m) <= 250.0
            ]

        if not candidates:
            observations.append(
                Observation(
                    id=f"OBS-XDOC-{idx:03d}",
                    category="Technical schedule",
                    severity="Major",
                    title="Structure missing in GAD drawings",
                    finding=(
                        f"{sched.structure_type} ({sched.structure_id}) at {format_chainage(sched.chainage_m)} "
                        f"is listed in {sched.doc} but missing from drawings."
                    ),
                    evidence=[
                        EvidenceItem(
                            doc=sched.doc,
                            page=sched.page,
                            ref=sched.ref or sched.structure_id,
                            value=format_chainage(sched.chainage_m),
                            bbox=sched.bbox,
                        )
                    ],
                    requirement="NHAI Schedule vs Drawing Completeness",
                    suggested_action="Provide corresponding GAD drawing or update technical schedule.",
                )
            )
            idx += 1
            continue

        gad = candidates[0]
        if abs(sched.chainage_m - gad.chainage_m) > chainage_tolerance_m:
            observations.append(
                Observation(
                    id=f"OBS-XDOC-{idx:03d}",
                    category="Technical schedule",
                    severity="Major",
                    title="Bridge chainage mismatch",
                    finding=(
                        f"Schedule lists {sched.structure_type} ({sched.structure_id}) at "
                        f"{format_chainage(sched.chainage_m)}; drawing shows {format_chainage(gad.chainage_m)}."
                    ),
                    evidence=[
                        EvidenceItem(
                            doc=sched.doc,
                            page=sched.page,
                            ref=sched.ref or sched.structure_id,
                            value=format_chainage(sched.chainage_m),
                            bbox=sched.bbox,
                        ),
                        EvidenceItem(
                            doc=gad.doc,
                            page=gad.page,
                            ref=gad.ref or gad.structure_id,
                            value=format_chainage(gad.chainage_m),
                            bbox=gad.bbox,
                        ),
                    ],
                    requirement="NHAI/IRC Schedule-to-GAD Reconciliation",
                    suggested_action="Reconcile with survey; correct the schedule or drawing.",
                    confidence=0.93,
                )
            )
            idx += 1

        if sched.span_arrangement and gad.span_arrangement and sched.span_arrangement != gad.span_arrangement:
            observations.append(
                Observation(
                    id=f"OBS-XDOC-{idx:03d}",
                    category="Technical schedule",
                    severity="Major",
                    title="Structure span arrangement mismatch",
                    finding=(
                        f"{sched.structure_id}: schedule states span '{sched.span_arrangement}' "
                        f"while drawing states '{gad.span_arrangement}'."
                    ),
                    evidence=[
                        EvidenceItem(doc=sched.doc, page=sched.page, ref=sched.ref, value=sched.span_arrangement, bbox=sched.bbox),
                        EvidenceItem(doc=gad.doc, page=gad.page, ref=gad.ref, value=gad.span_arrangement, bbox=gad.bbox),
                    ],
                    requirement="NHAI/IRC Structure Span Consistency",
                    suggested_action="Align hydraulic/structural span arrangement across schedule and GAD.",
                )
            )
            idx += 1

    return observations


def check_tcs_crossdoc(
    excel_rows: list[dict[str, Any]],
    pdf_rows: list[dict[str, Any]],
) -> list[Observation]:
    """XD-001: Compare TCS Schedule rows (start_m, length_m, tcs_no) between Excel and PDF."""
    observations: list[Observation] = []
    matched_pdf: set[int] = set()
    idx = 1

    ch_tol = settings.TCS_CHAINAGE_TOLERANCE_M
    len_tol = settings.TCS_LENGTH_TOLERANCE_M

    for xl in excel_rows:
        best_i = None
        best_dist = float("inf")
        for i, pr in enumerate(pdf_rows):
            dist = abs(float(xl["start_m"]) - float(pr["start_m"]))
            if dist <= ch_tol and dist < best_dist:
                best_dist = dist
                best_i = i

        if best_i is None:
            observations.append(
                Observation(
                    id=f"OBS-XD001-{idx:03d}",
                    category="Cross-Document",
                    severity="Major",
                    title="TCS row missing in PDF schedule",
                    finding=f"XD-001: Excel TCS {xl['tcs_no']} at {format_chainage(xl['start_m'])} has no match in PDF.",
                    evidence=[
                        EvidenceItem(doc=xl["doc"], page=1, ref=xl.get("ref"), value=f"{format_chainage(xl['start_m'])} ({xl['tcs_no']})")
                    ],
                    requirement="TCS Schedule Cross-Document Check (XD-001)",
                    suggested_action="Reconcile Excel TCS Schedule with PDF Technical Schedule.",
                )
            )
            idx += 1
            continue

        matched_pdf.add(best_i)
        pr = pdf_rows[best_i]
        mismatches: list[str] = []
        if str(xl["tcs_no"]).strip().upper() != str(pr["tcs_no"]).strip().upper():
            mismatches.append(f"TCS No. ({xl['tcs_no']} vs {pr['tcs_no']})")
        if abs(float(xl["length_m"]) - float(pr["length_m"])) > len_tol:
            mismatches.append(f"length ({xl['length_m']}m vs {pr['length_m']}m)")

        if mismatches:
            observations.append(
                Observation(
                    id=f"OBS-XD001-{idx:03d}",
                    category="Cross-Document",
                    severity="Major",
                    title="TCS schedule mismatch (Excel vs PDF)",
                    finding=f"XD-001 at {format_chainage(xl['start_m'])}: {', '.join(mismatches)}.",
                    evidence=[
                        EvidenceItem(doc=xl["doc"], page=1, ref=xl.get("ref"), value=f"{xl['tcs_no']}, {xl['length_m']}m"),
                        EvidenceItem(doc=pr["doc"], page=int(pr.get("page", 1)), ref=pr.get("ref"), value=f"{pr['tcs_no']}, {pr['length_m']}m", bbox=pr.get("bbox")),
                    ],
                    requirement="TCS Schedule Cross-Document Check (XD-001)",
                    suggested_action="Align TCS No., chainage, and length across Excel and PDF schedules.",
                )
            )
            idx += 1

    for i, pr in enumerate(pdf_rows):
        if i not in matched_pdf:
            observations.append(
                Observation(
                    id=f"OBS-XD001-{idx:03d}",
                    category="Cross-Document",
                    severity="Major",
                    title="TCS row missing in Excel schedule",
                    finding=f"XD-001: PDF TCS {pr['tcs_no']} at {format_chainage(pr['start_m'])} has no match in Excel.",
                    evidence=[
                        EvidenceItem(doc=pr["doc"], page=int(pr.get("page", 1)), ref=pr.get("ref"), value=f"{format_chainage(pr['start_m'])} ({pr['tcs_no']})", bbox=pr.get("bbox"))
                    ],
                    requirement="TCS Schedule Cross-Document Check (XD-001)",
                    suggested_action="Reconcile PDF TCS Schedule with Excel Cost Estimate workbook.",
                )
            )
            idx += 1

    return observations


def check_alignment_length(
    kmz_length_m: float,
    kmz_doc: str,
    placemark_name: str,
    stated_length_m: float,
    stated_doc: str,
    stated_page: int = 1,
    stated_bbox: list[float] | None = None,
) -> list[Observation]:
    """AL-001: Compare KMZ alignment LineString length vs stated project length."""
    if stated_length_m <= 0:
        return []
    diff_pct = abs(kmz_length_m - stated_length_m) / stated_length_m * 100.0
    if diff_pct <= settings.ALIGNMENT_LENGTH_TOLERANCE_PCT:
        return []

    severity = "Minor" if diff_pct > (settings.ALIGNMENT_LENGTH_TOLERANCE_PCT * 2.0) else "Advisory"
    return [
        Observation(
            id="OBS-AL001-001",
            category="Cross-Document",
            severity=severity,
            title="KMZ alignment length differs from stated project length",
            finding=(
                f"AL-001: KMZ placemark '{placemark_name}' length is {kmz_length_m / 1000.0:.3f} km "
                f"vs stated {stated_length_m / 1000.0:.3f} km ({diff_pct:.2f}% difference)."
            ),
            evidence=[
                EvidenceItem(doc=kmz_doc, page=1, ref=placemark_name, value=f"{kmz_length_m / 1000.0:.3f} km"),
                EvidenceItem(doc=stated_doc, page=stated_page, ref="Stated total length", value=f"{stated_length_m / 1000.0:.3f} km", bbox=stated_bbox),
            ],
            requirement="Alignment Length Cross-Check (AL-001)",
            suggested_action="Verify alignment geometry (3D vs 2D length, bypasses) against Schedule A.",
        )
    ]

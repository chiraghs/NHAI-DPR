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
    matched_drawings: set[str] = set()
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
        matched_drawings.add(gad.structure_id)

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

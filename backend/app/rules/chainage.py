from app.entities.models import ChainageSegment, Structure
from app.normalize.chainage import format_chainage
from app.observations.models import EvidenceItem, Observation


def check_chainage_segments(
    segments: list[ChainageSegment],
    stated_total_m: float | None = None,
    tolerance_m: float = 5.0,
) -> list[Observation]:
    """Detect overlaps, gaps, non-monotonic order, and length mismatches across segments."""
    observations: list[Observation] = []
    if not segments:
        return observations

    ordered = sorted(segments, key=lambda s: s.start_m)
    obs_idx = 1

    for seg in ordered:
        computed_len = seg.end_m - seg.start_m
        if computed_len <= 0:
            observations.append(
                Observation(
                    id=f"OBS-CH-{obs_idx:03d}",
                    category="Chainage",
                    severity="Critical",
                    title="Non-monotonic chainage segment",
                    finding=(
                        f"Segment {seg.segment_id} has start {format_chainage(seg.start_m)} "
                        f">= end {format_chainage(seg.end_m)}."
                    ),
                    evidence=[
                        EvidenceItem(
                            doc=seg.doc,
                            page=seg.page,
                            ref=seg.ref or seg.segment_id,
                            value=f"{format_chainage(seg.start_m)} to {format_chainage(seg.end_m)}",
                            bbox=seg.bbox,
                        )
                    ],
                    requirement="NHAI DPR Alignment Consistency",
                    suggested_action="Verify segment start and end chainages against Plan & Profile.",
                )
            )
            obs_idx += 1

        if seg.stated_length_m is not None and abs(computed_len - seg.stated_length_m) > tolerance_m:
            observations.append(
                Observation(
                    id=f"OBS-CH-{obs_idx:03d}",
                    category="Chainage",
                    severity="Major",
                    title="Segment length mismatch",
                    finding=(
                        f"Segment {seg.segment_id} end - start is {computed_len:.1f} m, "
                        f"but stated length is {seg.stated_length_m:.1f} m."
                    ),
                    evidence=[
                        EvidenceItem(
                            doc=seg.doc,
                            page=seg.page,
                            ref=seg.ref or seg.segment_id,
                            value=f"stated={seg.stated_length_m:.1f}m, computed={computed_len:.1f}m",
                            bbox=seg.bbox,
                        )
                    ],
                    requirement="NHAI DPR Chainage Arithmetic",
                    suggested_action="Reconcile chainage equations or correct stated segment length.",
                )
            )
            obs_idx += 1

    for prev, curr in zip(ordered, ordered[1:]):
        delta = curr.start_m - prev.end_m
        if delta < -tolerance_m:
            observations.append(
                Observation(
                    id=f"OBS-CH-{obs_idx:03d}",
                    category="Chainage",
                    severity="Critical",
                    title="Overlapping chainage segments",
                    finding=(
                        f"Segment {prev.segment_id} ends at {format_chainage(prev.end_m)} "
                        f"while {curr.segment_id} starts at {format_chainage(curr.start_m)} "
                        f"(overlap of {abs(delta):.1f} m)."
                    ),
                    evidence=[
                        EvidenceItem(doc=prev.doc, page=prev.page, ref=prev.ref or prev.segment_id, value=format_chainage(prev.end_m), bbox=prev.bbox),
                        EvidenceItem(doc=curr.doc, page=curr.page, ref=curr.ref or curr.segment_id, value=format_chainage(curr.start_m), bbox=curr.bbox),
                    ],
                    requirement="NHAI DPR Continuous Chainage",
                    suggested_action="Eliminate overlapping chainage or document chainage equation.",
                )
            )
            obs_idx += 1
        elif delta > tolerance_m:
            observations.append(
                Observation(
                    id=f"OBS-CH-{obs_idx:03d}",
                    category="Chainage",
                    severity="Major",
                    title="Chainage gap between segments",
                    finding=(
                        f"Gap of {delta:.1f} m between {prev.segment_id} ({format_chainage(prev.end_m)}) "
                        f"and {curr.segment_id} ({format_chainage(curr.start_m)})."
                    ),
                    evidence=[
                        EvidenceItem(doc=prev.doc, page=prev.page, ref=prev.ref or prev.segment_id, value=format_chainage(prev.end_m), bbox=prev.bbox),
                        EvidenceItem(doc=curr.doc, page=curr.page, ref=curr.ref or curr.segment_id, value=format_chainage(curr.start_m), bbox=curr.bbox),
                    ],
                    requirement="NHAI DPR Continuous Chainage",
                    suggested_action="Account for missing stretch or document bypass/realignment equation.",
                )
            )
            obs_idx += 1

    if stated_total_m is not None:
        summed = sum(max(0.0, s.end_m - s.start_m) for s in ordered)
        if abs(summed - stated_total_m) > tolerance_m:
            observations.append(
                Observation(
                    id=f"OBS-CH-{obs_idx:03d}",
                    category="Chainage",
                    severity="Major",
                    title="Sum of segment lengths differs from total project length",
                    finding=f"Segments sum to {summed:.1f} m vs stated project length {stated_total_m:.1f} m.",
                    evidence=[
                        EvidenceItem(
                            doc=ordered[0].doc,
                            page=ordered[0].page,
                            ref="Project Summary",
                            value=f"sum={summed:.1f}m, total={stated_total_m:.1f}m",
                        )
                    ],
                    requirement="NHAI DPR Project Length Reconciliation",
                    suggested_action="Update summary length or reconcile segment table.",
                )
            )

    return observations


def check_structures_in_stretch(
    structures: list[Structure],
    stretch_start_m: float,
    stretch_end_m: float,
) -> list[Observation]:
    """Flag structures located outside the project start/end chainage bounds."""
    observations: list[Observation] = []
    for idx, st in enumerate(structures, start=1):
        if st.chainage_m < stretch_start_m or st.chainage_m > stretch_end_m:
            observations.append(
                Observation(
                    id=f"OBS-STR-{idx:03d}",
                    category="Technical schedule",
                    severity="Major",
                    title="Structure outside project stretch",
                    finding=(
                        f"{st.structure_type} ({st.structure_id}) at {format_chainage(st.chainage_m)} "
                        f"lies outside project stretch {format_chainage(stretch_start_m)}–{format_chainage(stretch_end_m)}."
                    ),
                    evidence=[
                        EvidenceItem(
                            doc=st.doc,
                            page=st.page,
                            ref=st.ref or st.structure_id,
                            value=format_chainage(st.chainage_m),
                            bbox=st.bbox,
                        )
                    ],
                    requirement="NHAI Technical Schedule Validation",
                    suggested_action="Verify structure chainage or exclude out-of-scope structure.",
                )
            )
    return observations

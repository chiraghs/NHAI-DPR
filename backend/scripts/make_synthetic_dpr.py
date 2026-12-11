"""Generate a synthetic DPR test dataset with known injected errors (no restricted source data)."""

from app.entities.models import BOQItem, ChainageSegment, DesignParam, Structure


def build_synthetic_gold_set() -> dict:
    """Return synthetic entities and expected ground-truth observation titles."""
    segments = [
        ChainageSegment(segment_id="SEG-1", start_m=0.0, end_m=10000.0, stated_length_m=10000.0),
        ChainageSegment(segment_id="SEG-2", start_m=9850.0, end_m=20000.0, stated_length_m=10150.0),
    ]
    boq_items = [
        BOQItem(code="4.01", description="Granular Sub-base", unit="m3", qty=5000, rate=1800, amount=9000000),
        BOQItem(code="4.02", description="Dense Bituminous Macadam", unit="m3", qty=1200, rate=8500, amount=11200000),
    ]
    sched_structures = [
        Structure(structure_id="MNB-1", structure_type="Minor Bridge", chainage_m=45200.0, span_arrangement="2x15m"),
        Structure(structure_id="VUP-1", structure_type="Vehicular Underpass", chainage_m=12400.0, vertical_clearance_m=4.8),
    ]
    gad_structures = [
        Structure(structure_id="MNB-1", structure_type="Minor Bridge", chainage_m=45320.0, span_arrangement="2x15m", doc="GAD_12.pdf"),
        Structure(structure_id="VUP-1", structure_type="Vehicular Underpass", chainage_m=12400.0, vertical_clearance_m=4.8, doc="GAD_04.pdf"),
    ]
    design_params = [
        DesignParam(name="minimum_horizontal_radius", value=280.0, unit="m", doc="MainReport.pdf", page=14),
    ]
    expected_titles = {
        "Overlapping chainage segments",
        "BOQ line-item arithmetic mismatch",
        "Bridge chainage mismatch",
        "Underpass vertical clearance below minimum",
        "Horizontal curve radius below design threshold",
    }
    return {
        "segments": segments,
        "boq_items": boq_items,
        "sched_structures": sched_structures,
        "gad_structures": gad_structures,
        "design_params": design_params,
        "expected_titles": expected_titles,
    }


if __name__ == "__main__":
    data = build_synthetic_gold_set()
    print(f"Synthetic gold set ready with {len(data['expected_titles'])} injected error types.")

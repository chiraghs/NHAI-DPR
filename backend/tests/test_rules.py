import unittest

from app.entities.models import BOQItem, ChainageSegment, DesignParam, Structure
from app.observations.builder import build_observations
from app.rules.boq import check_boq_items
from app.rules.chainage import check_chainage_segments
from app.rules.crossdoc import check_cross_document_consistency
from app.rules.geometry import check_geometry_params


class TestRules(unittest.TestCase):
    def test_chainage_overlap_and_gap(self) -> None:
        segments = [
            ChainageSegment(segment_id="S1", start_m=0, end_m=10000, stated_length_m=10000),
            ChainageSegment(segment_id="S2", start_m=9500, end_m=20000, stated_length_m=10500),
        ]
        obs = check_chainage_segments(segments, stated_total_m=20000)
        titles = {o.title for o in obs}
        self.assertIn("Overlapping chainage segments", titles)

    def test_boq_arithmetic_mismatch(self) -> None:
        items = [
            BOQItem(code="4.02", description="Dense Bituminous Macadam", unit="m3", qty=100, rate=8000, amount=850000)
        ]
        obs = check_boq_items(items)
        self.assertEqual(len(obs), 1)
        self.assertEqual(obs[0].title, "BOQ line-item arithmetic mismatch")

    def test_crossdoc_and_geometry_with_builder(self) -> None:
        sched = [Structure(structure_id="MNB-1", structure_type="Minor Bridge", chainage_m=45200.0)]
        gad = [Structure(structure_id="MNB-1", structure_type="Minor Bridge", chainage_m=45320.0, doc="GAD_12.pdf")]
        params = [DesignParam(name="minimum_horizontal_radius", value=250.0, unit="m", doc="MainReport.pdf")]

        raw = check_cross_document_consistency(sched, gad) + check_geometry_params(params)
        built = build_observations(raw)
        self.assertEqual(len(built), 2)
        self.assertEqual(built[0].id, "OBS-0001")
        self.assertEqual(built[1].id, "OBS-0002")

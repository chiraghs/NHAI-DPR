import unittest

from app.entities.models import BOQItem, ChainageSegment
from app.rules.boq import check_boq_items
from app.rules.chainage import check_chainage_segments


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

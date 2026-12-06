import unittest

from app.llm.grounding import verify_draft_grounding


class TestGroundingVerifier(unittest.TestCase):
    def test_accepts_grounded_numbers(self) -> None:
        ok, ungrounded = verify_draft_grounding(
            "Schedule lists Minor Bridge at 45+200; GAD shows 45+320.",
            ["Minor Bridge 45+200", "Title block: 45+320"],
        )
        self.assertTrue(ok)
        self.assertEqual(ungrounded, [])

    def test_rejects_hallucinated_numbers(self) -> None:
        ok, ungrounded = verify_draft_grounding(
            "Schedule lists Minor Bridge at 45+200; IRC:SP:84 Clause 9.9 requires 45+999.",
            ["Minor Bridge 45+200"],
        )
        self.assertFalse(ok)
        self.assertIn("45+999", ungrounded)

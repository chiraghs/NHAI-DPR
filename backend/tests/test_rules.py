import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.core.db import db
from app.entities.builders import extract_chainage_segments_from_blocks
from app.entities.models import BOQItem, ChainageSegment, DesignParam, Structure
from app.extract.pdf_extractor import TextBlock
from app.ingest.pipeline import run_dpr_pipeline
from app.observations.builder import build_observations
from app.rules.boq import check_boq_items
from app.rules.chainage import check_chainage_segments
from app.rules.crossdoc import check_cross_document_consistency
from app.rules.geometry import check_geometry_params
from scripts.make_synthetic_dpr import generate_synthetic_pdfs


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
        self.assertEqual(built[1].requirement.type, "pending_verification")
        self.assertEqual(built[1].requirement.text, "Clause reference pending verification")

    def test_pdf_text_block_chainage_fallback(self) -> None:
        blocks = [
            TextBlock(
                doc="ExecutiveSummary.pdf",
                page=2,
                bbox=(36.0, 120.0, 480.0, 140.0),
                text="Stretch Package-A from Km 0+000 to Km 12+500 and Package-B from Km 12+200 to Km 25+000.",
            )
        ]
        segments = extract_chainage_segments_from_blocks(blocks)
        self.assertEqual(len(segments), 2)
        self.assertEqual(segments[0].start_m, 0.0)
        self.assertEqual(segments[0].end_m, 12500.0)
        self.assertEqual(segments[0].bbox, [36.0, 120.0, 480.0, 140.0])
        obs = check_chainage_segments(segments)
        self.assertTrue(any(o.title == "Overlapping chainage segments" for o in obs))

    def test_pdf_pipeline_extracts_entities_and_bboxes(self) -> None:
        try:
            import fitz  # noqa: F401
            import pdfplumber  # noqa: F401
        except ImportError:
            self.skipTest("PyMuPDF/pdfplumber not installed")

        with tempfile.TemporaryDirectory() as tmpdir:
            pdfs = generate_synthetic_pdfs(Path(tmpdir))
            project_id = "TEST-SYNTH-PDF"
            observations = run_dpr_pipeline(project_id, pdfs)
            titles = {o.title for o in observations}

            self.assertIn("BOQ line-item arithmetic mismatch", titles)
            self.assertIn("Overlapping chainage segments", titles)
            self.assertIn("Bridge chainage mismatch", titles)
            self.assertIn("Underpass vertical clearance below minimum", titles)

            for obs in observations:
                if obs.category in {"BOQ & Estimate", "Chainage", "Technical schedule"}:
                    self.assertTrue(obs.evidence, f"Missing evidence on {obs.title}")
                    for ev in obs.evidence:
                        self.assertIsNotNone(ev.bbox, f"Missing bbox on {obs.title} ({ev.doc})")

    def test_pdf_page_failure_records_visible_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_pdf = Path(tmpdir) / "corrupt_boq.pdf"
            bad_pdf.write_bytes(b"%PDF-broken-not-valid")
            project_id = "TEST-BAD-PDF"
            with patch(
                "app.ingest.pipeline.extract_pdf_blocks_with_warnings",
                return_value=([], 1, ["corrupt_boq.pdf: extraction failed on page 1 (mock error)"]),
            ):
                run_dpr_pipeline(project_id, [bad_pdf])

            runs = db.list_pipeline_runs(project_id=project_id, limit=1)
            self.assertTrue(runs)
            self.assertEqual(runs[0]["status"], "done_with_warnings")
            warnings = runs[0]["details"].get("warnings", [])
            self.assertTrue(any("extraction failed on page 1" in w for w in warnings))

    def test_document_page_image_endpoint(self) -> None:
        try:
            import pymupdf  # noqa: F401
            from fastapi.testclient import TestClient
        except ImportError:
            self.skipTest("pymupdf or httpx/TestClient not installed")

        from app.main import app

        with tempfile.TemporaryDirectory() as tmpdir:
            pdfs = generate_synthetic_pdfs(Path(tmpdir))
            boq_pdf = pdfs[0]
            doc_id = "doc-img-test-001"
            db.add_document(
                {
                    "doc_id": doc_id,
                    "project_id": "TEST-IMG",
                    "filename": boq_pdf.name,
                    "category": "boq",
                    "stored_path": str(boq_pdf),
                    "page_count": 1,
                }
            )

            client = TestClient(app)
            ok_resp = client.get(f"/api/v1/documents/{doc_id}/pages/1/image?bbox=36,64,250,120")
            self.assertEqual(ok_resp.status_code, 200)
            self.assertEqual(ok_resp.headers["content-type"], "image/png")
            self.assertTrue(ok_resp.content.startswith(b"\x89PNG"))

            bad_doc = client.get("/api/v1/documents/nonexistent-doc/pages/1/image")
            self.assertEqual(bad_doc.status_code, 404)

            bad_page = client.get(f"/api/v1/documents/{doc_id}/pages/99/image")
            self.assertEqual(bad_page.status_code, 404)

            bad_bbox = client.get(f"/api/v1/documents/{doc_id}/pages/1/image?bbox=not,four,nums")
            self.assertEqual(bad_bbox.status_code, 400)

import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

from app.core.config import settings
from app.core.db import db
from app.extract.ocr import ocr_available
from app.ingest.pipeline import run_dpr_pipeline


def _make_image_only_pdf(path: Path, text: str = "24+500") -> Path:
    import pymupdf
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (600, 200), "white")
    draw = ImageDraw.Draw(img)
    draw.text((60, 70), text, fill="black")

    doc = pymupdf.open()
    page = doc.new_page(width=600, height=200)
    import io

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    page.insert_image(pymupdf.Rect(0, 0, 600, 200), stream=buf.getvalue())
    doc.save(str(path))
    doc.close()
    return path


def test_ocr_disabled_records_warning_no_crash() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        pdf_path = _make_image_only_pdf(Path(tmpdir) / "scan_no_text.pdf")
        project_id = "TEST-OCR-DISABLED"
        with patch.object(settings, "OCR_ENABLED", False):
            obs = run_dpr_pipeline(project_id, [pdf_path])
        assert isinstance(obs, list)
        runs = db.list_pipeline_runs(project_id=project_id, limit=1)
        assert runs
        warnings = runs[0]["details"].get("warnings", [])
        assert any("OCR not enabled/available" in w for w in warnings)


@pytest.mark.skipif(not ocr_available(), reason="Tesseract binary / pytesseract not available")
def test_ocr_recovers_chainage_with_bbox_and_confidence() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        pdf_path = _make_image_only_pdf(Path(tmpdir) / "scan_chainage.pdf", text="24+500")
        project_id = "TEST-OCR-ON"
        with patch.object(settings, "OCR_ENABLED", True):
            obs = run_dpr_pipeline(project_id, [pdf_path])
        ocr_obs = [o for o in obs if o.extraction_method == "ocr"]
        assert ocr_obs
        assert "value read by OCR" in ocr_obs[0].finding
        assert ocr_obs[0].severity == "Minor"
        assert ocr_obs[0].evidence[0].bbox is not None
        assert ocr_obs[0].confidence > 0

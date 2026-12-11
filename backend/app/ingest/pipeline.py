from pathlib import Path
from uuid import uuid4

from app.core.db import db
from app.entities.builders import build_boq_items_from_rows
from app.extract.excel_extractor import extract_excel_rows
from app.extract.pdf_extractor import extract_pdf_blocks
from app.ingest.classifier import classify_document
from app.observations.builder import build_observations
from app.observations.models import Observation
from app.rules.boq import check_boq_items
from app.rules.completeness import check_completeness


def run_dpr_pipeline(project_id: str, file_paths: list[Path]) -> list[Observation]:
    """Orchestrate classify -> extract -> normalize -> rules -> observations with stage status."""
    run_id = f"run-{uuid4().hex[:8]}"
    db.save_pipeline_status(run_id, project_id, "classify", "running", {"files": len(file_paths)})

    present_categories: set[str] = set()
    raw_observations: list[Observation] = []

    for path in file_paths:
        category = classify_document(path.name)
        present_categories.add(category)
        db.add_document(
            {
                "doc_id": f"doc-{uuid4().hex[:8]}",
                "project_id": project_id,
                "filename": path.name,
                "category": category,
                "stored_path": str(path),
                "page_count": 0,
            }
        )

        if path.suffix.lower() in {".xlsx", ".xls"}:
            rows = extract_excel_rows(str(path))
            if category == "boq":
                boq_items = build_boq_items_from_rows(rows)
                raw_observations.extend(check_boq_items(boq_items))
        elif path.suffix.lower() == ".pdf":
            _ = extract_pdf_blocks(str(path))

    db.save_pipeline_status(run_id, project_id, "rules", "running", {"categories": sorted(present_categories)})
    raw_observations.extend(check_completeness(present_categories))

    final_obs = build_observations(raw_observations)
    db.save_observations(project_id, [o.model_dump() for o in final_obs])
    db.save_pipeline_status(run_id, project_id, "completed", "done", {"observations": len(final_obs)})
    db.log_audit(project_id, "pipeline_completed", comment=f"Generated {len(final_obs)} observations")
    return final_obs

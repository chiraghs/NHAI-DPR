from pathlib import Path
from uuid import uuid4

from app.core.db import db
from app.entities.builders import (
    build_boq_items_from_rows,
    build_entities_from_table,
    extract_chainage_segments_from_blocks,
)
from app.entities.models import BOQItem, ChainageSegment, Structure
from app.extract.excel_extractor import extract_excel_rows
from app.extract.pdf_extractor import extract_pdf_blocks_with_warnings
from app.extract.table_extractor import extract_tables_with_warnings
from app.ingest.classifier import classify_document
from app.observations.builder import build_observations
from app.observations.models import Observation
from app.rules.boq import check_boq_items
from app.rules.chainage import check_chainage_segments
from app.rules.completeness import check_completeness
from app.rules.crossdoc import check_cross_document_consistency
from app.rules.geometry import check_geometry_params


def run_dpr_pipeline(project_id: str, file_paths: list[Path]) -> list[Observation]:
    """Orchestrate classify -> extract -> normalize -> rules -> observations with stage status and warnings."""
    run_id = f"run-{uuid4().hex[:8]}"
    db.save_pipeline_status(run_id, project_id, "classify", "running", {"files": len(file_paths), "warnings": []})

    present_categories: set[str] = set()
    warnings: list[str] = []
    boq_items: list[BOQItem] = []
    segments: list[ChainageSegment] = []
    schedule_structures: list[Structure] = []
    drawing_structures: list[Structure] = []

    for path in file_paths:
        category = classify_document(path.name)
        present_categories.add(category)
        doc_id = f"doc-{uuid4().hex[:8]}"
        page_count = 0

        if path.suffix.lower() in {".xlsx", ".xls"}:
            rows = extract_excel_rows(str(path))
            if category == "boq":
                boq_items.extend(build_boq_items_from_rows(rows))
        elif path.suffix.lower() == ".pdf":
            blocks, block_pages, block_warnings = extract_pdf_blocks_with_warnings(str(path))
            tables, table_pages, table_warnings = extract_tables_with_warnings(str(path))
            page_count = max(block_pages, table_pages)
            warnings.extend(block_warnings)
            warnings.extend(table_warnings)

            pdf_segments: list[ChainageSegment] = []
            for table in tables:
                kind, entities = build_entities_from_table(table)
                if kind == "boq":
                    boq_items.extend(entities)
                elif kind == "segment":
                    pdf_segments.extend(entities)
                elif kind == "structure":
                    if category == "drawing":
                        drawing_structures.extend(entities)
                    else:
                        schedule_structures.extend(entities)

            # Chainage regex fallback over PyMuPDF text blocks when no segment table was found.
            if not pdf_segments and blocks:
                pdf_segments.extend(extract_chainage_segments_from_blocks(blocks))

            segments.extend(pdf_segments)

        db.add_document(
            {
                "doc_id": doc_id,
                "project_id": project_id,
                "filename": path.name,
                "category": category,
                "stored_path": str(path),
                "page_count": page_count,
            }
        )

    for warning in warnings:
        db.log_audit(project_id, "extraction_warning", comment=warning)

    db.save_pipeline_status(
        run_id,
        project_id,
        "rules",
        "running",
        {"categories": sorted(present_categories), "warnings": warnings},
    )

    raw_observations: list[Observation] = []
    raw_observations.extend(check_boq_items(boq_items))
    raw_observations.extend(check_chainage_segments(segments))
    raw_observations.extend(check_cross_document_consistency(schedule_structures, drawing_structures))
    raw_observations.extend(check_geometry_params([], schedule_structures + drawing_structures))
    raw_observations.extend(check_completeness(present_categories))

    final_obs = build_observations(raw_observations)
    db.save_observations(project_id, [o.model_dump() for o in final_obs])

    final_status = "done_with_warnings" if warnings else "done"
    db.save_pipeline_status(
        run_id,
        project_id,
        "completed",
        final_status,
        {
            "observations": len(final_obs),
            "warnings": warnings,
            "entities": {
                "boq_items": len(boq_items),
                "segments": len(segments),
                "schedule_structures": len(schedule_structures),
                "drawing_structures": len(drawing_structures),
            },
        },
    )
    db.log_audit(
        project_id,
        "pipeline_completed",
        comment=f"Generated {len(final_obs)} observations ({len(warnings)} warning(s))",
    )
    return final_obs

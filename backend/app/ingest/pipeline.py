from pathlib import Path
from uuid import uuid4

from app.core.config import settings
from app.core.db import db
from app.entities.builders import (
    build_entities_from_table,
    extract_chainage_segments_from_blocks,
)
from app.entities.models import BOQItem, ChainageSegment, Structure
from app.extract.excel_extractor import extract_workbook_structured
from app.extract.kmz_extractor import extract_kmz_alignment_lengths
from app.extract.ocr import ocr_available, ocr_page
from app.extract.pdf_extractor import extract_pdf_blocks_with_warnings
from app.extract.table_extractor import extract_tables_with_warnings
from app.ingest.classifier import classify_document
from app.normalize.chainage import parse_chainage_to_metres
from app.observations.builder import build_observations
from app.observations.models import EvidenceItem, Observation
from app.rules.boq import check_boq_items, check_excel_sheet_rules
from app.rules.chainage import check_chainage_segments
from app.rules.completeness import check_completeness
from app.rules.crossdoc import check_cross_document_consistency, check_tcs_crossdoc
from app.rules.geometry import check_curve_sheet_rules, check_geometry_params


def _extract_tcs_rows_from_excel(sheet_data: dict) -> list[dict]:
    rows: list[dict] = []
    headers = [h.lower() for h in sheet_data["headers"]]
    ch_c = next((i for i, h in enumerate(headers) if "chainage" in h), None)
    len_c = next((i for i, h in enumerate(headers) if "length" in h), None)
    tcs_c = next((i for i, h in enumerate(headers) if "tcs" in h and "type" not in h), None)
    if ch_c is None or len_c is None or tcs_c is None:
        return rows
    for pos in range(sheet_data["header_pos"] + 1, len(sheet_data["value_rows"])):
        vr = sheet_data["value_rows"][pos]
        if max(ch_c, len_c, tcs_c) >= len(vr):
            continue
        try:
            start_m = parse_chainage_to_metres(str(vr[ch_c]).split("-")[0].strip())
            length_m = float(str(vr[len_c]).replace(",", "").strip())
            tcs_no = str(vr[tcs_c]).strip()
            if not tcs_no:
                continue
            rows.append(
                {
                    "doc": sheet_data["doc"],
                    "ref": f"{sheet_data['sheet']}!A{sheet_data['row_numbers'][pos]}",
                    "start_m": start_m,
                    "length_m": length_m,
                    "tcs_no": tcs_no,
                }
            )
        except (ValueError, TypeError):
            continue
    return rows


def _extract_tcs_rows_from_pdf_tables(tables: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for tbl in tables:
        t_rows = tbl.get("rows") or []
        if len(t_rows) < 2:
            continue
        headers = [str(c or "").lower().strip() for c in t_rows[0]]
        ch_c = next((i for i, h in enumerate(headers) if "chainage" in h), None)
        len_c = next((i for i, h in enumerate(headers) if "length" in h), None)
        tcs_c = next((i for i, h in enumerate(headers) if "tcs" in h), None)
        if ch_c is None or len_c is None or tcs_c is None:
            continue
        row_bboxes = tbl.get("row_bboxes") or []
        for r_idx in range(1, len(t_rows)):
            r = t_rows[r_idx]
            if max(ch_c, len_c, tcs_c) >= len(r):
                continue
            try:
                start_m = parse_chainage_to_metres(str(r[ch_c] or "").split("-")[0].strip())
                length_m = float(str(r[len_c] or "").replace(",", "").strip())
                tcs_no = str(r[tcs_c] or "").strip()
                if not tcs_no:
                    continue
                bbox = row_bboxes[r_idx] if r_idx < len(row_bboxes) else tbl.get("bbox")
                rows.append(
                    {
                        "doc": tbl["doc"],
                        "page": tbl["page"],
                        "ref": f"Table {tbl['table_index']}, row {r_idx + 1}",
                        "bbox": bbox,
                        "start_m": start_m,
                        "length_m": length_m,
                        "tcs_no": tcs_no,
                    }
                )
            except (ValueError, TypeError):
                continue
    return rows


def run_dpr_pipeline(project_id: str, file_paths: list[Path]) -> list[Observation]:
    """Orchestrate classify -> extract -> normalize -> rules -> observations with stage status and warnings."""
    run_id = f"run-{uuid4().hex[:8]}"
    db.save_pipeline_status(run_id, project_id, "classify", "running", {"files": len(file_paths), "warnings": []})

    present_categories: set[str] = set()
    warnings: list[str] = []
    raw_observations: list[Observation] = []
    boq_items: list[BOQItem] = []
    segments: list[ChainageSegment] = []
    schedule_structures: list[Structure] = []
    drawing_structures: list[Structure] = []
    excel_tcs_rows: list[dict] = []
    pdf_tcs_rows: list[dict] = []
    kmz_alignments: list[dict] = []
    sheets_parsed = 0
    tables_parsed = 0

    for path in file_paths:
        category = classify_document(path.name)
        present_categories.add(category)
        doc_id = f"doc-{uuid4().hex[:8]}"
        page_count = 0
        suffix = path.suffix.lower()

        if suffix in {".xlsx", ".xlsm", ".xls"}:
            routed_sheets, xl_warnings = extract_workbook_structured(str(path))
            warnings.extend(xl_warnings)
            sheets_parsed += len(routed_sheets)
            for sheet_data in routed_sheets.values():
                kind = sheet_data["kind"]
                if kind in {"abstract", "measurement", "recap"}:
                    raw_observations.extend(check_excel_sheet_rules(sheet_data))
                elif kind == "curve_horizontal":
                    raw_observations.extend(check_curve_sheet_rules(sheet_data))
                elif kind == "tcs_schedule":
                    excel_tcs_rows.extend(_extract_tcs_rows_from_excel(sheet_data))
        elif suffix in {".kmz", ".kml"}:
            kmz_alignments.extend(extract_kmz_alignment_lengths(str(path)))
        elif suffix == ".pdf":
            blocks, block_pages, block_warnings = extract_pdf_blocks_with_warnings(str(path))
            tables, table_pages, table_warnings = extract_tables_with_warnings(str(path))
            page_count = max(block_pages, table_pages)
            tables_parsed += len(tables)
            warnings.extend(block_warnings)
            warnings.extend(table_warnings)

            # Optional local-only OCR on low-text pages
            low_text_pages: list[int] = []
            for w in block_warnings:
                if "low-text page " in w:
                    try:
                        p_str = w.split("low-text page ")[1].split(" ")[0]
                        low_text_pages.append(int(p_str))
                    except (IndexError, ValueError):
                        pass

            ocr_can_run = bool(settings.OCR_ENABLED and ocr_available())
            for page_no in low_text_pages[: settings.OCR_MAX_PAGES_PER_FILE]:
                if not ocr_can_run:
                    warnings.append(f"{path.name}: page {page_no} has no text layer (OCR not enabled/available)")
                    continue
                words = ocr_page(str(path), page_no)
                accepted = [w for w in words if w["conf"] >= settings.OCR_MIN_CONFIDENCE]
                low_conf = [w for w in words if w["conf"] < settings.OCR_MIN_CONFIDENCE]
                if low_conf:
                    warnings.append(
                        f"{path.name}: page {page_no} has {len(low_conf)} low confidence, needs manual check"
                    )
                for w in accepted:
                    try:
                        ch_m = parse_chainage_to_metres(w["text"])
                    except ValueError:
                        continue
                    conf_ratio = round(w["conf"] / 100.0, 2)
                    raw_observations.append(
                        Observation(
                            id="OBS-OCR-TEMP",
                            category="Chainage",
                            severity="Minor",
                            title="Chainage extracted via OCR",
                            finding=f"Chainage {w['text']} ({ch_m:.0f} m) — value read by OCR, please confirm.",
                            evidence=[
                                EvidenceItem(
                                    doc=path.name,
                                    page=page_no,
                                    ref="OCR",
                                    value=w["text"],
                                    bbox=w["bbox"],
                                    doc_id=doc_id,
                                    extraction_method="ocr",
                                    ocr_confidence=conf_ratio,
                                )
                            ],
                            requirement="NHAI DPR Verification (OCR-assisted)",
                            suggested_action="Confirm OCR-read value against source PDF image.",
                            confidence=conf_ratio,
                            extraction_method="ocr",
                        )
                    )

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

            if "tcs" in path.name.lower() and "schedule" in path.name.lower():
                pdf_tcs_rows.extend(_extract_tcs_rows_from_pdf_tables(tables))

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

    raw_observations.extend(check_boq_items(boq_items))
    raw_observations.extend(check_chainage_segments(segments))
    raw_observations.extend(check_cross_document_consistency(schedule_structures, drawing_structures))
    raw_observations.extend(check_geometry_params([], schedule_structures + drawing_structures))
    if excel_tcs_rows and pdf_tcs_rows:
        raw_observations.extend(check_tcs_crossdoc(excel_tcs_rows, pdf_tcs_rows))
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
            "sheets_parsed": sheets_parsed,
            "tables_parsed": tables_parsed,
            "kmz_alignments": len(kmz_alignments),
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

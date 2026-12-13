# Architecture

## Implemented Pipeline Flow

```
Upload (multipart/ZIP) -> Classify -> Extract (PDF tables/blocks via pdfplumber/PyMuPDF, Excel via openpyxl)
  -> Normalize (chainage, units, structure names)
  -> Entity Builders (BOQItem, Structure, ChainageSegment with doc/page/ref/bbox + text-block chainage fallback)
  -> Deterministic Rule Engine (chainage, BOQ, crossdoc, completeness, provisional geometry checks)
  -> Observation Builder & Severity Model -> SQLite Store & Audit Log
  -> Officer Review UI (with rendered PDF evidence page image + Excel sheet/cell ref)
  -> Export (JSON / CSV / XLSX)
```

## Module Responsibilities

- `app/core/db.py`: SQLite3 persistence for `projects`, `documents`, `observations`, `pipeline_runs`, and `audit_log`.
- `app/ingest/upload.py`: Path-traversal-safe file and ZIP ingestion with extension and size limits.
- `app/ingest/pipeline.py`: End-to-end orchestrator recording stage status and per-page extraction warnings.
- `app/extract/`: PyMuPDF bounding-box text blocks, pdfplumber tables with row bboxes, and openpyxl Excel row provenance. (`ocr.py` and `drawing_extractor.py` are placeholder hooks only.)
- `app/normalize/`: Canonical chainage (metres), units, Indian number parsing, and structure type mapping.
- `app/rules/`: Deterministic checks for chainage, BOQ, cross-document consistency, completeness, and provisional geometry checks.
- `app/llm/`: Local Ollama client, bounded prompts, and numeric grounding verifier (not yet wired into `pipeline.py`).
- `app/export/`: JSON, CSV, and XLSX exporters. (PDF and DOCX export are not implemented.)

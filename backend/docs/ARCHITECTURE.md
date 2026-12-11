# Architecture

## Pipeline Flow

```
Upload (multipart/ZIP) -> Classify -> Extract (PDF / Excel / OCR / Drawings)
  -> Normalize (chainage, units, structure names)
  -> Entity Builders -> Deterministic Rule Engine (+ optional bounded LLM)
  -> Observation Builder & Severity Model -> SQLite Store & Audit Log
  -> Officer Review UI -> Export (JSON / CSV / XLSX)
```

## Module Responsibilities

- `app/core/db.py`: SQLite3 persistence for `projects`, `documents`, `observations`, `pipeline_runs`, and `audit_log`.
- `app/ingest/upload.py`: Path-traversal-safe file and ZIP ingestion with extension and size limits.
- `app/ingest/pipeline.py`: End-to-end orchestrator recording stage status.
- `app/extract/`: PyMuPDF bounding-box text blocks, pdfplumber tables, openpyxl Excel row provenance, OCR/drawing hooks.
- `app/normalize/`: Canonical chainage (metres), units, Indian number parsing, and structure type mapping.
- `app/rules/`: Deterministic checks for chainage, BOQ, geometry, completeness, and cross-document consistency.
- `app/llm/`: Local Ollama client, bounded prompts, and numeric grounding verifier.

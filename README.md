# NHAI-DPR — Automated Detailed Project Report Review System

Evidence-linked, deterministic-first DPR review platform for the **National Highways Authority of India (NHAI)**.

## Design Principles

1. **Rules decide, LLMs assist.** Deterministic checks produce findings; the LLM helper modules are bounded to extraction, matching, and wording (not yet wired into the pipeline).
2. **Every number is traceable.** Findings from PDFs record `doc`, `page`, `ref`, and `bbox`; findings from Excel record `sheet` and `cell` references.
3. **Grounding check.** `app/llm/grounding.py` rejects any drafted text containing numeric tokens not found verbatim in the source evidence.
4. **Human in the loop.** All generated outputs are marked *"Machine-generated, for officer review."*
5. **Data restriction & local deployment.** Sample DPRs are restricted and must not be shared externally. Configuration defaults to a local LLM via Ollama (`qwen2.5:14b`).

## Implemented Pipeline

```
Upload → Classify → Extract (PDF tables/blocks & Excel) → Normalize
  → Entity Builders → Rule Engine (chainage, BOQ, cross-doc, completeness, provisional geometry)
  → Observation Builder (severity, evidence, clause status, action)
  → SQLite Store & Audit Log → Review UI (PDF page image + Excel sheet/cell)
  → Export (JSON / CSV / XLSX)
```

## Not Implemented / Optional (Future Scope)

- **OCR** for scanned PDFs is **optional and off by default** (`OCR_ENABLED=false`), requires the local **Tesseract** binary (`backend/requirements-ocr.txt`), is **not available in the hosted demo**, and was tested on synthetic pages only; OCR accuracy on real drawings is not claimed unless measured.
- **Large drawing PDFs** (e.g., Plan & Profile / Road Furniture sets) are processed page-by-page locally; the hosted demo cannot accept files of this size.
- **DXF / GAD drawing parsing** (`app/extract/drawing_extractor.py` is a placeholder hook)
- **Vector clause retrieval** (FAISS / Chroma)
- **PDF and DOCX export** (only **JSON**, **CSV**, and **XLSX** are implemented)
- **Verified IRC/MoRTH geometry thresholds** (`app/knowledge/clauses.yaml` holds placeholders; affected findings show `"Clause reference pending verification"`)

See [backend/docs/LIMITATIONS.md](backend/docs/LIMITATIONS.md) for the full honest status.

## Repository Layout

```
NHAI-DPR/
├── frontend/
│   ├── index.html              # DPR Technical Appraisal Dashboard & Evidence Viewer
│   └── src/
│       ├── js/                 # main.js, config.js, api.js, evidence.js
│       └── styles/             # main.css
├── backend/
│   ├── app/
│   │   ├── api/v1/             # health, dpr, projects, documents (+ page image), observations, export
│   │   ├── core/               # config.py, db.py (SQLite3 + audit_log)
│   │   ├── ingest/             # classifier.py, upload.py, pipeline.py
│   │   ├── extract/            # pdf, table, excel extractors; ocr & drawing hooks
│   │   ├── normalize/          # chainage, units, structure names, Indian numbers
│   │   ├── entities/           # models.py, builders.py (header synonym maps + regex fallback)
│   │   ├── rules/              # chainage, boq, geometry (provisional), completeness, crossdoc
│   │   ├── knowledge/          # clauses.yaml (placeholder references)
│   │   ├── llm/                # client.py (Ollama), prompts.py, grounding.py
│   │   ├── observations/       # models.py, builder.py, severity.py
│   │   └── export/             # JSON, CSV, and XLSX exporters
│   ├── scripts/                # make_synthetic_dpr.py, evaluate.py
│   ├── tests/                  # Unit tests for normalizers, rules, PDF pipeline, image endpoint, grounding
│   ├── docs/                   # AUDIT, ARCHITECTURE, VALIDATION_LOGIC, EVALUATION, LIMITATIONS
│   └── samples/outputs/        # Sample machine-generated findings (no restricted source data)
├── .gitignore
└── README.md
```

## Quick Start

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Run tests and synthetic evaluation:

```bash
cd backend
python3 -m pytest -v
python3 scripts/evaluate.py
```

### Frontend

```bash
cd frontend
python3 -m http.server 3000
```

Open `http://localhost:3000`.

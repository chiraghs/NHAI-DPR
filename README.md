# NHAI-DPR — Automated Detailed Project Report Review System

Evidence-linked, deterministic-first DPR review platform for the **National Highways Authority of India (NHAI)**.

## Design Principles

1. **Rules decide, LLMs assist.** Deterministic checks produce findings; the LLM only extracts unstructured text, matches entities, retrieves clauses, and drafts wording.
2. **Every number is traceable.** No finding exists without a document, page, bounding box (`bbox`), and extracted value.
3. **Grounding check.** Any numeric value or reference returned by the LLM must appear verbatim in the source evidence, or it is rejected.
4. **Human in the loop.** All generated outputs are marked *"Machine-generated, for officer review."*
5. **Data restriction & local deployment.** Sample DPRs are restricted and must not be shared externally. The architecture prioritizes a **local LLM** (e.g., Qwen or Llama via Ollama) with optional cloud API confirmation, making it directly deployable inside NHAI infrastructure.

## Architecture Pipeline

```
Upload → Classify → Extract (PDF / Excel / OCR / Drawings) → Normalize
  → Entity Builders → Rule Engine + LLM-Assisted Matching
  → Observation Builder (severity, evidence, clause, action)
  → SQLite Store & Audit Log → Review UI → Export (JSON / CSV / XLSX)
```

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
│   │   ├── api/v1/             # health, dpr, projects, documents, observations, export
│   │   ├── core/               # config.py, db.py (SQLite3 + audit_log)
│   │   ├── ingest/             # classifier.py, upload.py, pipeline.py
│   │   ├── extract/            # pdf, table, excel, ocr, drawing extractors
│   │   ├── normalize/          # chainage, units, structure names, Indian numbers
│   │   ├── entities/           # models.py, builders.py
│   │   ├── rules/              # chainage, boq, geometry, completeness, crossdoc
│   │   ├── knowledge/          # Versioned IRC/MoRTH YAML clause library
│   │   ├── llm/                # client.py (Ollama), prompts.py, grounding.py
│   │   ├── observations/       # models.py, builder.py, severity.py
│   │   └── export/             # JSON, CSV, and XLSX exporters
│   ├── scripts/                # make_synthetic_dpr.py, evaluate.py
│   ├── tests/                  # Unit tests for normalizers, rules, and grounding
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
python3 -m unittest discover -s tests -v
python3 scripts/evaluate.py
```

### Frontend

```bash
cd frontend
python3 -m http.server 3000
```

Open `http://localhost:3000`.

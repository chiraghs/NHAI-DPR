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
Upload → Classify → Extract (text / tables / OCR / drawings) → Normalize
  → Entity Store → Rule Engine + LLM-Assisted Matching
  → Observation Generator (severity, evidence, clause, action)
  → Review UI → Export (Excel / PDF / DOCX)
```

## Repository Layout

```
NHAI-DPR/
├── frontend/                   # Vaani-inspired Review UI (Dashboard, Upload, Findings, Evidence Viewer)
├── backend/
│   ├── app/
│   │   ├── api/                # FastAPI routes (/api/v1)
│   │   ├── ingest/             # Document classification & page index
│   │   ├── extract/            # PyMuPDF, pdfplumber, OCR, drawing extraction
│   │   ├── normalize/          # Chainage, units, structure names, Indian numbers
│   │   ├── entities/           # Project, ChainageSegment, Structure, BOQItem, DesignParam
│   │   ├── rules/              # Deterministic rules (chainage, boq, geometry, completeness, crossdoc)
│   │   ├── knowledge/          # Versioned IRC/MoRTH YAML clause library + retrieval
│   │   ├── llm/                # Bounded LLM prompts, schemas, grounding verifier
│   │   ├── observations/       # Observation builder & severity model
│   │   └── export/             # Excel, PDF, DOCX exporters
│   ├── tests/                  # Unit tests per rule, normalizer, and grounding verifier
│   ├── docs/                   # Architecture & validation documentation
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

Run tests:

```bash
cd backend
pytest
```

### Frontend

```bash
cd frontend
python3 -m http.server 3000
```

Open `http://localhost:3000`.

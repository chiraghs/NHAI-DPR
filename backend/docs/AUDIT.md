# NHAI-DPR Structure & Compliance Audit

## Structure Lock Compliance

All code resides strictly within the locked `NHAI-DPR/` layout:

- **Frontend:** `frontend/index.html`, `frontend/src/styles/main.css`, `frontend/src/js/{main,config,api,evidence}.js`
- **Backend:** `backend/app/{api/v1,core,ingest,extract,normalize,entities,rules,knowledge,llm,observations,export}`
- **Tests, Scripts & Docs:** `backend/tests/`, `backend/scripts/`, `backend/docs/`, `backend/samples/outputs/`

## Data Restriction & Governance

- Sample DPR documents are restricted and excluded via `.gitignore` (`data/`).
- Local LLM execution via Ollama (`qwen2.5:14b`) is the default in `backend/app/core/config.py`.
- All machine-generated outputs carry the notice: *"Machine-generated, for officer review."*
- Officer review actions (`Accepted`, `Rejected`, `Edited`, notes) are persisted to SQLite (`audit_log` table).

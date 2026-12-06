# NHAI-DPR Backend

FastAPI backend structure for the NHAI Detailed Project Report (DPR) platform.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

## Endpoints (Placeholder)

- `GET /api/v1/health` — Service health status
- `GET /api/v1/dprs` — List DPR projects
- `POST /api/v1/dprs` — Create a new DPR project entry

# NHAI-DPR

National Highways Authority of India — Detailed Project Report (DPR) Management & Review Application.

## Repository Structure

```
NHAI-DPR/
├── frontend/          # Web application (basic static site for now)
├── backend/           # FastAPI backend service structure
├── .gitignore
└── README.md
```

## Quick Start

### Frontend

Serve the `frontend/` directory with any static file server:

```bash
cd frontend
python3 -m http.server 3000
```

Then open `http://localhost:3000`.

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API health check will be available at `http://localhost:8000/api/v1/health`.

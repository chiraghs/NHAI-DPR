from uuid import uuid4

from fastapi import APIRouter, status

from app.core.db import db
from app.entities.models import Project

router = APIRouter()


@router.get("")
def list_projects() -> list[dict]:
    """List persisted DPR projects."""
    return db.list_projects()


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(payload: Project) -> dict:
    """Create or update a DPR project record."""
    data = payload.model_dump()
    if not data.get("project_id"):
        data["project_id"] = f"proj-{uuid4().hex[:6]}"
    db.upsert_project(data)
    db.log_audit(data["project_id"], "project_created", comment=data["name"])
    return data

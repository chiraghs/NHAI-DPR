from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.core.db import db
from app.ingest.pipeline import run_dpr_pipeline
from app.ingest.upload import save_uploaded_bytes

router = APIRouter()


@router.get("")
def list_documents(project_id: str | None = None) -> list[dict]:
    """List ingested DPR documents."""
    return db.list_documents(project_id=project_id)


@router.post("/upload")
async def upload_documents(
    project_id: str = Form(default="default-nhai-project"),
    files: list[UploadFile] = File(...),
) -> dict:
    """Upload DPR files/ZIPs safely and execute the review pipeline."""
    saved_paths: list[Path] = []
    for upload in files:
        content = await upload.read()
        try:
            saved_paths.extend(save_uploaded_bytes(project_id, upload.filename or "upload.bin", content))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    observations = run_dpr_pipeline(project_id, saved_paths)
    return {
        "project_id": project_id,
        "files_processed": len(saved_paths),
        "observations_generated": len(observations),
    }

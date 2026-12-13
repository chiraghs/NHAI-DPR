from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response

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


@router.get("/{doc_id}/pages/{page_num}/image")
def get_document_page_image(
    doc_id: str,
    page_num: int,
    bbox: str | None = Query(default=None, description="Optional x0,y0,x1,y1 highlight box in PDF points"),
) -> Response:
    """Render a PDF document page at ~110 dpi with an optional highlighted bbox rectangle."""
    doc_record = db.get_document(doc_id)
    if not doc_record:
        raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")

    stored_path = Path(doc_record["stored_path"])
    if not stored_path.exists():
        raise HTTPException(status_code=404, detail="Stored document file not found on disk")
    if stored_path.suffix.lower() != ".pdf":
        raise HTTPException(status_code=400, detail="Page image rendering is only supported for PDF documents")

    parsed_bbox: tuple[float, float, float, float] | None = None
    if bbox:
        parts = [p.strip() for p in bbox.split(",")]
        if len(parts) != 4:
            raise HTTPException(status_code=400, detail="bbox must contain 4 comma-separated numbers: x0,y0,x1,y1")
        try:
            x0, y0, x1, y1 = (float(p) for p in parts)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="bbox coordinates must be numeric") from exc
        parsed_bbox = (x0, y0, x1, y1)

    try:
        import pymupdf  # type: ignore
    except ImportError as exc:
        raise HTTPException(status_code=501, detail="PyMuPDF is not installed") from exc

    with pymupdf.open(str(stored_path)) as pdf:
        if page_num < 1 or page_num > len(pdf):
            raise HTTPException(status_code=404, detail=f"Page {page_num} out of range (1..{len(pdf)})")
        page = pdf[page_num - 1]
        if parsed_bbox is not None:
            rect = pymupdf.Rect(*parsed_bbox)
            page.draw_rect(rect, color=(0.86, 0.15, 0.15), fill=(0.98, 0.80, 0.08), fill_opacity=0.25, width=2)
        pix = page.get_pixmap(dpi=110)
        png_bytes = pix.tobytes("png")

    return Response(content=png_bytes, media_type="image/png")

from fastapi import APIRouter

from app.core.config import settings
from app.extract.ocr import ocr_available

router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, str]:
    """Return service health status."""
    return {"status": "ok", "service": "nhai-dpr-backend"}


@router.get("/capabilities")
def capabilities() -> dict[str, bool]:
    """Return runtime feature capabilities (OCR is false when disabled or Tesseract is missing)."""
    return {"ocr": bool(settings.OCR_ENABLED and ocr_available())}

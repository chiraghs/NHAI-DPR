from fastapi import APIRouter, status

from app.models.dpr import DPRCreate, DPRSummary
from app.services.dpr_service import dpr_service

router = APIRouter()


@router.get("", response_model=list[DPRSummary])
def list_dprs() -> list[DPRSummary]:
    """Return placeholder DPR project summaries."""
    return dpr_service.list_dprs()


@router.post("", response_model=DPRSummary, status_code=status.HTTP_201_CREATED)
def create_dpr(payload: DPRCreate) -> DPRSummary:
    """Create a placeholder DPR entry."""
    return dpr_service.create_dpr(payload)

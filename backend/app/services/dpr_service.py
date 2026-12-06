from uuid import uuid4

from app.models.dpr import DPRCreate, DPRSummary


class DPRService:
    """In-memory placeholder service for DPR records."""

    def __init__(self) -> None:
        self._items: list[DPRSummary] = [
            DPRSummary(
                id="dpr-001",
                corridor_code="NH-48-KA-04",
                title="6-Laning of Chitradurga–Davanagere Corridor",
                state="Karnataka",
                length_km=72.5,
                stage="Technical Review",
            ),
            DPRSummary(
                id="dpr-002",
                corridor_code="NH-44-TS-02",
                title="4-Lane Bypass & Grade Separator Package",
                state="Telangana",
                length_km=41.8,
                stage="Alignment Approved",
            ),
        ]

    def list_dprs(self) -> list[DPRSummary]:
        return list(self._items)

    def create_dpr(self, payload: DPRCreate) -> DPRSummary:
        record = DPRSummary(id=f"dpr-{uuid4().hex[:6]}", **payload.model_dump())
        self._items.append(record)
        return record


dpr_service = DPRService()

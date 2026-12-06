from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.ingest.classifier import classify_document
from app.observations.models import EvidenceItem, Observation, ReviewStatus

router = APIRouter()


class ReviewAction(BaseModel):
    status: ReviewStatus
    comment: str = ""


class ClassifyRequest(BaseModel):
    filename: str
    sample_text: str = ""


_SAMPLE_OBSERVATIONS: list[Observation] = [
    Observation(
        id="OBS-0042",
        category="Technical schedule",
        severity="Major",
        title="Bridge chainage mismatch",
        finding="Schedule lists Minor Bridge at 45+200; GAD shows 45+320.",
        evidence=[
            EvidenceItem(
                doc="TechSchedule.pdf",
                page=4,
                ref="Table 2, row 7",
                value="45+200",
                bbox=[112.4, 340.0, 298.6, 358.2],
            ),
            EvidenceItem(
                doc="GAD_12.pdf",
                page=1,
                ref="Title block",
                value="45+320",
                bbox=[410.0, 680.5, 535.2, 702.0],
            ),
        ],
        requirement="NHAI/IRC reference, clause",
        suggested_action="Reconcile with survey; correct the schedule or drawing.",
        confidence=0.93,
        status="Pending officer review",
    ),
    Observation(
        id="OBS-0043",
        category="BOQ & Estimate",
        severity="Critical",
        title="BOQ line-item arithmetic mismatch",
        finding="Item 4.02 (DBM): 12,400 cum × ₹8,450 = ₹10,47,80,000, but stated amount is ₹11,47,80,000.",
        evidence=[
            EvidenceItem(
                doc="BOQ_Civil.pdf",
                page=11,
                ref="Item 4.02, row 14",
                value="qty=12400, rate=8450, amount=114780000",
                bbox=[72.0, 412.0, 520.0, 430.0],
            )
        ],
        requirement="MoRTH / NHAI BOQ Arithmetic Check",
        suggested_action="Recalculate line-item amount and revise BOQ abstract.",
        confidence=0.99,
        status="Pending officer review",
    ),
    Observation(
        id="OBS-0044",
        category="Chainage",
        severity="Minor",
        title="Chainage gap between segments",
        finding="Gap of 150.0 m between Package-I end (24+500) and Package-II start (24+650).",
        evidence=[
            EvidenceItem(doc="MainReport_Ch2.pdf", page=8, ref="Table 2.1", value="24+500", bbox=[90.0, 210.0, 220.0, 226.0]),
            EvidenceItem(doc="MainReport_Ch2.pdf", page=8, ref="Table 2.1", value="24+650", bbox=[90.0, 230.0, 220.0, 246.0]),
        ],
        requirement="NHAI DPR Continuous Chainage",
        suggested_action="Document chainage equation for existing ROB approach.",
        confidence=0.96,
        status="Pending officer review",
    ),
]


@router.get("", response_model=list[Observation])
def list_observations() -> list[Observation]:
    """Return machine-generated observations for officer review."""
    return _SAMPLE_OBSERVATIONS


@router.post("/{obs_id}/review", response_model=Observation)
def review_observation(obs_id: str, action: ReviewAction) -> Observation:
    """Update officer review status for an observation."""
    for obs in _SAMPLE_OBSERVATIONS:
        if obs.id == obs_id:
            obs.status = action.status
            return obs
    raise HTTPException(status_code=404, detail=f"Observation {obs_id} not found")


@router.post("/classify")
def classify_uploaded_doc(payload: ClassifyRequest) -> dict[str, str]:
    """Classify a DPR document by filename and sample text."""
    return {"filename": payload.filename, "category": classify_document(payload.filename, payload.sample_text)}

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.db import db
from app.ingest.classifier import classify_document
from app.observations.models import EvidenceItem, Observation, Requirement, ReviewStatus

router = APIRouter()
_DEFAULT_PROJECT_ID = "DEMO-NH-48-KA-04"


class ReviewAction(BaseModel):
    status: ReviewStatus
    comment: str = ""
    actor: str = "officer"


class ClassifyRequest(BaseModel):
    filename: str
    sample_text: str = ""


# DEMO DATA ONLY — not derived from any restricted NHAI DPR document.
_DEMO_OBSERVATIONS: list[Observation] = [
    Observation(
        id="DEMO-0001",
        category="Technical schedule",
        severity="Major",
        severity_basis="DEMO DATA: Set to Major because chainage mismatch exceeds configured 25 m tolerance.",
        title="[DEMO DATA] Bridge chainage mismatch",
        finding="Schedule lists Minor Bridge at 45+200; GAD shows 45+320.",
        evidence=[
            EvidenceItem(
                doc="DEMO_TechSchedule.pdf",
                page=4,
                chapter="Structures Schedule",
                ref="Table 2, row 7",
                value="45+200",
                bbox=[112.4, 340.0, 298.6, 358.2],
            ),
            EvidenceItem(
                doc="DEMO_GAD_12.pdf",
                page=1,
                chapter="Title Block",
                ref="Title block",
                value="45+320",
                bbox=[410.0, 680.5, 535.2, 702.0],
            ),
        ],
        requirement=Requirement(
            type="pending_verification",
            text="Clause reference pending verification",
            source_ref=None,
            verified=False,
        ),
        suggested_action="Reconcile with survey; correct the schedule or drawing.",
        confidence=0.93,
        status="Pending officer review",
        generated_by="rule",
    ),
    Observation(
        id="DEMO-0002",
        category="BOQ & Estimate",
        severity="Critical",
        severity_basis="DEMO DATA: Set to Critical because line-item discrepancy exceeds Rs. 50 lakh threshold.",
        title="[DEMO DATA] BOQ line-item arithmetic mismatch",
        finding="Item 4.02 (DBM): 12,400 cum × ₹8,450 = ₹10,47,80,000, but stated amount is ₹11,47,80,000.",
        evidence=[
            EvidenceItem(
                doc="DEMO_BOQ_Civil.pdf",
                page=11,
                chapter="Bituminous Works",
                ref="Item 4.02, row 14",
                value="qty=12400, rate=8450, amount=114780000",
                bbox=[72.0, 412.0, 520.0, 430.0],
            )
        ],
        requirement=Requirement(
            type="internal_consistency",
            text="BOQ line-item arithmetic (qty × rate = amount)",
            source_ref="XL-001",
            verified=False,
        ),
        suggested_action="Recalculate line-item amount and revise BOQ abstract.",
        confidence=0.99,
        status="Pending officer review",
        generated_by="rule",
    ),
]


def _ensure_seeded() -> None:
    if not db.list_observations():
        db.save_observations(_DEFAULT_PROJECT_ID, [o.model_dump() for o in _DEMO_OBSERVATIONS])


@router.get("", response_model=list[Observation])
def list_observations(project_id: str | None = None) -> list[Observation]:
    """Return machine-generated observations for officer review."""
    _ensure_seeded()
    return [Observation(**row) for row in db.list_observations(project_id=project_id)]


@router.get("/audit")
def get_audit_log(project_id: str | None = None) -> list[dict]:
    """Return officer review audit log entries."""
    return db.list_audit_log(project_id=project_id)


@router.post("/{obs_id}/review", response_model=Observation)
def review_observation(obs_id: str, action: ReviewAction) -> Observation:
    """Update officer review status and record audit log entry (no DPR-level approve/reject)."""
    _ensure_seeded()
    updated = db.update_observation_status(obs_id, action.status, action.comment, action.actor)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Observation {obs_id} not found")
    return Observation(**updated)


@router.post("/classify")
def classify_uploaded_doc(payload: ClassifyRequest) -> dict[str, str]:
    """Classify a DPR document by filename and sample text."""
    return {"filename": payload.filename, "category": classify_document(payload.filename, payload.sample_text)}

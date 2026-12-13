from typing import Literal

from pydantic import BaseModel, Field

Severity = Literal["Critical", "Major", "Minor", "Advisory"]
ReviewStatus = Literal["Pending officer review", "Accepted", "Rejected", "Edited"]


class EvidenceItem(BaseModel):
    doc: str
    page: int = Field(..., ge=1)
    ref: str | None = None
    value: str
    bbox: list[float] | None = None
    doc_id: str | None = None
    extraction_method: str = "native"
    ocr_confidence: float | None = None


class Observation(BaseModel):
    id: str
    category: str
    severity: Severity
    title: str
    finding: str
    evidence: list[EvidenceItem]
    requirement: str
    suggested_action: str
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    status: ReviewStatus = "Pending officer review"
    notice: str = "Machine-generated, for officer review."
    extraction_method: str = "native"

from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

Severity = Literal["Critical", "Major", "Minor", "Advisory"]
ReviewStatus = Literal["Pending officer review", "Accepted", "Rejected", "Edited"]
RequirementType = Literal[
    "internal_consistency",
    "cross_document",
    "code_clause",
    "pending_verification",
]
GeneratedBy = Literal["rule", "llm"]


class Requirement(BaseModel):
    type: RequirementType
    text: str
    source_ref: str | None = None
    verified: bool = False


class EvidenceItem(BaseModel):
    doc: str
    page: int = Field(..., ge=1)
    chapter: str = "not identified"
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
    severity_basis: str = ""
    title: str
    finding: str
    evidence: list[EvidenceItem]
    requirement: Requirement
    suggested_action: str
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    status: ReviewStatus = "Pending officer review"
    generated_by: GeneratedBy = "rule"
    notice: str = "Machine-generated, for officer review."
    extraction_method: str = "native"

    @model_validator(mode="before")
    @classmethod
    def _coerce_legacy_requirement(cls, data: Any) -> Any:
        if isinstance(data, dict) and isinstance(data.get("requirement"), str):
            raw_req = data["requirement"].strip()
            if "pending" in raw_req.lower() or "<fill" in raw_req.lower():
                data["requirement"] = {
                    "type": "pending_verification",
                    "text": "Clause reference pending verification",
                    "source_ref": None,
                    "verified": False,
                }
            elif "cross" in raw_req.lower() or "schedule" in raw_req.lower() or "alignment" in raw_req.lower():
                data["requirement"] = {
                    "type": "cross_document",
                    "text": raw_req,
                    "source_ref": None,
                    "verified": False,
                }
            else:
                data["requirement"] = {
                    "type": "internal_consistency",
                    "text": raw_req,
                    "source_ref": None,
                    "verified": False,
                }
        return data

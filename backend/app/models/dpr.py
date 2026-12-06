from pydantic import BaseModel, Field


class DPRCreate(BaseModel):
    """Payload for creating a DPR record."""

    corridor_code: str = Field(..., examples=["NH-48-PKG-IV"])
    title: str = Field(..., examples=["6-Laning of Chitradurga–Davanagere Section"])
    state: str = Field(..., examples=["Karnataka"])
    length_km: float = Field(..., gt=0, examples=[72.5])
    stage: str = Field(default="Draft DPR", examples=["Draft DPR"])


class DPRSummary(DPRCreate):
    """Summary representation of a DPR record."""

    id: str

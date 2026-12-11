from pydantic import BaseModel, Field


class Project(BaseModel):
    project_id: str
    name: str
    corridor_code: str
    state: str
    total_length_km: float = Field(..., gt=0)
    design_speed_kmph: float = Field(default=100.0, gt=0)
    terrain: str = "Plain"


class ChainageSegment(BaseModel):
    segment_id: str
    start_m: float
    end_m: float
    stated_length_m: float | None = None
    doc: str = "MainReport.pdf"
    page: int = 1
    ref: str | None = None
    bbox: list[float] | None = None


class Structure(BaseModel):
    structure_id: str
    structure_type: str
    chainage_m: float
    span_arrangement: str | None = None
    width_m: float | None = None
    skew_deg: float = 0.0
    vertical_clearance_m: float | None = None
    doc: str = "TechSchedule.pdf"
    page: int = 1
    ref: str | None = None
    bbox: list[float] | None = None


class BOQItem(BaseModel):
    code: str
    description: str
    unit: str
    qty: float
    rate: float
    amount: float
    doc: str = "BOQ.pdf"
    page: int = 1
    ref: str | None = None
    bbox: list[float] | None = None


class DesignParam(BaseModel):
    name: str
    value: float
    unit: str
    doc: str
    page: int = 1
    ref: str | None = None
    bbox: list[float] | None = None


class TrafficData(BaseModel):
    section: str
    aadt_pcu: float
    design_msa: float | None = None
    doc: str = "TrafficReport.pdf"
    page: int = 1
    ref: str | None = None
    bbox: list[float] | None = None

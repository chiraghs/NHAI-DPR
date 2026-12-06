from pathlib import Path
from typing import Literal

DocCategory = Literal[
    "report_chapter",
    "technical_schedule",
    "boq",
    "estimate",
    "drawing",
    "survey_investigation",
    "unknown",
]

_FILENAME_KEYWORDS: list[tuple[DocCategory, tuple[str, ...]]] = [
    ("boq", ("boq", "bill_of_quantities", "bill-of-quantities")),
    ("estimate", ("estimate", "cost", "abstract")),
    ("technical_schedule", ("schedule", "appendix", "annexure")),
    ("drawing", ("gad", "drawing", "plan_profile", "alignment", "dxf")),
    ("survey_investigation", ("survey", "traffic", "geotech", "soil", "hydrology")),
    ("report_chapter", ("chapter", "dpr", "main_report", "executive")),
]


def classify_document(filename: str, sample_text: str = "") -> DocCategory:
    """Classify a DPR document using filename and content heuristics."""
    lower_name = Path(filename).name.lower()
    for category, keywords in _FILENAME_KEYWORDS:
        if any(kw in lower_name for kw in keywords):
            return category

    lower_text = sample_text.lower()
    if "bill of quantities" in lower_text or "unit rate" in lower_text:
        return "boq"
    if "general arrangement drawing" in lower_text or "title block" in lower_text:
        return "drawing"
    if "schedule" in lower_text and "chainage" in lower_text:
        return "technical_schedule"
    return "unknown"

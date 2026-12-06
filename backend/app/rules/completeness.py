"""Mandatory NHAI DPR chapters, schedules, drawings, and annexures completeness check."""

from app.observations.models import Observation

MANDATORY_DPR_CATEGORIES = (
    "report_chapter",
    "technical_schedule",
    "boq",
    "estimate",
    "drawing",
    "survey_investigation",
)


def check_completeness(present_categories: set[str]) -> list[Observation]:
    """Flag missing mandatory NHAI DPR document categories."""
    observations: list[Observation] = []
    missing = [cat for cat in MANDATORY_DPR_CATEGORIES if cat not in present_categories]
    for idx, cat in enumerate(missing, start=1):
        observations.append(
            Observation(
                id=f"OBS-CMP-{idx:03d}",
                category="Completeness",
                severity="Critical",
                title=f"Missing mandatory DPR section: {cat}",
                finding=f"No uploaded document was classified under '{cat}'.",
                evidence=[],
                requirement="NHAI DPR Submission Checklist",
                suggested_action=f"Upload the missing '{cat}' package or verify document naming.",
            )
        )
    return observations

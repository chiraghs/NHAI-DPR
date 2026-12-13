"""Mandatory NHAI DPR chapters, schedules, drawings, and annexures completeness check."""

from app.observations.models import EvidenceItem, Observation, Requirement

MANDATORY_DPR_CATEGORIES = (
    "report_chapter",
    "technical_schedule",
    "boq",
    "estimate",
    "drawing",
    "survey_investigation",
)


def check_completeness(present_categories: set[str]) -> list[Observation]:
    """Flag missing mandatory NHAI DPR document categories with upload-manifest evidence."""
    observations: list[Observation] = []
    present_summary = ", ".join(sorted(present_categories)) or "none"
    missing = [cat for cat in MANDATORY_DPR_CATEGORIES if cat not in present_categories]
    for idx, cat in enumerate(missing, start=1):
        observations.append(
            Observation(
                id=f"OBS-CMP-{idx:03d}",
                category="Completeness",
                severity="Critical",
                severity_basis=f"Set to Critical because mandatory submission category '{cat}' is absent from upload manifest.",
                title=f"Missing mandatory DPR section: {cat}",
                finding=f"No uploaded document was classified under '{cat}'.",
                evidence=[
                    EvidenceItem(
                        doc="Upload Manifest",
                        page=1,
                        chapter="Submission Checklist",
                        ref="package_categories",
                        value=f"present=[{present_summary}], missing={cat}",
                    )
                ],
                requirement=Requirement(
                    type="internal_consistency",
                    text="NHAI DPR Submission Checklist",
                    verified=False,
                ),
                suggested_action=f"Upload the missing '{cat}' package or verify document naming.",
            )
        )
    return observations

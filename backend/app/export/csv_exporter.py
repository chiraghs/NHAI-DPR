import csv
from pathlib import Path

from app.observations.models import Observation


def export_observations_csv(observations: list[Observation], output_path: str) -> Path:
    """Export observations to a UTF-8 CSV file with review notice on every row."""
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "id",
        "severity",
        "severity_basis",
        "category",
        "title",
        "finding",
        "requirement_type",
        "requirement_text",
        "suggested_action",
        "confidence",
        "generated_by",
        "status",
        "notice",
    ]
    with target.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for obs in observations:
            writer.writerow(
                {
                    "id": obs.id,
                    "severity": obs.severity,
                    "severity_basis": obs.severity_basis,
                    "category": obs.category,
                    "title": obs.title,
                    "finding": obs.finding,
                    "requirement_type": obs.requirement.type,
                    "requirement_text": obs.requirement.text,
                    "suggested_action": obs.suggested_action,
                    "confidence": obs.confidence,
                    "generated_by": obs.generated_by,
                    "status": obs.status,
                    "notice": "Machine-generated, for officer review.",
                }
            )
    return target

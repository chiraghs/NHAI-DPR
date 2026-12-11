import csv
from pathlib import Path

from app.observations.models import Observation


def export_observations_csv(observations: list[Observation], output_path: str) -> Path:
    """Export observations to a UTF-8 CSV file."""
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "id",
        "severity",
        "category",
        "title",
        "finding",
        "requirement",
        "suggested_action",
        "confidence",
        "status",
        "notice",
    ]
    with target.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for obs in observations:
            writer.writerow({k: getattr(obs, k) for k in fieldnames})
    return target

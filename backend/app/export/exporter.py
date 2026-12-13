import json
from pathlib import Path

from app.observations.models import Observation


def export_observations_json(observations: list[Observation], output_path: str) -> Path:
    """Export observations to a structured JSON report with review notice."""
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "notice": "Machine-generated, for officer review.",
        "observations": [obs.model_dump() for obs in observations],
    }
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return target

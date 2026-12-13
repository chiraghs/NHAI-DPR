from pathlib import Path
from typing import Any

import yaml

from app.observations.models import Observation

_CLAUSES_PATH = Path(__file__).resolve().parents[1] / "knowledge" / "clauses.yaml"


def load_clause_library() -> dict[str, dict[str, Any]]:
    """Load versioned IRC/MoRTH clause references keyed by rule_id."""
    if not _CLAUSES_PATH.exists():
        return {}
    data = yaml.safe_load(_CLAUSES_PATH.read_text(encoding="utf-8")) or {}
    return {rule["rule_id"]: rule for rule in data.get("rules", []) if "rule_id" in rule}


def lookup_requirement(rule_id: str, fallback: str = "NHAI DPR Guidelines") -> str:
    """Resolve requirement string from the versioned YAML clause library.

    Returns 'Clause reference pending verification' whenever clauses.yaml holds a placeholder.
    """
    library = load_clause_library()
    entry = library.get(rule_id)
    if entry and entry.get("source"):
        source = str(entry["source"]).strip()
        if "<fill" in source.lower() or "<" in source and ">" in source:
            return "Clause reference pending verification"
        return source
    return fallback


def build_observations(raw_observations: list[Observation], prefix: str = "OBS") -> list[Observation]:
    """Deduplicate observations by (category, title, finding) and assign sequential IDs."""
    seen: set[tuple[str, str, str]] = set()
    final: list[Observation] = []
    counter = 1

    for obs in raw_observations:
        key = (obs.category, obs.title, obs.finding)
        if key in seen:
            continue
        seen.add(key)
        obs.id = f"{prefix}-{counter:04d}"
        final.append(obs)
        counter += 1

    return final

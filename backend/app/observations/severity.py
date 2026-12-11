from app.observations.models import Severity

_SEVERITY_ORDER: list[Severity] = ["Advisory", "Minor", "Major", "Critical"]


def compute_severity(
    default: Severity,
    *,
    deviation_ratio: float = 0.0,
    cost_impact_lakhs: float = 0.0,
    safety_relevant: bool = False,
) -> Severity:
    """Adjust default rule severity based on deviation magnitude, cost impact, and safety relevance."""
    idx = _SEVERITY_ORDER.index(default)
    if safety_relevant or cost_impact_lakhs >= 50.0 or deviation_ratio >= 0.25:
        idx = min(len(_SEVERITY_ORDER) - 1, idx + 1)
    return _SEVERITY_ORDER[idx]

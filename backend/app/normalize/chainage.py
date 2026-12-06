import re

_PLUS_OR_SLASH_RE = re.compile(
    r"^(?:km\s*)?(\d+)\s*[+/]\s*(\d+(?:\.\d+)?)\s*(?:m)?$",
    re.IGNORECASE,
)
_METRES_RE = re.compile(r"^(\d+(?:\.\d+)?)\s*m(?:etres?)?$", re.IGNORECASE)
_KM_ONLY_RE = re.compile(r"^(?:km\s*)?(\d+(?:\.\d+)?)\s*km$", re.IGNORECASE)


def parse_chainage_to_metres(raw: str) -> float:
    """Convert highway chainage formats (e.g. 'Km 12+450', '12/450', '12450 m') to metres."""
    cleaned = raw.strip().replace(",", "")
    if match := _PLUS_OR_SLASH_RE.match(cleaned):
        km = int(match.group(1))
        metres = float(match.group(2))
        return km * 1000.0 + metres
    if match := _METRES_RE.match(cleaned):
        return float(match.group(1))
    if match := _KM_ONLY_RE.match(cleaned):
        return float(match.group(1)) * 1000.0
    raise ValueError(f"Unrecognized chainage format: {raw!r}")


def format_chainage(metres: float) -> str:
    """Format metres back into canonical 'KK+MMM' chainage notation."""
    if metres < 0:
        raise ValueError("Chainage cannot be negative")
    km = int(metres // 1000)
    rem = metres % 1000
    if rem.is_integer():
        return f"{km}+{int(rem):03d}"
    return f"{km}+{rem:06.2f}"

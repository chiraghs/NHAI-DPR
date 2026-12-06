import re

_UNIT_ALIASES: dict[str, str] = {
    "m": "m",
    "mtr": "m",
    "mtrs": "m",
    "metre": "m",
    "metres": "m",
    "km": "km",
    "kms": "km",
    "mm": "mm",
    "cum": "m3",
    "m3": "m3",
    "m³": "m3",
    "sqm": "m2",
    "m2": "m2",
    "m²": "m2",
    "mt": "MT",
    "tonne": "MT",
    "tonnes": "MT",
    "kg": "kg",
    "nos": "Nos",
    "no": "Nos",
    "each": "Nos",
}


def normalize_unit(raw: str) -> str:
    """Normalize engineering measurement units to canonical symbols."""
    key = re.sub(r"\s+", "", raw.strip().lower())
    return _UNIT_ALIASES.get(key, raw.strip())


def parse_indian_number(raw: str) -> float:
    """Parse Indian-grouped or standard numeric strings (e.g. '12,34,567.50') to float."""
    cleaned = raw.strip().replace(",", "").replace(" ", "")
    if not cleaned:
        raise ValueError("Empty numeric string")
    return float(cleaned)

import re

_STRUCTURE_ALIASES: dict[str, str] = {
    "mnb": "Minor Bridge",
    "minor br": "Minor Bridge",
    "minor bridge": "Minor Bridge",
    "mjb": "Major Bridge",
    "major br": "Major Bridge",
    "major bridge": "Major Bridge",
    "rob": "Rail Over Bridge",
    "rail over bridge": "Rail Over Bridge",
    "rub": "Rail Under Bridge",
    "vup": "Vehicular Underpass",
    "vehicular underpass": "Vehicular Underpass",
    "lvup": "Light Vehicular Underpass",
    "pup": "Pedestrian Underpass",
    "cup": "Cattle Underpass",
    "box culvert": "Box Culvert",
    "pipe culvert": "Pipe Culvert",
    "hpc": "Hume Pipe Culvert",
    "flyover": "Flyover",
}


def normalize_structure_type(raw: str) -> str:
    """Map abbreviated or variant structure names to canonical NHAI structure types."""
    key = re.sub(r"[.\s]+", " ", raw.strip().lower()).strip()
    return _STRUCTURE_ALIASES.get(key, raw.strip())

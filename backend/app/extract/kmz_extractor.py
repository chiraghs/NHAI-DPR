import math
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6_371_000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def extract_kmz_alignment_lengths(kmz_path: str) -> list[dict[str, Any]]:
    """Extract LineString lengths (in metres) from a KMZ/KML file. Never logs coordinates."""
    path = Path(kmz_path)
    if not path.exists():
        return []

    xml_bytes: bytes | None = None
    if path.suffix.lower() == ".kmz":
        with zipfile.ZipFile(path, "r") as zf:
            kml_names = [n for n in zf.namelist() if n.lower().endswith(".kml")]
            if not kml_names:
                return []
            xml_bytes = zf.read(kml_names[0])
    else:
        xml_bytes = path.read_bytes()

    root = ET.fromstring(xml_bytes)
    results: list[dict[str, Any]] = []

    for placemark in root.iter():
        if not placemark.tag.endswith("Placemark"):
            continue
        name = "Unnamed Alignment"
        for child in placemark:
            if child.tag.endswith("name") and child.text and child.text.strip():
                name = child.text.strip()
                break

        total_m = 0.0
        has_line = False
        for elem in placemark.iter():
            if not elem.tag.endswith("LineString"):
                continue
            for sub in elem.iter():
                if sub.tag.endswith("coordinates") and sub.text:
                    pts: list[tuple[float, float]] = []
                    for token in sub.text.strip().split():
                        parts = token.split(",")
                        if len(parts) >= 2:
                            try:
                                lon, lat = float(parts[0]), float(parts[1])
                                pts.append((lat, lon))
                            except ValueError:
                                continue
                    for p1, p2 in zip(pts, pts[1:]):
                        total_m += _haversine_m(p1[0], p1[1], p2[0], p2[1])
                    if len(pts) >= 2:
                        has_line = True

        if has_line:
            results.append({"doc": path.name, "placemark": name, "length_m": total_m})

    return results

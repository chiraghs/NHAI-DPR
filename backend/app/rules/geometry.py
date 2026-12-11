from app.entities.models import DesignParam, Structure
from app.normalize.chainage import format_chainage
from app.observations.builder import lookup_requirement
from app.observations.models import EvidenceItem, Observation
from app.observations.severity import compute_severity


def check_geometry_params(
    params: list[DesignParam],
    structures: list[Structure] | None = None,
    *,
    min_horizontal_radius_m: float = 400.0,
    max_ruling_gradient_pct: float = 3.3,
    min_vup_clearance_m: float = 5.5,
) -> list[Observation]:
    """Check design parameters and structure clearances against IRC/NHAI thresholds."""
    observations: list[Observation] = []
    idx = 1

    for param in params:
        key = param.name.lower().strip()
        if key in {"minimum_horizontal_radius", "horizontal_radius"} and param.value < min_horizontal_radius_m:
            sev = compute_severity(
                "Major",
                deviation_ratio=(min_horizontal_radius_m - param.value) / min_horizontal_radius_m,
                safety_relevant=True,
            )
            observations.append(
                Observation(
                    id=f"OBS-GEO-{idx:03d}",
                    category="Geometry",
                    severity=sev,
                    title="Horizontal curve radius below design threshold",
                    finding=f"Horizontal radius {param.value} {param.unit} is below threshold {min_horizontal_radius_m} m.",
                    evidence=[
                        EvidenceItem(
                            doc=param.doc,
                            page=param.page,
                            ref=param.ref or param.name,
                            value=f"{param.value} {param.unit}",
                            bbox=param.bbox,
                        )
                    ],
                    requirement=lookup_requirement("GEO-001", "IRC:73 / IRC:SP:84"),
                    suggested_action="Increase curve radius or document speed-restricted transition.",
                )
            )
            idx += 1
        elif key in {"ruling_gradient", "gradient"} and param.value > max_ruling_gradient_pct:
            observations.append(
                Observation(
                    id=f"OBS-GEO-{idx:03d}",
                    category="Geometry",
                    severity="Major",
                    title="Gradient exceeds ruling limit",
                    finding=f"Gradient {param.value}% exceeds ruling limit {max_ruling_gradient_pct}%.",
                    evidence=[
                        EvidenceItem(
                            doc=param.doc,
                            page=param.page,
                            ref=param.ref or param.name,
                            value=f"{param.value}%",
                            bbox=param.bbox,
                        )
                    ],
                    requirement=lookup_requirement("GEO-002", "IRC:73 / IRC:SP:84"),
                    suggested_action="Flatten vertical profile or justify exceptional gradient.",
                )
            )
            idx += 1

    for st in structures or []:
        if (
            st.structure_type in {"Vehicular Underpass", "Light Vehicular Underpass"}
            and st.vertical_clearance_m is not None
            and st.vertical_clearance_m < min_vup_clearance_m
        ):
            observations.append(
                Observation(
                    id=f"OBS-STR-{idx:03d}",
                    category="Structures",
                    severity="Critical",
                    title="Underpass vertical clearance below minimum",
                    finding=(
                        f"{st.structure_type} ({st.structure_id}) at {format_chainage(st.chainage_m)} "
                        f"has vertical clearance {st.vertical_clearance_m} m (< {min_vup_clearance_m} m)."
                    ),
                    evidence=[
                        EvidenceItem(
                            doc=st.doc,
                            page=st.page,
                            ref=st.ref or st.structure_id,
                            value=f"{st.vertical_clearance_m} m",
                            bbox=st.bbox,
                        )
                    ],
                    requirement=lookup_requirement("STR-001", "IRC:5 / IRC:SP:84"),
                    suggested_action="Increase deck soffit elevation or depress cross-road profile.",
                )
            )
            idx += 1

    return observations

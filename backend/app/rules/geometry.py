"""Geometry, cross-section, and pavement rule checks (backed by knowledge/clauses.yaml)."""

from app.entities.models import DesignParam
from app.observations.models import Observation


def check_geometry_params(params: list[DesignParam]) -> list[Observation]:
    """Placeholder for IRC geometry & cross-section parameter checks."""
    _ = params
    return []

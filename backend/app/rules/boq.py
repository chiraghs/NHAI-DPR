from difflib import SequenceMatcher

try:
    from rapidfuzz import fuzz
except ImportError:
    fuzz = None  # type: ignore


def _similarity_score(a: str, b: str) -> float:
    if fuzz is not None:
        return float(fuzz.token_sort_ratio(a, b))
    return SequenceMatcher(None, sorted(a.split()), sorted(b.split())).ratio() * 100.0

from app.entities.models import BOQItem
from app.observations.models import EvidenceItem, Observation


def check_boq_items(
    items: list[BOQItem],
    amount_tolerance: float = 1.0,
    duplicate_threshold: float = 90.0,
) -> list[Observation]:
    """Check BOQ arithmetic (qty * rate == amount) and near-duplicate descriptions."""
    observations: list[Observation] = []
    obs_idx = 1

    for item in items:
        expected = item.qty * item.rate
        if abs(expected - item.amount) > amount_tolerance:
            observations.append(
                Observation(
                    id=f"OBS-BOQ-{obs_idx:03d}",
                    category="BOQ & Estimate",
                    severity="Major",
                    title="BOQ line-item arithmetic mismatch",
                    finding=(
                        f"Item {item.code}: {item.qty} × {item.rate:.2f} = {expected:,.2f}, "
                        f"but stated amount is {item.amount:,.2f}."
                    ),
                    evidence=[
                        EvidenceItem(
                            doc=item.doc,
                            page=item.page,
                            ref=item.ref or item.code,
                            value=f"qty={item.qty}, rate={item.rate}, amount={item.amount}",
                            bbox=item.bbox,
                        )
                    ],
                    requirement="MoRTH / NHAI BOQ Arithmetic Check",
                    suggested_action="Recalculate line-item amount and update BOQ subtotal.",
                )
            )
            obs_idx += 1

    for i, first in enumerate(items):
        for second in items[i + 1 :]:
            score = _similarity_score(first.description.lower(), second.description.lower())
            if score >= duplicate_threshold and first.unit == second.unit:
                observations.append(
                    Observation(
                        id=f"OBS-BOQ-{obs_idx:03d}",
                        category="BOQ & Estimate",
                        severity="Minor",
                        title="Potential duplicate BOQ item",
                        finding=(
                            f"Items {first.code} and {second.code} have {score:.0f}% description "
                            f"similarity with matching unit ({first.unit})."
                        ),
                        evidence=[
                            EvidenceItem(doc=first.doc, page=first.page, ref=first.ref or first.code, value=first.description, bbox=first.bbox),
                            EvidenceItem(doc=second.doc, page=second.page, ref=second.ref or second.code, value=second.description, bbox=second.bbox),
                        ],
                        requirement="NHAI BOQ Non-Duplication Check",
                        suggested_action="Confirm whether items belong to distinct packages or merge duplicates.",
                        confidence=round(score / 100.0, 2),
                    )
                )
                obs_idx += 1

    return observations

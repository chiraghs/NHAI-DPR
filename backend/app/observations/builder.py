from collections.abc import Callable
from pathlib import Path
from typing import Any

import yaml

from app.llm.grounding import verify_draft_grounding
from app.observations.models import Observation, Requirement

_CLAUSES_PATH = Path(__file__).resolve().parents[1] / "knowledge" / "clauses.yaml"


def load_clause_library() -> dict[str, dict[str, Any]]:
    """Load versioned IRC/MoRTH clause references keyed by rule_id."""
    if not _CLAUSES_PATH.exists():
        return {}
    data = yaml.safe_load(_CLAUSES_PATH.read_text(encoding="utf-8")) or {}
    return {rule["rule_id"]: rule for rule in data.get("rules", []) if "rule_id" in rule}


def lookup_requirement(rule_id: str, fallback: str = "Clause reference pending verification") -> Requirement:
    """Resolve a structured Requirement from clauses.yaml.

    Only returns type='code_clause' when verified=true in clauses.yaml.
    Otherwise returns type='pending_verification' without inventing clause numbers.
    """
    library = load_clause_library()
    entry = library.get(rule_id)
    if entry and entry.get("verified") is True and entry.get("source"):
        source = str(entry["source"]).strip()
        if "<fill" not in source.lower() and not ("<" in source and ">" in source):
            return Requirement(
                type="code_clause",
                text=source,
                source_ref=rule_id,
                verified=True,
            )
    return Requirement(
        type="pending_verification",
        text=fallback if fallback == "Clause reference pending verification" else "Clause reference pending verification",
        source_ref=None,
        verified=False,
    )


def maybe_reword_with_llm(obs: Observation, llm_fn: Callable[[str], str | None]) -> Observation:
    """Optionally reword an observation finding via LLM with strict grounding verification.

    Falls back to the rule-templated finding on any error or ungrounded numeric token.
    """
    evidence_texts = [f"{ev.doc} {ev.page} {ev.ref or ''} {ev.value}" for ev in obs.evidence]
    try:
        draft = llm_fn(obs.finding)
    except Exception:
        return obs
    if not draft or not draft.strip():
        return obs
    ok, _ungrounded = verify_draft_grounding(draft, evidence_texts)
    if not ok:
        return obs
    obs.finding = draft.strip()
    obs.generated_by = "llm"
    return obs


def build_observations(raw_observations: list[Observation], prefix: str = "OBS") -> list[Observation]:
    """Deduplicate observations, enforce provenance/severity_basis defaults, and assign sequential IDs."""
    seen: set[tuple[str, str, str]] = set()
    final: list[Observation] = []
    counter = 1

    for obs in raw_observations:
        key = (obs.category, obs.title, obs.finding)
        if key in seen:
            continue
        seen.add(key)
        obs.id = f"{prefix}-{counter:04d}"
        if not obs.severity_basis.strip():
            obs.severity_basis = (
                f"Set to {obs.severity} by deterministic rule ({obs.category}: {obs.title}) "
                f"using configured project tolerance."
            )
        obs.notice = "Machine-generated, for officer review."
        if not obs.generated_by:
            obs.generated_by = "rule"
        final.append(obs)
        counter += 1

    return final

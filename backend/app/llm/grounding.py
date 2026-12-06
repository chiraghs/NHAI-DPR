import re

_NUMBER_RE = re.compile(r"\b\d+(?:[.,+/]\d+)*\b")


def extract_numeric_tokens(text: str) -> set[str]:
    """Extract numeric and chainage-like tokens from text for grounding checks."""
    return {m.group(0) for m in _NUMBER_RE.finditer(text)}


def verify_draft_grounding(draft_text: str, evidence_texts: list[str]) -> tuple[bool, list[str]]:
    """Reject any LLM-drafted text containing numbers not found verbatim in evidence."""
    allowed_tokens: set[str] = set()
    for ev in evidence_texts:
        allowed_tokens.update(extract_numeric_tokens(ev))

    draft_tokens = extract_numeric_tokens(draft_text)
    ungrounded = sorted(token for token in draft_tokens if token not in allowed_tokens)
    return (len(ungrounded) == 0, ungrounded)

"""Bounded LLM prompt templates (4 permitted jobs only; no free-form rule decisions)."""

ENTITY_EXTRACTION_PROMPT = (
    "Extract only explicitly stated highway DPR entities into JSON matching the schema. "
    "Do not infer or invent any number, chainage, or unit.\n\nSource text:\n{source_text}"
)

SEMANTIC_MATCH_PROMPT = (
    "Match the following technical schedule item to the closest BOQ or drawing item. "
    "Return JSON with matched_id and confidence.\n\nSource:\n{source_item}\nCandidates:\n{candidates}"
)

OBSERVATION_WORDING_PROMPT = (
    "Rewrite this structured finding into one concise officer-review sentence. "
    "Use ONLY numbers present in the evidence list.\n\nFinding: {finding}\nEvidence: {evidence}"
)

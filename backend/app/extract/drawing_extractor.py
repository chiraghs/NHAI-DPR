"""Drawing / GAD extraction interface (PDF vector text, ezdxf, vision fallback)."""


def extract_drawing_callouts(drawing_path: str) -> dict[str, list[str]]:
    """Placeholder extractor for title-block data, chainage labels, and structure callouts."""
    return {"file": [drawing_path], "chainages": [], "callouts": []}

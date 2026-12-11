import json
import urllib.error
import urllib.request

from app.core.config import settings


def generate_local_llm(prompt: str, timeout_sec: float = 15.0) -> str | None:
    """Call local Ollama instance for bounded extraction/wording; returns None if unavailable."""
    if settings.LLM_PROVIDER.lower() != "ollama":
        return None

    url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate"
    payload = json.dumps(
        {
            "model": settings.LLM_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.0},
        }
    ).encode("utf-8")

    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("response")
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None

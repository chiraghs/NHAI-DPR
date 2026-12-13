from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    APP_NAME: str = "NHAI-DPR Review API"
    APP_ENV: str = "development"
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    DATA_DIR: Path = Path("data")
    DATABASE_PATH: Path = Path("data/nhai_dpr.sqlite3")
    UPLOAD_DIR: Path = Path("data/uploads")
    MAX_UPLOAD_MB: int = 100

    # Configurable rule tolerances (no magic numbers in rule modules)
    BOQ_AMOUNT_TOLERANCE: float = 1.0
    BOQ_DUPLICATE_THRESHOLD: float = 90.0
    RECAP_SUBTOTAL_TOLERANCE: float = 1.0
    CHAINAGE_TOLERANCE_M: float = 5.0
    TCS_CHAINAGE_TOLERANCE_M: float = 25.0
    TCS_LENGTH_TOLERANCE_M: float = 5.0
    CURVE_LENGTH_TOLERANCE_M: float = 0.5
    CURVE_TANGENT_TOLERANCE_M: float = 0.5
    ALIGNMENT_LENGTH_TOLERANCE_PCT: float = 2.0
    FORMULA_DOMINANCE_MIN_RATIO: float = 0.6

    # Optional local-only OCR (off by default)
    OCR_ENABLED: bool = False
    OCR_DPI: int = 200
    OCR_MIN_CONFIDENCE: int = 60
    OCR_MAX_PAGES_PER_FILE: int = 50
    OCR_LANG: str = "eng"

    LLM_PROVIDER: str = "ollama"
    LLM_MODEL: str = "qwen2.5:14b"
    OLLAMA_BASE_URL: str = "http://localhost:11434"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()

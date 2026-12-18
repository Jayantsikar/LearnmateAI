from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(ROOT_DIR / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = "development"
    CORS_ORIGINS: str = "http://localhost:5173"
    LLM_PROVIDER: str = "gemini"
    OCR_MODE: str = "gemini_vision"

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    RAG_TOP_K: int = 5
    RAG_SIMILARITY_THRESHOLD: float = 0.62

    SPEECH_PROVIDER: str = "edge_tts"  # edge_tts (free, zero key) | sarvam
    SARVAM_API_KEY: str = ""
    AUDIO_DIR: str = str(ROOT_DIR / "backend" / "uploads" / "audio")

    DATABASE_URL: str = f"sqlite+aiosqlite:///{ROOT_DIR / 'backend' / 'learnmate.db'}"
    UPLOAD_DIR: str = str(ROOT_DIR / "backend" / "uploads")
    GLOSSARY_PATH: str = str(ROOT_DIR / "data" / "glossary.json")

    MAX_UPLOAD_MB: int = 15

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    app_name: str = "Multi-Agent Career + Codebase RAG Platform"
    data_dir: Path = Path(os.getenv("DATA_DIR", "./data"))

    # fallback | openai | gemini | ollama
    llm_provider: str = os.getenv("LLM_PROVIDER", "fallback").lower().strip()

    # OpenAI
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    # Gemini
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    # Ollama / local
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3")
    ollama_timeout: float = float(os.getenv("OLLAMA_TIMEOUT", "120"))

    web_search_enabled: bool = os.getenv("WEB_SEARCH_ENABLED", "false").lower() == "true"
    allowed_origins: list[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
        object.__setattr__(self, "allowed_origins", [item.strip() for item in origins.split(",") if item.strip()])

        resolved = self.data_dir
        if not resolved.is_absolute():
            resolved = Path(__file__).resolve().parents[1] / resolved
        resolved.mkdir(parents=True, exist_ok=True)
        object.__setattr__(self, "data_dir", resolved)

    @property
    def store_path(self) -> Path:
        return self.data_dir / "documents.json"

    def effective_provider(self, override: str | None = None) -> str:
        provider = (override or self.llm_provider or "fallback").lower().strip()
        return provider if provider in {"fallback", "openai", "gemini", "ollama"} else "fallback"

    def provider_enabled(self, provider: str | None = None) -> bool:
        provider = self.effective_provider(provider)
        if provider == "openai":
            return bool(self.openai_api_key)
        if provider == "gemini":
            return bool(self.gemini_api_key)
        if provider == "ollama":
            return bool(self.ollama_model)
        return False

    def provider_status(self) -> dict[str, bool]:
        return {
            "fallback": True,
            "openai": bool(self.openai_api_key),
            "gemini": bool(self.gemini_api_key),
            "ollama": bool(self.ollama_model),
        }


settings = Settings()

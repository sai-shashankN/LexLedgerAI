from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _resolve_sqlite_path(raw_path: str) -> Path:
    path = Path(raw_path).expanduser()
    if not path.is_absolute():
        path = Path.cwd() / path
    return path.resolve()


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_version: str
    app_env: str
    app_host: str
    app_port: int
    log_level: str
    sqlite_path: Path
    qdrant_url: str | None
    qdrant_api_key: str | None
    qdrant_enabled: bool
    qdrant_collection: str
    qdrant_timeout_seconds: float
    embedding_provider: str
    embedding_model: str
    embedding_dim: int
    obsidian_vault_path: Path | None
    default_provider: str
    openrouter_api_key: str | None
    openrouter_model: str
    openrouter_base_url: str
    ollama_base_url: str | None
    ollama_model: str
    gemini_api_key: str | None
    gemini_model: str
    gemini_embedding_model: str

    @classmethod
    def from_env(cls) -> "Settings":
        qdrant_url = os.getenv("QDRANT_URL", "").strip() or None
        qdrant_enabled = _env_bool("QDRANT_ENABLED", bool(qdrant_url))

        return cls(
            app_name="LexLedgerAI",
            app_version="0.8.0-phase8",
            app_env=os.getenv("APP_ENV", "development"),
            app_host=os.getenv("APP_HOST", "0.0.0.0"),
            app_port=int(os.getenv("PORT") or os.getenv("APP_PORT", "8000")),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            sqlite_path=_resolve_sqlite_path(
                os.getenv("SQLITE_PATH", "./data/lexledgerai.db")
            ),
            qdrant_url=qdrant_url,
            qdrant_api_key=os.getenv("QDRANT_API_KEY", "").strip() or None,
            qdrant_enabled=qdrant_enabled,
            qdrant_collection=os.getenv(
                "QDRANT_COLLECTION", "lexledgerai_chunks"
            ).strip()
            or "lexledgerai_chunks",
            qdrant_timeout_seconds=float(os.getenv("QDRANT_TIMEOUT_SECONDS", "2.0")),
            embedding_provider=os.getenv(
                "EMBEDDING_PROVIDER", "ollama"
            ).strip()
            or "ollama",
            embedding_model=os.getenv("EMBEDDING_MODEL", "nomic-embed-text").strip()
            or "nomic-embed-text",
            embedding_dim=int(os.getenv("EMBEDDING_DIM", "768")),
            obsidian_vault_path=_resolve_optional_path(
                os.getenv("OBSIDIAN_VAULT_PATH", "").strip()
            ),
            default_provider=os.getenv("DEFAULT_PROVIDER", "ollama").strip() or "ollama",
            openrouter_api_key=os.getenv("OPENROUTER_API_KEY", "").strip() or None,
            openrouter_model=os.getenv(
                "OPENROUTER_MODEL", "openai/gpt-4o-mini"
            ).strip(),
            openrouter_base_url=os.getenv(
                "OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"
            )
            .strip()
            .rstrip("/"),
            ollama_base_url=(
                os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").strip().rstrip("/")
                or None
            ),
            ollama_model=os.getenv("OLLAMA_MODEL", "llama3.1").strip(),
            gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip() or None,
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-1.5-flash").strip(),
            gemini_embedding_model=os.getenv(
                "GEMINI_EMBEDDING_MODEL", "text-embedding-004"
            ).strip(),
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_env()


def _resolve_optional_path(raw_path: str) -> Path | None:
    if not raw_path:
        return None
    return _resolve_sqlite_path(raw_path)

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppSettings:
    """Configuración centralizada de infraestructura para ejecución local y Docker."""

    app_env: str = os.getenv("APP_ENV", "development")
    app_port: int = int(os.getenv("APP_PORT", "8000"))
    log_level: str = os.getenv("LOG_LEVEL", "info")
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://tcg_admin:tcg_secret_password_2026@localhost:5432/card_tcg_ia",
    )
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    catalog_cache_dir: Path = Path(os.getenv("CATALOG_CACHE_DIR", ".cache"))
    catalog_ttl_seconds: int = int(os.getenv("CATALOG_TTL_SECONDS", "86400"))
    pokemon_tcg_api_key: str | None = os.getenv("POKEMON_TCG_API_KEY") or None


def get_settings() -> AppSettings:
    return AppSettings()
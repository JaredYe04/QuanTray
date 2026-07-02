"""Application configuration via pydantic-settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_data_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "data" / "storage"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="QUANTRAY_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "QuanTray"
    api_host: str = "127.0.0.1"
    api_port: int = 8765
    data_dir: Path = Field(default_factory=_default_data_dir)
    database_url: str | None = Field(
        default=None,
        description="Optional SQLAlchemy URL; defaults to sqlite under data_dir/quantray.db",
    )
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:1420",
            "http://127.0.0.1:1420",
            "tauri://localhost",
        ]
    )
    initial_cash: float = 100_000.0
    commission_rate: float = 0.0002
    finnhub_api_key: str | None = Field(
        default=None,
        description="Optional Finnhub API key (60 calls/min free tier)",
    )
    secrets_file: Path = Field(
        default_factory=lambda: Path(__file__).resolve().parents[2] / "data" / "secrets.enc"
    )

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.secrets_file.parent.mkdir(parents=True, exist_ok=True)


class SecretsStore:
    """Placeholder for encrypted API key storage (broker, data providers)."""

    def __init__(self, secrets_file: Path) -> None:
        self._path = secrets_file

    def save_api_key(self, provider: str, api_key: str) -> None:
        # Placeholder: real encryption via cryptography Fernet in a future iteration.
        _ = (provider, api_key, self._path)

    def get_api_key(self, provider: str) -> str | None:
        _ = provider
        return None


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_dirs()
    return settings

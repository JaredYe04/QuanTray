"""Encrypted API key storage for broker credentials."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken


class KeyStore:
    """Fernet-encrypted storage for broker API credentials."""

    def __init__(self, secrets_file: Path, master_key: Optional[str] = None) -> None:
        self._path = secrets_file
        self._path.parent.mkdir(parents=True, exist_ok=True)
        key_material = master_key or os.getenv("QUANTRAY_MASTER_KEY")
        if key_material is None:
            key_file = self._path.parent / ".master_key"
            if key_file.exists():
                key_material = key_file.read_text(encoding="utf-8").strip()
            else:
                key_material = Fernet.generate_key().decode()
                key_file.write_text(key_material, encoding="utf-8")
        if isinstance(key_material, str):
            key_material = key_material.encode()
        self._fernet = Fernet(key_material)
        self._cache: dict[str, dict[str, str]] = {}
        self._load()

    def store_key(
        self,
        provider: str,
        api_key: str,
        secret_key: Optional[str] = None,
        **extra: str,
    ) -> None:
        """Store encrypted credentials for a broker provider."""
        entry: dict[str, str] = {"api_key": api_key}
        if secret_key is not None:
            entry["secret_key"] = secret_key
        entry.update(extra)
        self._cache[provider] = entry
        self._save()

    def get_key(self, provider: str) -> Optional[dict[str, str]]:
        """Retrieve decrypted credentials for a provider."""
        return self._cache.get(provider)

    def delete_key(self, provider: str) -> bool:
        if provider not in self._cache:
            return False
        del self._cache[provider]
        self._save()
        return True

    def list_providers(self) -> list[str]:
        return list(self._cache.keys())

    def _load(self) -> None:
        if not self._path.exists():
            self._cache = {}
            return
        try:
            payload = self._fernet.decrypt(self._path.read_bytes())
            self._cache = json.loads(payload.decode("utf-8"))
        except (InvalidToken, json.JSONDecodeError):
            self._cache = {}

    def _save(self) -> None:
        payload = json.dumps(self._cache).encode("utf-8")
        self._path.write_bytes(self._fernet.encrypt(payload))


def store_key(
    provider: str,
    api_key: str,
    secrets_file: Path,
    secret_key: Optional[str] = None,
    master_key: Optional[str] = None,
    **extra: str,
) -> None:
    """Convenience wrapper to store a broker key."""
    KeyStore(secrets_file, master_key).store_key(provider, api_key, secret_key, **extra)


def get_key(
    provider: str,
    secrets_file: Path,
    master_key: Optional[str] = None,
) -> Optional[dict[str, str]]:
    """Convenience wrapper to retrieve a broker key."""
    return KeyStore(secrets_file, master_key).get_key(provider)

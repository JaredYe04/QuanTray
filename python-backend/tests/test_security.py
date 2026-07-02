"""Tests for encrypted key storage."""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet

from quantray.security.keys import KeyStore, get_key, store_key


def test_store_and_retrieve_key(tmp_path: Path) -> None:
    secrets_file = tmp_path / "secrets.enc"
    master_key = Fernet.generate_key().decode()
    store_key("alpaca", "api-123", secrets_file, secret_key="sec-456", master_key=master_key)

    creds = get_key("alpaca", secrets_file, master_key=master_key)
    assert creds is not None
    assert creds["api_key"] == "api-123"
    assert creds["secret_key"] == "sec-456"


def test_keystore_list_and_delete(tmp_path: Path) -> None:
    secrets_file = tmp_path / "secrets.enc"
    master_key = Fernet.generate_key().decode()
    store = KeyStore(secrets_file, master_key=master_key)
    store.store_key("binance", "key-a", secret_key="secret-a")
    store.store_key("okx", "key-b", passphrase="pass-b")

    assert set(store.list_providers()) == {"binance", "okx"}
    assert store.delete_key("binance") is True
    assert store.get_key("binance") is None

    reloaded = KeyStore(secrets_file, master_key=master_key)
    assert reloaded.get_key("okx")["api_key"] == "key-b"

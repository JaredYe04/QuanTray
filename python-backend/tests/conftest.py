"""Shared pytest fixtures."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from quantray.api.server import create_app


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())

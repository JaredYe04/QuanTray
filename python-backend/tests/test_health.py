"""Health and account endpoint smoke tests."""

from __future__ import annotations


def test_health_check(client) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "QuanTray"
    assert "version" in payload


def test_get_account(client) -> None:
    response = client.get("/api/v1/account")
    assert response.status_code == 200
    payload = response.json()
    assert "cash_balance" in payload
    assert "total_asset" in payload


def test_list_strategies(client) -> None:
    response = client.get("/api/v1/strategies")
    assert response.status_code == 200
    strategies = response.json()
    assert isinstance(strategies, list)
    assert len(strategies) >= 7
    names = {item["name"] for item in strategies}
    assert "double_ma" in names
    assert "turtle" in names

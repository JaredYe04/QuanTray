"""Tests for Yahoo chart API client."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock, patch

from quantray.data.yahoo_chart import YahooChartClient
from quantray.models import Bar


def _sample_payload() -> dict:
    return {
        "chart": {
            "result": [
                {
                    "timestamp": [1717200000, 1717286400],
                    "indicators": {
                        "quote": [
                            {
                                "open": [170.0, 171.0],
                                "high": [172.0, 173.0],
                                "low": [169.0, 170.0],
                                "close": [171.0, 172.5],
                                "volume": [1_000_000, 1_200_000],
                            }
                        ]
                    },
                }
            ]
        }
    }


def test_yahoo_chart_parses_bars() -> None:
    client = YahooChartClient(min_interval_sec=0)
    mock_response = MagicMock()
    mock_response.json.return_value = _sample_payload()
    mock_response.raise_for_status = MagicMock()

    with patch("quantray.data.yahoo_chart.httpx.Client") as client_cls:
        http = MagicMock()
        http.get.return_value = mock_response
        client_cls.return_value.__enter__.return_value = http

        bars = client.download_bars(
            "AAPL",
            datetime(2024, 6, 1),
            datetime(2024, 6, 30),
            "1d",
        )

    assert len(bars) == 2
    assert isinstance(bars[0], Bar)
    assert bars[-1].close == 172.5
    assert bars[-1].symbol == "AAPL"

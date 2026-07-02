"""Technical indicator helpers for strategy plugins."""

from __future__ import annotations

from typing import Optional

from quantray.models import Bar


def ma(prices: list[float], period: int) -> list[Optional[float]]:
    """Simple moving average."""
    if period <= 0:
        raise ValueError("period must be positive")

    result: list[Optional[float]] = [None] * len(prices)
    if len(prices) < period:
        return result

    window_sum = sum(prices[:period])
    result[period - 1] = window_sum / period
    for i in range(period, len(prices)):
        window_sum += prices[i] - prices[i - period]
        result[i] = window_sum / period
    return result


def ema(prices: list[float], period: int) -> list[Optional[float]]:
    """Exponential moving average."""
    if period <= 0:
        raise ValueError("period must be positive")

    result: list[Optional[float]] = [None] * len(prices)
    if len(prices) < period:
        return result

    multiplier = 2.0 / (period + 1)
    seed = sum(prices[:period]) / period
    result[period - 1] = seed
    prev = seed
    for i in range(period, len(prices)):
        prev = (prices[i] - prev) * multiplier + prev
        result[i] = prev
    return result


def atr(bars: list[Bar], period: int) -> list[Optional[float]]:
    """Average true range."""
    if period <= 0:
        raise ValueError("period must be positive")

    result: list[Optional[float]] = [None] * len(bars)
    if len(bars) < 2:
        return result

    true_ranges: list[float] = []
    for i in range(1, len(bars)):
        high = bars[i].high
        low = bars[i].low
        prev_close = bars[i - 1].close
        true_ranges.append(max(high - low, abs(high - prev_close), abs(low - prev_close)))

    if len(true_ranges) < period:
        return result

    atr_value = sum(true_ranges[:period]) / period
    result[period] = atr_value
    for i in range(period, len(true_ranges)):
        atr_value = ((atr_value * (period - 1)) + true_ranges[i]) / period
        result[i + 1] = atr_value
    return result


def bollinger_bands(
    prices: list[float],
    period: int,
    std_dev: float = 2.0,
) -> tuple[list[Optional[float]], list[Optional[float]], list[Optional[float]]]:
    """Bollinger bands: middle, upper, lower."""
    middle = ma(prices, period)
    upper: list[Optional[float]] = [None] * len(prices)
    lower: list[Optional[float]] = [None] * len(prices)

    for i in range(len(prices)):
        if middle[i] is None or i + 1 < period:
            continue
        window = prices[i - period + 1 : i + 1]
        variance = sum((value - middle[i]) ** 2 for value in window) / period
        deviation = variance**0.5
        upper[i] = middle[i] + std_dev * deviation
        lower[i] = middle[i] - std_dev * deviation

    return middle, upper, lower


def donchian_channel(
    bars: list[Bar],
    period: int,
) -> tuple[list[Optional[float]], list[Optional[float]], list[Optional[float]]]:
    """Donchian channel: upper, middle, lower."""
    if period <= 0:
        raise ValueError("period must be positive")

    upper: list[Optional[float]] = [None] * len(bars)
    lower: list[Optional[float]] = [None] * len(bars)
    middle: list[Optional[float]] = [None] * len(bars)

    if len(bars) < period:
        return upper, middle, lower

    for i in range(period - 1, len(bars)):
        window = bars[i - period + 1 : i + 1]
        high = max(bar.high for bar in window)
        low = min(bar.low for bar in window)
        upper[i] = high
        lower[i] = low
        middle[i] = (high + low) / 2

    return upper, middle, lower

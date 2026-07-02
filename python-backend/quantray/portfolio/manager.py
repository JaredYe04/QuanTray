"""Portfolio state tracking for backtests and live trading."""

from __future__ import annotations

from datetime import datetime

from quantray.models import AccountInfo, OrderSide, Position, Trade


class PortfolioManager:
    """Tracks cash, positions, and equity curve across multiple symbols."""

    def __init__(self, initial_cash: float) -> None:
        self.initial_cash = initial_cash
        self.cash = initial_cash
        self._positions: dict[str, Position] = {}
        self.equity_curve: list[dict[str, float | datetime | str]] = []

    def update_on_trade(self, trade: Trade, mark_prices: dict[str, float] | None = None) -> None:
        """Apply a fill to cash and positions."""
        notional = trade.price * trade.volume
        if trade.side == OrderSide.BUY:
            self.cash -= notional + trade.commission
            self._add_position(trade.symbol, trade.volume, trade.price, trade.timestamp)
        else:
            self.cash += notional - trade.commission
            self._reduce_position(trade.symbol, trade.volume, trade.price, trade.timestamp)

        if mark_prices:
            self._refresh_unrealized_pnl(mark_prices)

    def get_positions(self) -> list[Position]:
        return list(self._positions.values())

    def get_position(self, symbol: str) -> Position | None:
        return self._positions.get(symbol)

    def get_account_info(self, mark_prices: dict[str, float], timestamp: datetime) -> AccountInfo:
        self._refresh_unrealized_pnl(mark_prices)
        positions_value = sum(
            pos.volume * mark_prices.get(pos.symbol, pos.avg_price)
            for pos in self._positions.values()
        )
        return AccountInfo(
            cash_balance=self.cash,
            total_asset=self.cash + positions_value,
            positions=self.get_positions(),
            timestamp=timestamp,
        )

    def record_equity(
        self,
        timestamp: datetime,
        mark_prices: dict[str, float],
        symbol: str | None = None,
    ) -> None:
        account = self.get_account_info(mark_prices, timestamp)
        self.equity_curve.append(
            {
                "timestamp": timestamp,
                "equity": account.total_asset,
                "cash": account.cash_balance,
                "symbol": symbol or "",
            }
        )

    def _add_position(self, symbol: str, volume: float, price: float, timestamp: datetime) -> None:
        existing = self._positions.get(symbol)
        if existing is None:
            self._positions[symbol] = Position(
                symbol=symbol,
                volume=volume,
                avg_price=price,
                updated_at=timestamp,
            )
            return

        total_volume = existing.volume + volume
        if total_volume <= 0:
            self._positions.pop(symbol, None)
            return

        existing.avg_price = (existing.avg_price * existing.volume + price * volume) / total_volume
        existing.volume = total_volume
        existing.updated_at = timestamp

    def _reduce_position(
        self, symbol: str, volume: float, price: float, timestamp: datetime
    ) -> None:
        existing = self._positions.get(symbol)
        if existing is None:
            return

        realized = (price - existing.avg_price) * volume
        existing.realized_pnl += realized
        existing.volume -= volume
        existing.updated_at = timestamp

        if existing.volume <= 1e-12:
            self._positions.pop(symbol, None)
        else:
            existing.pnl = 0.0

    def _refresh_unrealized_pnl(self, mark_prices: dict[str, float]) -> None:
        for symbol, position in self._positions.items():
            mark = mark_prices.get(symbol, position.avg_price)
            position.pnl = (mark - position.avg_price) * position.volume

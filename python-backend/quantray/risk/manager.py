"""Pre-trade and portfolio risk checks."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from quantray.models import AccountInfo, OrderRequest, RiskAction, RiskConfig


class RiskManager:
    """Enforces position, loss, and drawdown limits."""

    def __init__(self, config: Optional[RiskConfig] = None) -> None:
        self.config = config or RiskConfig()
        self._session_start_equity: Optional[float] = None
        self._peak_equity: Optional[float] = None

    def check_order(
        self,
        order: OrderRequest,
        portfolio: AccountInfo,
        mark_price: Optional[float] = None,
    ) -> list[RiskAction]:
        actions: list[RiskAction] = []
        price = order.price or mark_price
        if price is None:
            for position in portfolio.positions:
                if position.symbol == order.symbol:
                    price = position.avg_price
                    break
        if price is None:
            price = 1.0

        notional = order.volume * price
        if notional > self.config.max_order_size:
            actions.append(
                RiskAction(
                    action="block",
                    reason=f"Order notional {notional:.2f} exceeds max {self.config.max_order_size:.2f}",
                    symbol=order.symbol,
                    severity="critical",
                )
            )

        if portfolio.total_asset > 0:
            projected_position_value = self._projected_position_value(
                order, portfolio, price
            )
            position_pct = projected_position_value / portfolio.total_asset
            if position_pct > self.config.max_position_pct:
                actions.append(
                    RiskAction(
                        action="block",
                        reason=(
                            f"Position would be {position_pct:.1%} of portfolio, "
                            f"max {self.config.max_position_pct:.1%}"
                        ),
                        symbol=order.symbol,
                        severity="critical",
                    )
                )

            symbol_pct = projected_position_value / portfolio.total_asset
            if symbol_pct > self.config.max_single_symbol_pct:
                actions.append(
                    RiskAction(
                        action="alert",
                        reason=(
                            f"Single-symbol exposure {symbol_pct:.1%} exceeds "
                            f"limit {self.config.max_single_symbol_pct:.1%}"
                        ),
                        symbol=order.symbol,
                        severity="warning",
                    )
                )

        return actions

    def check_portfolio(
        self,
        portfolio: AccountInfo,
        equity_history: list[dict],
    ) -> list[RiskAction]:
        actions: list[RiskAction] = []
        equity = portfolio.total_asset

        if self._session_start_equity is None:
            self._session_start_equity = equity
        if self._peak_equity is None:
            self._peak_equity = equity

        self._peak_equity = max(self._peak_equity, equity)

        if self._session_start_equity > 0:
            daily_loss = (self._session_start_equity - equity) / self._session_start_equity
            if daily_loss >= self.config.max_daily_loss_pct:
                actions.append(
                    RiskAction(
                        action="force_close",
                        reason=(
                            f"Daily loss {daily_loss:.1%} reached limit "
                            f"{self.config.max_daily_loss_pct:.1%}"
                        ),
                        severity="critical",
                    )
                )
            elif daily_loss >= self.config.max_daily_loss_pct * 0.8:
                actions.append(
                    RiskAction(
                        action="alert",
                        reason=f"Daily loss {daily_loss:.1%} approaching limit",
                        severity="warning",
                    )
                )

        if self._peak_equity > 0:
            drawdown = (self._peak_equity - equity) / self._peak_equity
            if drawdown >= self.config.max_drawdown_pct:
                actions.append(
                    RiskAction(
                        action="force_close",
                        reason=(
                            f"Drawdown {drawdown:.1%} exceeded limit "
                            f"{self.config.max_drawdown_pct:.1%}"
                        ),
                        severity="critical",
                    )
                )
            elif drawdown >= self.config.max_drawdown_pct * 0.8:
                actions.append(
                    RiskAction(
                        action="alert",
                        reason=f"Drawdown {drawdown:.1%} approaching limit",
                        severity="warning",
                    )
                )

        if equity_history:
            actions.extend(self._check_equity_trend(equity_history))

        return actions

    def reset_session(self, equity: float) -> None:
        """Reset daily loss tracking at session start."""
        self._session_start_equity = equity
        self._peak_equity = equity

    def _projected_position_value(
        self,
        order: OrderRequest,
        portfolio: AccountInfo,
        price: float,
    ) -> float:
        current_volume = 0.0
        for position in portfolio.positions:
            if position.symbol == order.symbol:
                current_volume = position.volume
                break

        from quantray.models import OrderSide

        if order.side == OrderSide.BUY:
            new_volume = current_volume + order.volume
        else:
            new_volume = max(0.0, current_volume - order.volume)

        return new_volume * price

    def _check_equity_trend(self, equity_history: list[dict]) -> list[RiskAction]:
        actions: list[RiskAction] = []
        equities = [float(entry.get("equity", 0.0)) for entry in equity_history]
        if len(equities) < 2:
            return actions

        peak = equities[0]
        max_dd = 0.0
        for value in equities:
            peak = max(peak, value)
            if peak > 0:
                dd = (peak - value) / peak
                max_dd = max(max_dd, dd)

        if max_dd >= self.config.max_drawdown_pct:
            actions.append(
                RiskAction(
                    action="alert",
                    reason=f"Historical max drawdown {max_dd:.1%} at limit",
                    severity="warning",
                )
            )
        return actions

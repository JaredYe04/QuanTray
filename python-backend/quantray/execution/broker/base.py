"""Abstract broker adapter interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Optional

from quantray.models import AccountInfo, Order, OrderRequest, Position, Tick


class BaseBrokerAdapter(ABC):
    """Common interface for all broker integrations."""

    name: str = "base"

    @abstractmethod
    def place_order(self, order: OrderRequest) -> Order:
        """Submit an order to the broker."""

    @abstractmethod
    def cancel_order(self, order_id: str) -> Order:
        """Cancel an open order by broker order id."""

    @abstractmethod
    def get_order(self, order_id: str) -> Optional[Order]:
        """Fetch order state by broker order id."""

    @abstractmethod
    def get_positions(self) -> list[Position]:
        """Return current open positions."""

    @abstractmethod
    def get_account(self) -> AccountInfo:
        """Return account balances and positions snapshot."""

    @abstractmethod
    def subscribe_market_data(
        self,
        symbols: list[str],
        callback: Callable[[Tick], None],
    ) -> None:
        """Subscribe to live market data for the given symbols."""

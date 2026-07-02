"""Strategy discovery and hot-reload loader."""

from __future__ import annotations

import importlib
import inspect
import sys
from pathlib import Path
from typing import Type

from quantray.models import StrategyMeta
from quantray.strategy.base import BaseStrategy


class StrategyLoader:
    """Discover and load strategy plugins from a directory."""

    def __init__(self, strategies_dir: Path | str | None = None) -> None:
        if strategies_dir is None:
            strategies_dir = Path(__file__).resolve().parents[2] / "strategies"
        self.strategies_dir = Path(strategies_dir)
        self._modules: dict[str, str] = {}
        self._strategy_classes: dict[str, Type[BaseStrategy]] = {}
        self._discover()

    def _discover(self) -> None:
        self._modules.clear()
        self._strategy_classes.clear()

        if not self.strategies_dir.is_dir():
            return

        package_root = self.strategies_dir.parent
        package_name = "strategies"
        if str(package_root) not in sys.path:
            sys.path.insert(0, str(package_root))

        for path in sorted(self.strategies_dir.glob("*.py")):
            if path.name.startswith("_") or path.name == "__init__.py":
                continue

            module_name = f"{package_name}.{path.stem}"
            module = importlib.import_module(module_name)
            for _, obj in inspect.getmembers(module, inspect.isclass):
                if (
                    issubclass(obj, BaseStrategy)
                    and obj is not BaseStrategy
                    and obj.name
                ):
                    self._modules[obj.name] = module_name
                    self._strategy_classes[obj.name] = obj

    def reload(self) -> None:
        """Re-scan the strategies directory and hot-reload known modules."""
        for module_name in sorted(set(self._modules.values())):
            if module_name in sys.modules:
                importlib.reload(sys.modules[module_name])
        self._discover()

    def list_strategies(self) -> list[StrategyMeta]:
        """Return metadata for all discovered strategies."""
        return [
            StrategyMeta(
                name=strategy_cls.name,
                version=strategy_cls.version,
                description=strategy_cls.description,
                params=dict(strategy_cls.params),
            )
            for strategy_cls in self._strategy_classes.values()
        ]

    def load(self, name: str, params: dict | None = None) -> BaseStrategy:
        """Load a strategy instance by name, hot-reloading its module first."""
        if name not in self._strategy_classes:
            self.reload()
        if name not in self._strategy_classes:
            available = ", ".join(sorted(self._strategy_classes)) or "none"
            raise KeyError(f"Strategy '{name}' not found. Available: {available}")

        module_name = self._modules[name]
        module = importlib.reload(sys.modules[module_name])
        strategy_cls = self._get_strategy_class(module, name)
        self._strategy_classes[name] = strategy_cls
        return strategy_cls(params=params)

    @staticmethod
    def _get_strategy_class(module, name: str) -> Type[BaseStrategy]:
        for _, obj in inspect.getmembers(module, inspect.isclass):
            if (
                issubclass(obj, BaseStrategy)
                and obj is not BaseStrategy
                and obj.name == name
            ):
                return obj
        raise KeyError(f"Strategy class '{name}' not found in module '{module.__name__}'")

"""Alerting and audit logging for trading operations."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from quantray.models import AlertEvent, AuditLogEntry


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AlertManager:
    """Collects alerts and evaluates configurable thresholds."""

    def __init__(self) -> None:
        self._alerts: list[AlertEvent] = []
        self._thresholds: dict[str, float] = {}

    def set_threshold(self, key: str, value: float) -> None:
        self._thresholds[key] = value

    def get_threshold(self, key: str) -> Optional[float]:
        return self._thresholds.get(key)

    def get_thresholds(self) -> dict[str, float]:
        return dict(self._thresholds)

    def add_alert(
        self,
        level: str,
        category: str,
        message: str,
        details: Optional[dict[str, Any]] = None,
    ) -> AlertEvent:
        event = AlertEvent(
            id=str(uuid.uuid4()),
            timestamp=_utcnow(),
            level=level,
            category=category,
            message=message,
            details=details or {},
        )
        self._alerts.append(event)
        return event

    def get_alerts(
        self,
        level: Optional[str] = None,
        category: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> list[AlertEvent]:
        results = self._alerts
        if level is not None:
            results = [a for a in results if a.level == level]
        if category is not None:
            results = [a for a in results if a.category == category]
        if limit is not None:
            results = results[-limit:]
        return list(results)

    def clear_alerts(self) -> None:
        self._alerts.clear()

    def check_threshold(self, key: str, value: float) -> Optional[AlertEvent]:
        """Emit an alert when value crosses a configured threshold."""
        threshold = self._thresholds.get(key)
        if threshold is None:
            return None
        if value >= threshold:
            return self.add_alert(
                level="warning",
                category="threshold",
                message=f"{key} value {value:.4f} exceeded threshold {threshold:.4f}",
                details={"key": key, "value": value, "threshold": threshold},
            )
        return None


class AuditLogger:
    """Append-only audit log for all trading operations."""

    def __init__(self) -> None:
        self._entries: list[AuditLogEntry] = []

    def log(
        self,
        source: str,
        action: str,
        details: Optional[dict[str, Any]] = None,
    ) -> AuditLogEntry:
        entry = AuditLogEntry(
            timestamp=_utcnow(),
            source=source,
            action=action,
            details=details or {},
        )
        self._entries.append(entry)
        return entry

    def get_entries(
        self,
        source: Optional[str] = None,
        action: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> list[AuditLogEntry]:
        results = self._entries
        if source is not None:
            results = [e for e in results if e.source == source]
        if action is not None:
            results = [e for e in results if e.action == action]
        if limit is not None:
            results = results[-limit:]
        return list(results)

    def clear(self) -> None:
        self._entries.clear()

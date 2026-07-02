"""User layout persistence (featured order, etc.)."""

from __future__ import annotations

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from quantray.db.models import UserLayoutRow


class UserLayoutRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_list(self, key: str) -> list[str]:
        row = self._session.scalars(
            select(UserLayoutRow).where(UserLayoutRow.key == key)
        ).first()
        if row is None or not row.value:
            return []
        try:
            data = json.loads(row.value)
            return [str(s).upper() for s in data] if isinstance(data, list) else []
        except json.JSONDecodeError:
            return []

    def set_list(self, key: str, symbols: list[str]) -> list[str]:
        normalized = [s.upper() for s in symbols]
        row = self._session.scalars(
            select(UserLayoutRow).where(UserLayoutRow.key == key)
        ).first()
        payload = json.dumps(normalized)
        if row is None:
            self._session.add(UserLayoutRow(key=key, value=payload))
        else:
            row.value = payload
        self._session.commit()
        return normalized

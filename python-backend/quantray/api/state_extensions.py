"""Reference wiring for SA-3 data layer — merge into quantray.api.deps.AppState.

Example merge in deps.py::

    from quantray.api.state_extensions import init_data_layer

    class AppState:
        def __init__(self, settings: Settings) -> None:
            ...
            data = init_data_layer(settings)
            self.data_sync = data.data_sync
            self.session_factory = data.session_factory
            self.storage = DataStorage(
                settings.data_dir,
                downloader=self.downloader,
                sync_service=self.data_sync,
            )
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from sqlalchemy.orm import Session, sessionmaker

from quantray.config import Settings
from quantray.data.sync import DataSyncService, create_sync_service
from quantray.db.session import get_engine, init_db


@dataclass
class DataLayerState:
    data_sync: DataSyncService
    session_factory: Callable[[], Session]


def build_session_factory(settings: Settings) -> sessionmaker:
    init_db()
    engine = get_engine()
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)


def init_data_layer(settings: Settings) -> DataLayerState:
    """Initialize SQLite, seed instruments, and construct DataSyncService."""
    session_factory = build_session_factory(settings)
    data_sync = create_sync_service(session_factory, settings.data_dir)
    return DataLayerState(data_sync=data_sync, session_factory=session_factory)

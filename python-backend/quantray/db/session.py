"""Database engine and session factory."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from quantray.config import get_settings

_engine = None
_SessionLocal = None


def get_engine():
    global _engine
    if _engine is None:
        settings = get_settings()
        if settings.database_url:
            url = settings.database_url
            connect_args = (
                {"check_same_thread": False} if url.startswith("sqlite") else {}
            )
        else:
            db_path = settings.data_dir / "quantray.db"
            db_path.parent.mkdir(parents=True, exist_ok=True)
            url = f"sqlite:///{db_path.as_posix()}"
            connect_args = {"check_same_thread": False}
        _engine = create_engine(url, connect_args=connect_args)

        @event.listens_for(_engine, "connect")
        def _set_sqlite_pragma(dbapi_conn, _):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return _engine


def get_session() -> Session:
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(bind=get_engine(), autoflush=False, autocommit=False)
    return _SessionLocal()


def init_db() -> None:
    from quantray.db.models import Base
    from quantray.db.migrate import run_migrations

    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    run_migrations(engine)

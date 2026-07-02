"""Lightweight SQLite schema migrations."""

from __future__ import annotations

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


def _column_names(engine: Engine, table: str) -> set[str]:
    insp = inspect(engine)
    return {col["name"] for col in insp.get_columns(table)}


def run_migrations(engine: Engine) -> None:
    """Apply additive migrations for existing databases."""
    with engine.begin() as conn:
        if "instruments" in inspect(engine).get_table_names():
            cols = _column_names(engine, "instruments")
            if "name_en" not in cols:
                conn.execute(text("ALTER TABLE instruments ADD COLUMN name_en VARCHAR(256) DEFAULT ''"))
            if "name_zh" not in cols:
                conn.execute(text("ALTER TABLE instruments ADD COLUMN name_zh VARCHAR(256) DEFAULT ''"))
            if "short_name" not in cols:
                conn.execute(text("ALTER TABLE instruments ADD COLUMN short_name VARCHAR(64) DEFAULT ''"))
            if "tags" not in cols:
                conn.execute(text("ALTER TABLE instruments ADD COLUMN tags TEXT DEFAULT '[]'"))
            # migrate legacy name -> name_en
            conn.execute(
                text(
                    "UPDATE instruments SET name_en = name "
                    "WHERE (name_en IS NULL OR name_en = '') AND name IS NOT NULL AND name != ''"
                )
            )

        if "sync_cursors" in inspect(engine).get_table_names():
            cols = _column_names(engine, "sync_cursors")
            if "earliest_ts" not in cols:
                conn.execute(text("ALTER TABLE sync_cursors ADD COLUMN earliest_ts DATETIME"))
            if "latest_ts" not in cols:
                conn.execute(text("ALTER TABLE sync_cursors ADD COLUMN latest_ts DATETIME"))
            if "bar_count" not in cols:
                conn.execute(text("ALTER TABLE sync_cursors ADD COLUMN bar_count INTEGER DEFAULT 0"))

        if "account_snapshots" in inspect(engine).get_table_names():
            cols = _column_names(engine, "account_snapshots")
            if "account_id" not in cols:
                conn.execute(
                    text("ALTER TABLE account_snapshots ADD COLUMN account_id INTEGER DEFAULT 1")
                )
                conn.execute(text("UPDATE account_snapshots SET account_id = 1 WHERE account_id IS NULL"))

        if "watchlist_items" in inspect(engine).get_table_names():
            cols = _column_names(engine, "watchlist_items")
            if "sort_order" not in cols:
                conn.execute(text("ALTER TABLE watchlist_items ADD COLUMN sort_order INTEGER DEFAULT 0"))
            if "pinned" not in cols:
                conn.execute(text("ALTER TABLE watchlist_items ADD COLUMN pinned BOOLEAN DEFAULT 0"))

"""Idempotent schema upgrades for every released Mreminder database."""

from datetime import datetime

from core.schedule import backfill_migration_next_run
from database.database import Database

DELIVERY_FIELDS = {
    "last_notified_at": "TEXT",
    "snoozed_until": "TEXT",
    "next_run_at": "TEXT",
    "weekday": "INTEGER",
}


class Migration:
    """Fill only missing fields, leaving existing delivery timestamps intact."""

    def __init__(self, db: Database) -> None:
        self._db = db

    def run(self) -> None:
        """Initialize new and pre-scheduling databases."""
        self.create_tasks_table()
        self.add_notification_columns()

    def create_tasks_table(self) -> None:
        """Use the same table and column types as version 1.0."""
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
                remind_at TEXT NOT NULL, repeat_type TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL, last_notified_at TEXT, snoozed_until TEXT,
                next_run_at TEXT NOT NULL, weekday INTEGER
            )
        """)

    def add_notification_columns(self) -> None:
        """Apply additions and backfill together or roll back the upgrade."""
        with self._db.connection:
            self._db.execute("BEGIN")
            columns = {r["name"] for r in self._db.execute("PRAGMA table_info(tasks)")}
            for name, kind in DELIVERY_FIELDS.items():
                if name not in columns:
                    self._db.execute(f"ALTER TABLE tasks ADD COLUMN {name} {kind}")
            rows = self._db.execute(
                "SELECT id, remind_at, repeat_type FROM tasks WHERE COALESCE(next_run_at, '') = ''"
            ).fetchall()
            now = datetime.now()
            self._db.executemany(
                "UPDATE tasks SET next_run_at = ?, weekday = ? WHERE id = ?",
                (
                    (
                        *backfill_migration_next_run(
                            now, r["remind_at"], r["repeat_type"]
                        ),
                        r["id"],
                    )
                    for r in rows
                ),
            )

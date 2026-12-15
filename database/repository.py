"""Map tasks to the original SQLite schema, with atomic writes."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, fields

from database.database import Database
from database.exceptions import TaskRepositoryError
from models.task import Task

COLUMNS = tuple(field.name for field in fields(Task))
INSERTABLE = tuple(name for name in COLUMNS if name != "id")
MUTABLE = tuple(name for name in INSERTABLE if name != "created_at")
SELECT = f"SELECT {', '.join(COLUMNS)} FROM tasks"
INSERT = f"INSERT INTO tasks ({', '.join(INSERTABLE)}) VALUES ({', '.join(':' + name for name in INSERTABLE)})"
UPDATE = (
    "UPDATE tasks SET "
    + ", ".join(f"{name} = :{name}" for name in MUTABLE)
    + " WHERE id = :id"
)


def _decode(row: sqlite3.Row) -> Task:
    values = dict(row)
    values["enabled"] = bool(values["enabled"])
    return Task(**values)


class TaskRepository:
    """Translate storage failures at a single boundary."""

    def __init__(self, db: Database) -> None:
        self._db = db

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        try:
            with self._db.connection as conn:
                yield conn
        except sqlite3.Error as exc:
            raise TaskRepositoryError(
                f"タスクの読み書きに失敗しました。\n{exc}"
            ) from exc

    def find_all(self) -> list[Task]:
        """Keep the stable legacy ordering."""
        with self._transaction() as conn:
            return [
                _decode(r) for r in conn.execute(SELECT + " ORDER BY remind_at, id")
            ]

    def find_by_id(self, task_id: int) -> Task | None:
        """Fetch a fresh copy, or None for a missing task."""
        with self._transaction() as conn:
            row = conn.execute(SELECT + " WHERE id = ?", (task_id,)).fetchone()
            return _decode(row) if row else None

    def create(self, task: Task) -> int:
        """Insert a reminder and return its persisted ID."""
        with self._transaction() as conn:
            key = conn.execute(INSERT, asdict(task)).lastrowid
            if key is None:
                raise TaskRepositoryError("タスクを登録できませんでした。")
            return key

    def update(self, task: Task) -> None:
        """Update all mutable columns in a single statement."""
        if task.id is None:
            raise ValueError("Task ID cannot be None for update")
        with self._transaction() as conn:
            if not conn.execute(UPDATE, asdict(task)).rowcount:
                raise TaskRepositoryError("対象のタスクが見つかりません。")

    def delete(self, task_id: int) -> None:
        """Delete the selected record only."""
        with self._transaction() as conn:
            conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))

    def mark_notified(self, task_id: int, notified_at: str) -> None:
        """Consume a pending snooze when the popup is displayed."""
        with self._transaction() as conn:
            conn.execute(
                "UPDATE tasks SET last_notified_at=?, snoozed_until=NULL WHERE id=?",
                (notified_at, task_id),
            )

    def snooze(self, task_id: int, snoozed_until: str) -> None:
        """Set a temporary override without moving the underlying schedule."""
        with self._transaction() as conn:
            conn.execute(
                "UPDATE tasks SET snoozed_until=? WHERE id=?", (snoozed_until, task_id)
            )

"""Own one thread-bound SQLite connection for the lifetime of the app."""

import sqlite3
from collections.abc import Iterable, Sequence
from pathlib import Path
from types import TracebackType
from typing import Any, Self

from core.app_paths import get_database_path


class Database:
    """Provide named rows and an explicit transaction boundary for repositories."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        path = get_database_path() if db_path is None else Path(db_path)
        path.parent.mkdir(exist_ok=True, parents=True)
        self.connection = sqlite3.connect(str(path))
        try:
            self.connection.row_factory = sqlite3.Row
            self.execute("PRAGMA foreign_keys = ON")
            self.execute("PRAGMA journal_mode = WAL")
        except sqlite3.Error:
            self.close()
            raise

    def execute(self, sql: str, parameters: Sequence[Any] = ()) -> sqlite3.Cursor:
        """Run a parameterized statement."""
        return self.connection.execute(sql, parameters)

    def executemany(
        self, sql: str, seq_of_parameters: Iterable[Sequence[Any]]
    ) -> sqlite3.Cursor:
        """Run one statement over a set of rows."""
        return self.connection.executemany(sql, seq_of_parameters)

    def commit(self) -> None:
        """Commit outstanding work."""
        self.connection.commit()

    def close(self) -> None:
        """Release the database handle."""
        self.connection.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

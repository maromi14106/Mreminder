"""Import an old portable SQLite file only for a new profile."""

import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile


class LegacyDatabaseMigrationError(Exception):
    """A legacy file could not be copied safely."""


def migrate_legacy_database(source_path: Path, destination_path: Path) -> bool:
    """Copy a consistent, verified snapshot including any uncheckpointed pages."""
    if destination_path.exists() or not source_path.is_file():
        return False
    try:
        destination_path.parent.mkdir(exist_ok=True, parents=True)
        with NamedTemporaryFile(
            dir=destination_path.parent, suffix=".tmp.db", delete_on_close=False
        ) as tmp:
            staged = Path(tmp.name)
            tmp.close()
            uri = source_path.resolve().as_uri() + "?mode=ro"
            with closing(sqlite3.connect(uri, uri=True)) as source, closing(
                sqlite3.connect(staged)
            ) as copy:
                source.backup(copy)
                check = copy.execute("PRAGMA quick_check").fetchone()
                if not check or check[0] != "ok":
                    raise LegacyDatabaseMigrationError(
                        "Database integrity check failed"
                    )
            if destination_path.exists():
                return False
            staged.replace(destination_path)
            return True
    except (sqlite3.Error, OSError) as exc:
        raise LegacyDatabaseMigrationError(
            f"Failed to move database file: {exc}"
        ) from exc

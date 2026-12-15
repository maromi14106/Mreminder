"""Stable profile paths shared with the original portable build."""

import os
from pathlib import Path

from core.version import APP_NAME

DATABASE_NAME = "mreminder.db"


def get_app_data_dir() -> Path:
    """Create the same user directory as 1.0 on first launch."""
    root = os.getenv("LOCALAPPDATA") or Path.home() / "AppData" / "Local"
    folder = Path(root, APP_NAME)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def get_database_path() -> Path:
    """Keep task data independent of the folder containing the binary."""
    return get_app_data_dir() / DATABASE_NAME

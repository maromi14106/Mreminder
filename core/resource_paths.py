"""Resource paths module."""

import sys
from pathlib import Path


def get_resource_path(relative_path: str | Path) -> Path:
    """Get absolute path to resource, works for dev and for PyInstaller."""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = Path(sys._MEIPASS)  # type: ignore
    except AttributeError:
        # We are not frozen, use project root.
        base_path = Path(__file__).resolve().parent.parent

    return base_path / relative_path

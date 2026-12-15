"""Resolve application resources for Python and PyInstaller."""

import sys
from pathlib import Path


def get_resource_path(relative_path: str | Path) -> Path:
    """Return an absolute path without relying on the launch directory."""
    return (
        Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
        / relative_path
    )

"""Tests for resource_paths module."""

import sys
from pathlib import Path

from core.resource_paths import get_resource_path


def test_get_resource_path_dev_mode(monkeypatch):
    """Test get_resource_path in development mode (no _MEIPASS)."""
    if hasattr(sys, "_MEIPASS"):
        monkeypatch.delattr(sys, "_MEIPASS")

    path = get_resource_path("assets/Mreminder.ico")

    # Path should be based on the project root (parent of core)
    # core/resource_paths.py -> parent is core -> parent is project root
    expected_base = Path(__file__).resolve().parent.parent
    assert path == expected_base / "assets/Mreminder.ico"


def test_get_resource_path_frozen_mode(monkeypatch):
    """Test get_resource_path in PyInstaller frozen mode."""
    monkeypatch.setattr(sys, "_MEIPASS", "/fake/meipass", raising=False)

    path = get_resource_path("assets/Mreminder.ico")
    assert path == Path("/fake/meipass/assets/Mreminder.ico")

"""Tests for TrayController."""

from unittest.mock import MagicMock
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon, QPixmap
import sys

from ui.tray.tray_controller import TrayController


@pytest.fixture(scope="session")
def app():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_close_hides_tray_icon(app, monkeypatch):
    # Use empty QIcon to trigger fallback
    controller = TrayController(QIcon())
    controller._tray_icon = MagicMock()
    controller._tray_icon.isVisible.return_value = True

    controller.close()

    controller._tray_icon.hide.assert_called_once()
    controller._tray_icon.setContextMenu.assert_called_once_with(None)


def test_tray_controller_uses_provided_icon(app, monkeypatch):
    # Create a dummy valid QIcon

    pixmap = QPixmap(16, 16)
    pixmap.fill()
    icon = QIcon(pixmap)

    assert not icon.isNull()

    controller = TrayController(icon)

    assert not controller._tray_icon.icon().isNull()


def test_tray_controller_fallback_icon(app, monkeypatch):
    # Empty QIcon triggers fallback to standard icon
    empty_icon = QIcon()
    assert empty_icon.isNull()

    controller = TrayController(empty_icon)

    assert not controller._tray_icon.icon().isNull()

"""One tray menu with the same quick times as the main window."""

from functools import partial

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMenu, QStyle, QSystemTrayIcon

from core.version import APP_NAME, APP_VERSION
from models.task import QUICK_TIMES
from ui.widgets.glyphs import symbol


class TrayController(QObject):
    """Connect desktop shell events to application commands."""

    show_requested = Signal()
    quit_requested = Signal()
    quick_add_requested = Signal(int)

    def __init__(self, icon: QIcon, parent: QObject | None = None) -> None:
        super().__init__(parent)
        if icon.isNull():
            icon = QApplication.style().standardIcon(
                QStyle.StandardPixmap.SP_ComputerIcon
            )
        self._tray_icon = QSystemTrayIcon(icon, self)
        self._tray_icon.setToolTip(f"{APP_NAME} v{APP_VERSION}")
        self._menu = QMenu()
        open_action = self._menu.addAction(QIcon(symbol("bell")), "開く")
        open_action.triggered.connect(self.show_requested.emit)
        self._menu.setDefaultAction(open_action)
        self._menu.addSeparator()
        for minutes, text in QUICK_TIMES.items():
            action = self._menu.addAction(
                QIcon(symbol("bolt")), f"クイック追加　{text}"
            )
            action.triggered.connect(partial(self._add, minutes))
        self._menu.addSeparator()
        self._menu.addAction(QIcon(symbol("exit")), "終了").triggered.connect(
            self.quit_requested.emit
        )
        self._tray_icon.activated.connect(self._on_activated)
        self._tray_icon.setContextMenu(self._menu)
        self._tray_icon.show()

    def _add(self, minutes: int, checked: bool = False) -> None:
        self.quick_add_requested.emit(minutes)

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_requested.emit()

    def close(self) -> None:
        """Detach the context menu and discard the shell icon."""
        self._tray_icon.hide()
        self._tray_icon.setContextMenu(None)

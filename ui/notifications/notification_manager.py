"""Stack independent notification windows without activating them."""

from collections.abc import Callable

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QGuiApplication

from models.task import Task
from ui.notifications.notification_popup import NotificationPopup

EDGE = 20
GAP = 10


class NotificationManager(QObject):
    """Keep the oldest popup accessible and queue overflow within the work area."""

    popup_completed = Signal(Task)
    popup_snoozed = Signal(Task)

    def __init__(self) -> None:
        super().__init__()
        self._popups: list[NotificationPopup] = []

    def close_all(self) -> None:
        """Release all popup references on exit."""
        while self._popups:
            popup = self._popups.pop()
            popup.close()
            popup.deleteLater()

    def is_showing(self, task_id: int | None) -> bool:
        """Count queued reminders too so retries cannot duplicate a popup."""
        return task_id is not None and any(p.task.id == task_id for p in self._popups)

    def show_task(self, task: Task) -> bool:
        """Create only one window for a given reminder."""
        if self.is_showing(task.id):
            return False
        popup = NotificationPopup(task)
        popup.completed.connect(self._on_popup_completed)
        popup.snoozed.connect(self._on_popup_snoozed)
        self._popups.append(popup)
        self._arrange(new=popup)
        return True

    def _on_popup_completed(self, task: Task) -> None:
        self._dismiss(task)
        self.popup_completed.emit(task)

    def _on_popup_snoozed(self, task: Task) -> None:
        self._dismiss(task)
        self.popup_snoozed.emit(task)

    def _dismiss(self, task: Task) -> None:
        for popup in self._popups:
            if popup.task.id == task.id:
                self._popups.remove(popup)
                popup.close()
                popup.deleteLater()
                self._arrange()
                break

    def reconcile(self, lookup: Callable[[int], Task | None]) -> None:
        """Discard obsolete schedules and update titles after an edit."""
        for popup in tuple(self._popups):
            key = popup.task.id
            current = lookup(key) if key is not None else None
            if (
                not current
                or not current.enabled
                or current.schedule != popup.task.schedule
            ):
                self._dismiss(popup.task)
            elif popup.task.title != current.title:
                popup.set_task(current)
        self._arrange()

    def _arrange(self, new: NotificationPopup | None = None) -> None:
        screen = QGuiApplication.primaryScreen()
        if not screen:
            return
        area = screen.availableGeometry()
        bottom = area.bottom() + 1 - EDGE
        for index, popup in enumerate(self._popups):
            top = bottom - popup.height()
            if index and top < area.top() + EDGE:
                popup.hide()
                continue
            popup.move(area.right() + 1 - EDGE - popup.width(), top)
            if popup is new or not popup.isVisible():
                popup.show()
                popup.raise_()
            bottom = top - GAP

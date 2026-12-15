"""A small non-activating reminder window."""

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPaintEvent
from PySide6.QtWidgets import QHBoxLayout, QSizePolicy, QVBoxLayout, QWidget

from core.schedule import parse_time
from models.task import Task
from ui.theme import BLUE, font
from ui.widgets.glyphs import button, icon_label, label

WIDTH = 350
HEIGHT = 161
INSET = 18


class NotificationPopup(QWidget):
    """An independent topmost tool that leaves keyboard focus in the active app."""

    completed = Signal(Task)
    snoozed = Signal(Task)

    def __init__(self, task: Task) -> None:
        super().__init__(
            None,
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(WIDTH, HEIGHT)
        self.setWindowTitle("Mreminder")
        body = QVBoxLayout(self)
        body.setContentsMargins(INSET, 14, INSET, 16)
        body.setSpacing(6)
        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(icon_label("ring", BLUE, 19))
        top.addWidget(label("Mreminder", "metric"))
        top.addStretch()
        self._time = label("", "hint")
        top.addWidget(self._time)
        body.addLayout(top)
        self._title = label("")
        self._title.setFont(font(17, bold=True))
        self._title.setWordWrap(True)
        self._title.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored
        )
        body.addWidget(self._title, 1)
        actions = QHBoxLayout()
        actions.setSpacing(10)
        snooze = button(" 5分後に再通知", "snooze")
        snooze.clicked.connect(self._on_snooze)
        finish = button(" 完了", "check", "primary")
        finish.clicked.connect(self._on_complete)
        actions.addWidget(snooze, 5)
        actions.addWidget(finish, 4)
        body.addLayout(actions)
        self.set_task(task)

    @property
    def task(self) -> Task:
        """Return the latest version associated with this window."""
        return self._task

    def set_task(self, task: Task) -> None:
        """Limit long reminders to two lines and keep the full accessible text."""
        self._task = task
        delayed = parse_time(task.snoozed_until)
        clock = delayed.strftime("%H:%M") if delayed else task.remind_at
        self._time.setText(f"{task.repeat_type}    {clock}")
        self._title.setAccessibleName(task.title)
        metrics = self._title.fontMetrics()
        width = WIDTH - INSET * 2
        first = metrics.elidedText(task.title, Qt.TextElideMode.ElideRight, width)
        if first != task.title:
            first = first.removesuffix("…")
            rest = task.title[len(first) :]
            first += "\n" + metrics.elidedText(rest, Qt.TextElideMode.ElideRight, width)
        self._title.setText(first)

    def paintEvent(self, event: QPaintEvent) -> None:
        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            fill = QLinearGradient(0, 0, self.width(), self.height())
            fill.setColorAt(0, QColor("#213553"))
            fill.setColorAt(1, QColor("#151e30"))
            p.setPen(QColor("#476188"))
            p.setBrush(fill)
            p.drawRoundedRect(
                QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 16, 16
            )

    def _on_complete(self) -> None:
        self.completed.emit(self._task)

    def _on_snooze(self) -> None:
        self.snoozed.emit(self._task)

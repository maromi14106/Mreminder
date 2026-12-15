"""The main window owns presentation state, never the SQLite connection."""

from datetime import datetime
from functools import partial

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QCloseEvent,
    QColor,
    QIcon,
    QKeySequence,
    QLinearGradient,
    QPainter,
    QPixmap,
    QShortcut,
)
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from core.schedule import pending_at
from database.exceptions import TaskRepositoryError
from models.task import QUICK_TIMES, WEEKDAYS, Task
from services.autostart_service import AutoStartService
from services.notification_sound_service import NotificationSoundService
from services.task_service import TaskService, merge_edit
from ui.dialogs.task_dialog import TaskDialog
from ui.theme import BLUE, SUBTLE
from ui.widgets.glyphs import button, glyph, icon_label, label, symbol
from ui.widgets.next_notice import NextNotice
from ui.widgets.task_table import TaskTable

MARGIN = 28
WINDOW_WIDTH = 952
WINDOW_HEIGHT = 708
MIN_WIDTH = 708
MIN_HEIGHT = 472
MINUTE_MS = 60_000
CENTER = Qt.AlignmentFlag.AlignCenter


def _brand() -> QLabel:
    size = 36
    image = QPixmap(size * 3, size * 3)
    image.setDevicePixelRatio(3)
    image.fill(Qt.GlobalColor.transparent)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        grad = QLinearGradient(0, 0, size, size)
        grad.setColorAt(0, QColor("#ade1ff"))
        grad.setColorAt(1, QColor("#7e9bff"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        p.drawRoundedRect(QRectF(0, 0, size, size), 11, 11)
        glyph(p, "ring", QRectF(6, 6, 24, 24), "#102348", 2)
    result = label("")
    result.setPixmap(image)
    return result


def _empty_state() -> QWidget:
    content = QWidget()
    col = QVBoxLayout(content)
    col.setAlignment(CENTER)
    col.setSpacing(8)
    image = QPixmap(336, 216)
    image.setDevicePixelRatio(3)
    image.fill(Qt.GlobalColor.transparent)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        for r, c in ((35, "#1b273e"), (28, "#22375a")):
            p.setBrush(QColor(c))
            p.drawEllipse(QPointF(56, 36), r, r)
        glyph(p, "bell", QRectF(39, 19, 34, 34), BLUE)
        for x, y, r in ((13, 48, 2), (95, 29, 2), (21, 14, 1.6), (85, 61, 1.5)):
            p.setBrush(QColor("#769de0"))
            p.drawEllipse(QPointF(x, y), r, r)
        glyph(p, "plus", QRectF(1, 19, 14, 14), BLUE, 2.5)
        glyph(p, "plus", QRectF(85, 5, 12, 12), BLUE, 2.5)
    mark = label("")
    mark.setPixmap(image)
    col.addWidget(mark, 0, CENTER)
    col.addSpacing(5)
    col.addWidget(label("タスクはまだありません", "section"), 0, CENTER)
    col.addWidget(
        label("「タスクを追加」から最初の通知を設定しましょう。", "hint"), 0, CENTER
    )
    return content


class MainWindow(QMainWindow):
    """A single overview shared by normal launch, tray and IPC activation."""

    schedule_changed = Signal()

    def __init__(
        self,
        task_service: TaskService,
        autostart_service: AutoStartService,
        sound_service: NotificationSoundService,
    ) -> None:
        super().__init__()
        self._task_service = task_service
        self._autostart_service = autostart_service
        self._sound_service = sound_service
        self._allow_close = False
        self._upcoming: datetime | None = None
        self._next_title = ""
        self.setWindowTitle("Mreminder")
        self.setMinimumSize(MIN_WIDTH, MIN_HEIGHT)
        self.resize(WINDOW_WIDTH, WINDOW_HEIGHT)
        page = QWidget()
        page.setObjectName("canvas")
        self.setCentralWidget(page)
        col = QVBoxLayout(page)
        col.setContentsMargins(MARGIN, 19, MARGIN, 24)
        col.setSpacing(0)
        col.addLayout(self._top_bar())
        col.addSpacing(19)
        self._status_next_notify = NextNotice()
        col.addWidget(self._status_next_notify)
        col.addSpacing(24)
        col.addLayout(self._commands())
        col.addSpacing(15)
        self._task_table = TaskTable()
        self._task_table.doubleClicked.connect(self._edit_task)
        self._task_table.edit_requested.connect(self._edit_task)
        self._task_table.delete_requested.connect(self._delete_task)
        panel = QFrame()
        panel.setObjectName("panel")
        listing = QVBoxLayout(panel)
        listing.setContentsMargins(1, 1, 1, 1)
        self._empty = _empty_state()
        listing.addWidget(self._task_table)
        listing.addWidget(self._empty)
        col.addWidget(panel, 1)
        for key, slot in (("Ctrl+N", self._add_task), ("Ctrl+,", self._show_settings)):
            QShortcut(QKeySequence(key), self).activated.connect(slot)
        for key, slot in (
            ("Delete", self._delete_task),
            ("Return", self._edit_task),
            ("F2", self._edit_task),
        ):
            shortcut = QShortcut(QKeySequence(key), self._task_table)
            shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
            shortcut.activated.connect(slot)
        self._clock = QTimer(self)
        self._clock.setSingleShot(True)
        self._clock.setTimerType(Qt.TimerType.PreciseTimer)
        self._clock.timeout.connect(self._tick)
        self.refresh_tasks()

    def _top_bar(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(_brand())
        row.addWidget(label("Mreminder", "brand"))
        row.addStretch()
        row.addWidget(icon_label("calendar", SUBTLE, 17))
        self._date = label("", "hint")
        row.addWidget(self._date)
        row.addSpacing(8)
        divider = QFrame()
        divider.setFixedSize(1, 19)
        divider.setObjectName("divider")
        row.addWidget(divider)
        settings = button(" 設定", "settings", "quiet")
        settings.setToolTip("設定  (Ctrl+,)")
        settings.clicked.connect(self._show_settings)
        row.addWidget(settings)
        return row

    def _commands(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(label("タスク一覧", "section"))
        self._status_task_count = label("0", "count")
        self._status_task_count.setAlignment(CENTER)
        self._status_task_count.setMinimumWidth(25)
        self._status_task_count.setFixedHeight(22)
        row.addWidget(self._status_task_count)
        row.addStretch()
        self._quick = button(" クイック追加    ", "bolt")
        arrow = icon_label("down", "#c2cfe5", 15)
        arrow.setParent(self._quick)
        arrow.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._quick.setFixedWidth(155)
        arrow.setFixedSize(15, 15)
        arrow.move(126, 11)
        arrow.show()
        self._quick_menu = QMenu(self._quick)
        for amount, name in QUICK_TIMES.items():
            action = self._quick_menu.addAction(QIcon(symbol("clock")), name)
            action.triggered.connect(partial(self.quick_add, amount))
        self._quick.setMenu(self._quick_menu)
        row.addWidget(self._quick)
        add = button(" タスクを追加", "plus", "primary", 19)
        add.setToolTip("タスクを追加  (Ctrl+N)")
        add.clicked.connect(self._add_task)
        row.addWidget(add)
        return row

    def _tick(self) -> None:
        """Advance relative date text without polling SQLite."""
        now = datetime.now()
        self._date.setText(
            f"{now.year}年{now.month}月{now.day}日（{WEEKDAYS[now.weekday()][0]}）"
        )
        self._status_next_notify.set_notice(now, self._upcoming, self._next_title)
        delay = MINUTE_MS - now.second * 1000 - now.microsecond // 1000
        self._clock.start(delay)

    def refresh_tasks(self) -> None:
        """Update the list, count and next notice as one snapshot."""
        try:
            now = datetime.now()
            tasks = self._task_service.load_tasks()
            self._upcoming = self._task_service.get_next_notification_at(now, tasks)
        except TaskRepositoryError as exc:
            QMessageBox.critical(self, "データベースエラー", str(exc))
            return
        self._next_title = next(
            (
                t.title
                for t in tasks
                if (at := pending_at(t, now)) and max(at, now) == self._upcoming
            ),
            "",
        )
        self._task_table.refresh(tasks)
        self._task_table.setVisible(bool(tasks))
        self._empty.setVisible(not tasks)
        self._status_task_count.setText(str(len(tasks)))
        self._tick()

    def _changed(self) -> None:
        self.refresh_tasks()
        self.schedule_changed.emit()

    def quick_add(self, minutes: int, checked: bool = False) -> None:
        """Use the same operation from the toolbar and the tray."""
        try:
            self._task_service.quick_add(minutes)
            self._changed()
        except (TaskRepositoryError, ValueError) as exc:
            QMessageBox.critical(self, "追加できませんでした", str(exc))

    def _add_task(self) -> None:
        self._edit(TaskDialog(self))

    def _edit_task(self) -> None:
        key = self._task_table.selected_task_id()
        if key is None:
            return
        try:
            task = self._task_service.get_task(key)
        except TaskRepositoryError as exc:
            QMessageBox.critical(self, "データベースエラー", str(exc))
            return
        if not task:
            self.refresh_tasks()
            QMessageBox.information(
                self, "情報", "選択されたタスクは削除されています。"
            )
            return
        self._edit(TaskDialog(self, task), task)

    def _edit(self, editor: TaskDialog, original: Task | None = None) -> None:
        try:
            if editor.exec() == QDialog.DialogCode.Accepted:
                draft = editor.get_task()
                if original is not None and original.id is not None:
                    latest = self._task_service.get_task(original.id)
                    if latest is not None:
                        draft = merge_edit(original, draft, latest)
                self._task_service.save_task(draft)
                self._changed()
        except (ValueError, TaskRepositoryError) as exc:
            QMessageBox.critical(self, "保存できませんでした", str(exc))
        finally:
            editor.deleteLater()

    def _delete_task(self) -> None:
        task = self._task_table.current_task()
        if task is None or task.id is None:
            return
        yes, no = QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.No
        title = self.fontMetrics().elidedText(
            task.title, Qt.TextElideMode.ElideRight, 350
        )
        if (
            QMessageBox.question(
                self, "削除の確認", f"「{title}」を削除しますか？", yes | no, no
            )
            == yes
        ):
            try:
                self._task_service.remove_task(task.id)
                self._changed()
            except TaskRepositoryError as exc:
                QMessageBox.critical(self, "データベースエラー", str(exc))

    def _show_settings(self) -> None:
        from ui.dialogs.settings_dialog import SettingsDialog

        dialog = SettingsDialog(self, self._autostart_service, self._sound_service)
        dialog.exec()
        dialog.deleteLater()

    def allow_close(self) -> None:
        """On explicit exit, stop the clock and close the top-level window."""
        self._allow_close = True
        self._clock.stop()
        self.close()

    def show_window(self) -> None:
        """Restore the UI even if it was minimized before the tray action."""
        self.refresh_tasks()
        if self.isMinimized():
            self.showNormal()
        else:
            self.show()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event: QCloseEvent) -> None:
        """The regular close button leaves scheduling active in the tray."""
        if self._allow_close:
            event.accept()
        else:
            event.ignore()
            self.hide()

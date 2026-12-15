"""Reminder editor with explicit recurrence and a live date preview."""

from dataclasses import replace
from datetime import datetime, timedelta

from PySide6.QtCore import QDate, QRectF, Qt, QTime
from PySide6.QtGui import QPainter, QPaintEvent
from PySide6.QtWidgets import (
    QButtonGroup,
    QCalendarWidget,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from core.schedule import calculate_initial_next_run, parse_time, truncate_to_minute
from models.task import ONCE, REPEATS, WEEKDAYS, WEEKLY, Task
from ui.dialogs.controls import Choice, DateField, Form, Switch
from ui.widgets.glyphs import button, glyph, label

DEFAULT_LEAD_MINUTES = 15
SEGMENTS = """
QPushButton {color: #aab8cf; background: #192130; border: 1px solid #2b364a; padding: 0 6px;}
QPushButton:checked {color: #bcd6ff; background: #233b62; border-color: #5e8edc;}
QPushButton:hover {border-color:#6b88b3;}
QPushButton:focus {border-color:#aecbff;}
"""


class TimeField(QTimeEdit):
    """Retain native keyboard and spin-box behaviour with legible chevrons."""

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        with QPainter(self) as painter:
            painter.translate(self.width() - 17, self.height() / 2)
            for _ in range(2):
                glyph(painter, "down", QRectF(-8, 1, 16, 16), "#b5c5dd", 2)
                painter.rotate(180)


class TaskDialog(Form):
    """Convert user-entered wall times into a new or edited task."""

    def __init__(self, parent: QWidget | None = None, task: Task | None = None) -> None:
        super().__init__(
            parent,
            "タスクを編集" if task else "タスクを追加",
            "pencil" if task else "bell",
            "保存する" if task else "追加する",
        )
        self._task = task
        self._result: Task | None = None
        default = datetime.now() + timedelta(minutes=DEFAULT_LEAD_MINUTES)
        original = parse_time(task.next_run_at) if task else None
        initial = original or default
        self._title_edit = QLineEdit(task.title if task else "")
        self._title_edit.setPlaceholderText("例  ミーティングの準備")
        self._title_edit.setAccessibleName("タイトル")
        self._title_edit.setClearButtonEnabled(True)
        self.body.addWidget(label("タイトル", "field"))
        self.body.addWidget(self._title_edit)
        self.body.addSpacing(7)
        self.body.addWidget(label("繰り返し", "field"))
        self._repeat = QButtonGroup(self)
        segments = QHBoxLayout()
        segments.setSpacing(6)
        mode = task.repeat_type if task and task.repeat_type in REPEATS else ONCE
        for index, name in enumerate(REPEATS):
            chip = button(name)
            chip.setStyleSheet(SEGMENTS)
            chip.setCheckable(True)
            chip.setChecked(mode == name)
            self._repeat.addButton(chip, index)
            segments.addWidget(chip, 1)
        self.body.addLayout(segments)
        self.body.addSpacing(7)
        dates = QHBoxLayout()
        dates.setSpacing(14)
        self._date_edit = DateField(QDate(initial.date()))
        self._date_edit.setAccessibleName("日付")
        self._date_edit.setCalendarPopup(True)
        self._date_edit.setDisplayFormat("yyyy/MM/dd (ddd)")
        calendar = self._date_edit.calendarWidget()
        calendar.setVerticalHeaderFormat(
            QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader
        )
        calendar.setFirstDayOfWeek(Qt.DayOfWeek.Monday)
        self._weekday_combo = Choice()
        self._weekday_combo.setAccessibleName("曜日")
        self._weekday_combo.addItems(WEEKDAYS)
        self._weekday_combo.setCurrentIndex(
            task.weekday
            if task and task.weekday in range(len(WEEKDAYS))
            else initial.weekday()
        )
        clock = (
            QTime.fromString(task.remind_at, "HH:mm") if task else QTime(initial.time())
        )
        self._time_edit = TimeField(clock if clock.isValid() else QTime(initial.time()))
        self._time_edit.setDisplayFormat("HH:mm")
        self._time_edit.setAccessibleName("通知時刻")
        self._date_field = self._field("日付", self._date_edit)
        self._day_field = self._field("曜日", self._weekday_combo)
        dates.addWidget(self._date_field, 3)
        dates.addWidget(self._day_field, 3)
        dates.addWidget(self._field("通知時刻", self._time_edit), 2)
        self.body.addLayout(dates)
        self.body.addSpacing(6)
        self._enabled_check = Switch("通知を有効にする")
        self._enabled_check.setChecked(task.enabled if task else True)
        self.body.addWidget(self._enabled_check)
        self._preview = label("", "hint")
        self.body.addWidget(self._preview)
        self._button_box.accepted.connect(self.accept)
        self._repeat.idClicked.connect(self._sync)
        self._weekday_combo.currentIndexChanged.connect(self._sync)
        self._date_edit.dateChanged.connect(self._sync)
        self._time_edit.timeChanged.connect(self._sync)
        self._enabled_check.toggled.connect(self._sync)
        self._sync()
        self._title_edit.setFocus()

    @staticmethod
    def _field(caption: str, control: QWidget) -> QWidget:
        field = QWidget()
        column = QVBoxLayout(field)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(8)
        column.addWidget(label(caption, "field"))
        column.addWidget(control)
        return field

    def _draft(self, now: datetime) -> Task:
        repeat = REPEATS[self._repeat.checkedId()]
        weekday = self._weekday_combo.currentIndex() if repeat == WEEKLY else None
        date = self._date_edit.date().toPython() if repeat == ONCE else now.date()
        clock = self._time_edit.time()
        when = datetime.combine(date, clock.toPython())
        hhmm = clock.toString("HH:mm")
        old = self._task
        stamp = now.isoformat()
        proposed = Task(
            None,
            self._title_edit.text().strip(),
            hhmm,
            repeat,
            self._enabled_check.isChecked(),
            stamp,
            stamp,
            weekday=weekday,
        )
        if old:
            proposed = replace(proposed, id=old.id, created_at=old.created_at)
            previous = parse_time(old.next_run_at)
            if (
                previous
                and repeat == old.repeat_type
                and hhmm == old.remind_at
                and weekday == old.weekday
                and (repeat != ONCE or previous.date() == date)
            ):
                return replace(
                    proposed,
                    next_run_at=old.next_run_at,
                    last_notified_at=old.last_notified_at,
                    snoozed_until=old.snoozed_until,
                )
        proposed.next_run_at = calculate_initial_next_run(now, when, repeat, weekday)
        return proposed

    def _sync(self) -> None:
        repeat = REPEATS[self._repeat.checkedId()]
        self._date_field.setVisible(repeat == ONCE)
        self._day_field.setVisible(repeat == WEEKLY)
        now = datetime.now()
        draft = self._draft(now)
        target = parse_time(draft.snoozed_until) or parse_time(draft.next_run_at)
        if not draft.enabled:
            note = "無効の間は通知されません。"
        elif target and target.utcoffset() is None and target > now:
            day = WEEKDAYS[target.weekday()][0]
            note = f"次の通知　{target.year}年{target.month}月{target.day}日（{day}）{target:%H:%M}"
        else:
            note = "通知時刻を過ぎています。"
        self._preview.setText(note)

    def accept(self) -> None:
        """Allow past one-offs only when the original schedule is untouched."""
        now = datetime.now()
        draft = self._draft(now)
        if not draft.title:
            QMessageBox.warning(self, "入力の確認", "タイトルを入力してください。")
            self._title_edit.setFocus()
            return
        changed = not self._task or self._task.schedule != draft.schedule
        if (
            draft.repeat_type == ONCE
            and changed
            and datetime.fromisoformat(draft.next_run_at) <= truncate_to_minute(now)
        ):
            QMessageBox.warning(self, "日時の確認", "未来の日時を指定してください。")
            self._date_edit.setFocus()
            return
        self._result = draft
        super().accept()

    def get_task(self) -> Task:
        """Keep the preview and the accepted timestamp identical at a minute boundary."""
        return self._result or self._draft(datetime.now())

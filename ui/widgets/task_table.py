"""A compact task list with keyboard navigation and per-reminder actions."""

from functools import partial
from html import escape

from PySide6.QtCore import QModelIndex, QPoint, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QMenu,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)

from core.schedule import parse_time
from models.task import DAILY, WEEKDAYS, WEEKLY, Task
from ui.theme import BLUE, DIM, GOLD, INK, LINE, MINT, SUBTLE, VIOLET, font
from ui.widgets.glyphs import button, glyph, label

COL_TITLE, COL_TIME, COL_REPEAT, COL_STATUS = range(4)
HEADINGS = ("タイトル", "時刻", "繰り返し", "状態")
TASK_ROLE = Qt.ItemDataRole.UserRole
ROW_HEIGHT = 64
HEADER_HEIGHT = 40
PAD = 16
ALIGN = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
ACTIONS = """
QPushButton {min-height: 28px; border: none; background: transparent; padding: 0; border-radius: 7px;}
QPushButton:hover, QPushButton:focus {background: #33435f;}
QPushButton#delete:hover, QPushButton#delete:focus {background: #64394d;}
"""


def _category(task: Task) -> tuple[str, str, str]:
    if not task.enabled:
        return "mute", DIM, "#252e3e"
    if task.snoozed_until:
        return "snooze", GOLD, "#3d342a"
    if task.repeat_type == DAILY:
        return "sun", MINT, "#193639"
    if task.repeat_type == WEEKLY:
        return "calendar", VIOLET, "#302c4b"
    return "clock", BLUE, "#203554"


class _Header(QHeaderView):
    """Draw fixed column labels with the same insets as their rows."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.setFixedHeight(HEADER_HEIGHT)
        self.setHighlightSections(False)
        self.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)

    def paintSection(self, p: QPainter, rect: QRect, logicalIndex: int) -> None:
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if logicalIndex in (COL_TITLE, COL_STATUS):
            clip = QPainterPath()
            left, right = (0, 14) if logicalIndex == COL_TITLE else (-14, 0)
            clip.addRoundedRect(QRectF(rect).adjusted(left, 0, right, 14), 13, 13)
            p.setClipPath(clip)
        p.fillRect(rect, QColor("#1c2535"))
        p.setPen(QColor(SUBTLE))
        p.setFont(font(13, bold=True))
        inset = PAD if logicalIndex == COL_TITLE else 4
        p.drawText(rect.adjusted(inset, 0, 0, 0), ALIGN, HEADINGS[logicalIndex])
        p.setPen(QColor(LINE))
        p.drawLine(rect.bottomLeft(), rect.bottomRight())
        p.restore()


class _Row(QStyledItemDelegate):
    """Use elided, plain text and keep the stored values accessible through Qt."""

    def paint(self, p: QPainter, opt: QStyleOptionViewItem, index: QModelIndex) -> None:
        task = index.siblingAtColumn(COL_TITLE).data(TASK_ROLE)
        if not task:
            return
        rect = opt.rect
        col = index.column()
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if opt.state & QStyle.StateFlag.State_Selected:
            p.fillRect(rect, QColor("#233854"))
        if index.row() < index.model().rowCount() - 1:
            p.setPen(QColor(LINE))
            p.drawLine(rect.bottomLeft(), rect.bottomRight())
        area = rect.adjusted(4, 0, -8, 0)
        p.setPen(QColor(INK if task.enabled else DIM))
        if col == COL_TITLE:
            icon, color, back = _category(task)
            box = QRectF(
                rect.left() + PAD, rect.top() + (rect.height() - 34) / 2, 34, 34
            )
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(back))
            p.drawRoundedRect(box, 10, 10)
            glyph(p, icon, box.adjusted(7, 7, -7, -7), color)
            p.setFont(font(15, bold=True))
            p.setPen(QColor(INK if task.enabled else DIM))
            area.setLeft(int(box.right()) + 13)
            title = p.fontMetrics().elidedText(
                task.title, Qt.TextElideMode.ElideRight, area.width()
            )
            p.drawText(area, ALIGN, title)
        elif col == COL_TIME:
            snooze = parse_time(task.snoozed_until) if task.enabled else None
            when = snooze or parse_time(task.next_run_at)
            clock = snooze.strftime("%H:%M") if snooze else task.remind_at
            p.setFont(font(17, latin=True, bold=True))
            if snooze:
                p.setPen(QColor(GOLD))
            if when and task.enabled:
                p.drawText(area.adjusted(0, -17, 0, 0), ALIGN, clock)
                p.setFont(font(12))
                p.setPen(QColor(SUBTLE))
                day = WEEKDAYS[when.weekday()][0]
                p.drawText(
                    area.adjusted(0, 23, 0, 0),
                    ALIGN,
                    f"{when.month}月{when.day}日（{day}）",
                )
            else:
                p.drawText(area, ALIGN, clock)
        elif col == COL_REPEAT:
            info = task.repeat_type
            if info == WEEKLY and task.weekday in range(len(WEEKDAYS)):
                info += f"  {WEEKDAYS[task.weekday][:2]}"
            p.setFont(font(14))
            p.setPen(QColor("#c1cce0" if task.enabled else DIM))
            p.drawText(area, ALIGN, info)
        p.restore()


class TaskTable(QTableWidget):
    """Retain the selection by task ID through refresh, reorder and removal."""

    edit_requested = Signal()
    delete_requested = Signal()

    def __init__(self) -> None:
        super().__init__(0, len(HEADINGS))
        self.setAccessibleName("タスク一覧")
        self._header = _Header(self)
        self.setHorizontalHeader(self._header)
        self._header.setSectionResizeMode(COL_TITLE, QHeaderView.ResizeMode.Stretch)
        self.setHorizontalHeaderLabels(HEADINGS)
        self.setItemDelegate(_Row(self))
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.verticalHeader().setDefaultSectionSize(ROW_HEIGHT)
        self.verticalHeader().hide()
        self.setCornerButtonEnabled(False)
        self.setShowGrid(False)
        self.setStyleSheet(
            "QTableWidget{background: transparent; border: none; outline: none;}"
        )
        self.setColumnWidth(COL_TIME, 116)
        self.setColumnWidth(COL_REPEAT, 118)
        self.setColumnWidth(COL_STATUS, 196)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._context_menu)

    def _context_menu(self, pos: QPoint) -> None:
        row = self.indexAt(pos).row()
        if row < 0:
            return
        self.selectRow(row)
        menu = QMenu(self)
        menu.addAction("編集", self.edit_requested.emit)
        menu.addAction("削除", self.delete_requested.emit)
        menu.exec(self.viewport().mapToGlobal(pos))
        menu.deleteLater()

    def _action(self, row: int, delete: bool, checked: bool = False) -> None:
        self.selectRow(row)
        if delete:
            self.delete_requested.emit()
        else:
            self.edit_requested.emit()

    def _controls(self, row: int, task: Task) -> QWidget:
        cell = QWidget()
        cell.setStyleSheet(ACTIONS)
        layout = QHBoxLayout(cell)
        layout.setContentsMargins(2, 0, 12, 0)
        layout.setSpacing(4)
        title, fg, bg = "有効", MINT, "#193637"
        if not task.enabled:
            title, fg, bg = "無効", "#a1aec3", "#293243"
        elif task.snoozed_until:
            title, fg, bg = "スヌーズ", GOLD, "#403427"
        badge = label("•  " + title)
        badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        badge.setFixedHeight(24)
        badge.setStyleSheet(
            f"color:{fg}; background:{bg}; font-size:12px; font-weight:600; border-radius:12px; padding:0 10px;"
        )
        layout.addWidget(badge)
        layout.addStretch()
        for name, caption in (("pencil", "編集"), ("trash", "削除")):
            delete = name == "trash"
            item = button("", name, "delete" if delete else "edit", 17)
            item.setFixedSize(QSize(32, 32))
            item.setAccessibleName(f"{task.title}を{caption}")
            item.setToolTip(caption)
            item.clicked.connect(partial(self._action, row, delete))
            layout.addWidget(item)
        return cell

    def refresh(self, tasks: list[Task]) -> None:
        """Replace the snapshots without losing scroll or keyboard selection."""
        selected = self.selected_task_id()
        scroll = self.verticalScrollBar()
        offset = scroll.value()
        self.setUpdatesEnabled(False)
        try:
            self.setRowCount(0)
            for task in tasks:
                self.add_task(task)
                if selected is not None and selected == task.id:
                    self.selectRow(self.rowCount() - 1)
            scroll.setValue(offset)
        finally:
            self.setUpdatesEnabled(True)

    def add_task(self, task: Task) -> None:
        """Expose four semantic columns independently of visual decoration."""
        row = self.rowCount()
        self.insertRow(row)
        values = [
            task.title,
            task.remind_at,
            task.repeat_type,
            "有効" if task.enabled else "無効",
        ]
        for col, value in enumerate(values):
            item = QTableWidgetItem(value)
            if col == COL_TITLE:
                item.setData(TASK_ROLE, task)
                item.setToolTip("<qt>" + escape(task.title) + "</qt>")
            elif col == COL_TIME:
                at = task.snoozed_until or task.next_run_at
                item.setToolTip(
                    (at or task.remind_at).replace("T", " ")
                    + f"  設定時刻 {task.remind_at}"
                )
            self.setItem(row, col, item)
        self.setCellWidget(row, COL_STATUS, self._controls(row, task))

    def current_task(self) -> Task | None:
        """Resolve the selected record, including keyboard-selected rows."""
        item = self.item(self.currentRow(), COL_TITLE)
        return item.data(TASK_ROLE) if item and item.isSelected() else None

    def selected_task_id(self) -> int | None:
        """Return the persistent key of the selection."""
        selected = self.current_task()
        return selected.id if selected else None

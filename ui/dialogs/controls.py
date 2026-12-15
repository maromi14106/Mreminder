"""Shared dialog geometry, buttons and accessible switch controls."""

from PySide6.QtCore import QPoint, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QVBoxLayout,
    QWidget,
)

from ui.theme import BLUE, INK, font
from ui.widgets.glyphs import glyph, icon_label, label

OK = QDialogButtonBox.StandardButton.Ok
CANCEL = QDialogButtonBox.StandardButton.Cancel
FORM_WIDTH = 452


def _arrow(field: QWidget) -> None:
    with QPainter(field) as painter:
        glyph(
            painter,
            "down",
            QRectF(field.width() - 24, field.height() / 2 - 8, 16, 16),
            "#b5c5dd" if field.isEnabled() else "#55637b",
            2,
        )


class Choice(QComboBox):
    """Combo box with an explicit indicator across Windows styles."""

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        _arrow(self)


class DateField(QDateEdit):
    """Show the calendar affordance even under a custom Qt palette."""

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        _arrow(self)


class Switch(QCheckBox):
    """Keep standard checkbox interaction and paint a switch beside the label."""

    def __init__(self, text: str) -> None:
        super().__init__(text)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(34)

    def sizeHint(self) -> QSize:
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 70, 36)

    def hitButton(self, pos: QPoint) -> bool:
        return self.rect().contains(pos)

    def paintEvent(self, event: QPaintEvent) -> None:
        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            midpoint = self.height() / 2
            p.setPen(QColor(INK))
            p.setFont(font(14, bold=True))
            p.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                self.text(),
            )
            x = self.width() - 44
            if self.hasFocus():
                p.setPen(QColor(BLUE))
                p.drawRoundedRect(QRectF(x - 3, midpoint - 14, 46, 28), 14, 14)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(BLUE if self.isChecked() else "#39465e"))
            p.drawRoundedRect(QRectF(x, midpoint - 11, 40, 22), 11, 11)
            p.setBrush(QColor("#132644" if self.isChecked() else "#d3dcec"))
            p.drawEllipse(QPointF(x + (29 if self.isChecked() else 11), midpoint), 8, 8)


class Form(QDialog):
    """A window-modal editor with consistent command order and margins."""

    def __init__(
        self, parent: QWidget | None, title: str, icon: str, confirm: str
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Mreminder")
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.setFixedWidth(FORM_WIDTH)
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 23, 26, 24)
        root.setSpacing(0)
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(icon_label(icon, BLUE, 24))
        row.addWidget(label(title, "dialogTitle"))
        row.addStretch()
        root.addLayout(row)
        root.addSpacing(22)
        self.body = QVBoxLayout()
        self.body.setSpacing(8)
        root.addLayout(self.body)
        root.addSpacing(19)
        line = QFrame()
        line.setObjectName("divider")
        line.setFixedHeight(1)
        root.addWidget(line)
        root.addSpacing(18)
        self._button_box = QDialogButtonBox(OK | CANCEL)
        for flag, text, role in ((CANCEL, "キャンセル", ""), (OK, confirm, "primary")):
            control = self._button_box.button(flag)
            control.setText(text)
            control.setObjectName(role)
            control.setCursor(Qt.CursorShape.PointingHandCursor)
            control.setMinimumWidth(77)
            control.setDefault(flag == OK)
        self._button_box.rejected.connect(self.reject)
        root.addWidget(self._button_box)

"""A compact, readable preview of the very next notification."""

from datetime import datetime
from html import escape
from math import ceil

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPaintEvent, QPixmap
from PySide6.QtWidgets import QLabel, QSizePolicy

from models.task import WEEKDAYS
from ui.theme import font
from ui.widgets.glyphs import glyph
from ui.widgets.landscape import HEIGHT, landscape

LEFT = 28
ALIGN = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter


def day_label(value: datetime, now: datetime) -> str:
    """Describe relative calendar days, including year changes."""
    days = (value.date() - now.date()).days
    if days in (0, 1):
        return ("今日", "明日")[days]
    year = f"{value.year}年" if value.year != now.year else ""
    return f"{year}{value.month}月{value.day}日（{WEEKDAYS[value.weekday()][0]}）"


class NextNotice(QLabel):
    """Keep a complete plain-text status for accessibility and a painted preview."""

    def __init__(self) -> None:
        super().__init__()
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setFixedHeight(HEIGHT)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self._background = QPixmap()
        self._now = datetime.now()
        self._when: datetime | None = None
        self._title = ""

    def set_notice(self, now: datetime, when: datetime | None, title: str) -> None:
        """Show the current time if no reminder is scheduled."""
        self._now, self._when, self._title = now, when, title
        status = (
            "なし"
            if not when
            else ("まもなく" if when <= now else when.strftime("%Y/%m/%d %H:%M"))
        )
        self.setText("次回通知：" + status)
        self.setAccessibleName(f"{self.text()} {title}")
        self.setToolTip(f"<qt>{self.text()}<br>{escape(title)}</qt>" if title else "")
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        """Fit long titles before the bright part of the landscape."""
        ratio = self.devicePixelRatioF()
        if (
            self._background.size() != self.size() * ratio
            or self._background.devicePixelRatio() != ratio
        ):
            self._background = landscape(self.size(), ratio)
        now, when = self._now, self._when
        shown = when or now
        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.drawPixmap(0, 0, self._background)
            glyph(p, "ring" if when else "clock", QRectF(LEFT, 23, 18, 18), "#a7caff")
            p.setFont(font(14, bold=True))
            p.setPen(QColor("#bdd7ff"))
            p.drawText(
                QRectF(LEFT + 26, 18, 175, 26),
                ALIGN,
                "次の通知" if when else "現在の時刻",
            )
            clock = shown.strftime("%H:%M")
            face = font(50, bold=True, latin=True)
            face.setLetterSpacing(face.SpacingType.AbsoluteSpacing, -1.5)
            p.setFont(face)
            p.setPen(QColor("#f8faff"))
            p.drawText(QRectF(LEFT - 2, 40, 190, 67), ALIGN, clock)
            if when:
                delta = ceil((when - now).total_seconds() / 60)
                note = day_label(when, now)
                if delta <= 1:
                    note = "まもなく"
                elif delta < 60:
                    note += f"  ·  あと{delta}分"
                x = LEFT + QFontMetrics(face).horizontalAdvance(clock) + 15
                p.setPen(QColor("#c9dbf7"))
                p.setFont(font(14, bold=True))
                p.drawText(QRectF(x, 68, 230, 28), ALIGN, note)
            p.setPen(QColor("#e9f2ff" if when else "#b7c9e7"))
            p.setFont(font(17 if when else 15, bold=bool(when)))
            width = int(self.width() * 0.54) - LEFT
            line = self._title if when else "次の通知はありません"
            shown_title = p.fontMetrics().elidedText(
                line, Qt.TextElideMode.ElideRight, width
            )
            p.drawText(QRectF(LEFT, 108, width, 39), ALIGN, shown_title)

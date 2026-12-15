"""Small, scalable outline icons drawn with Qt primitives."""

from functools import lru_cache
from math import cos, pi, sin

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)
from PySide6.QtWidgets import QLabel, QPushButton

from ui.theme import BLUE, SUBTLE

GRID = 24
SCALE = 3


def glyph(p: QPainter, name: str, box: QRectF, color: str, stroke: float = 1.8) -> None:
    """Paint a single symbol using a common 24-unit grid."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(box.topLeft())
    p.scale(box.width() / GRID, box.height() / GRID)
    p.setPen(
        QPen(
            QColor(color),
            stroke,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
    )
    p.setBrush(Qt.BrushStyle.NoBrush)

    def line(*coords: float) -> None:
        p.drawPolyline(
            QPolygonF([QPointF(x, y) for x, y in zip(coords[::2], coords[1::2])])
        )

    def circle(x: float, y: float, r: float) -> None:
        p.drawEllipse(QPointF(x, y), r, r)

    if name in ("bell", "ring", "mute"):
        path = QPainterPath(QPointF(4, 17))
        path.cubicTo(4, 15, 6, 15, 6, 10)
        path.lineTo(6, 9)
        path.cubicTo(6, 0.8, 18, 0.8, 18, 9)
        path.lineTo(18, 10)
        path.cubicTo(18, 15, 20, 15, 20, 17)
        path.closeSubpath()
        p.drawPath(path)
        p.drawArc(QRectF(9.5, 16, 5, 5), -150 * 16, 120 * 16)
        if name == "ring":
            for x, sign in [(2, -1), (22, 1)]:
                path = QPainterPath(QPointF(x, 9))
                path.quadTo(x, 6, x - 2 * sign, 4)
                p.drawPath(path)
        if name == "mute":
            line(3, 3, 21, 21)
    elif name == "plus":
        line(5, 12, 19, 12)
        line(12, 5, 12, 19)
    elif name == "pencil":
        line(4, 16, 16.5, 3.5, 20.5, 7.5, 8, 20, 3, 21, 4, 16)
        line(14, 6, 18, 10)
    elif name == "trash":
        line(3, 6, 21, 6)
        line(9, 6, 9, 3, 15, 3, 15, 6)
        line(5.5, 6, 6.5, 21, 17.5, 21, 18.5, 6)
        line(10, 10, 10, 17)
        line(14, 10, 14, 17)
    elif name == "calendar":
        p.drawRoundedRect(QRectF(3, 5, 18, 16), 2.5, 2.5)
        line(7.5, 3, 7.5, 7)
        line(16.5, 3, 16.5, 7)
        line(3, 10, 21, 10)
        line(7.5, 14, 9, 14)
        line(13, 14, 15, 14)
    elif name == "sun":
        circle(12, 12, 4.4)
        for k in range(8):
            a = k * pi / 4
            line(
                12 + 7.7 * cos(a), 12 + 7.7 * sin(a), 12 + 10 * cos(a), 12 + 10 * sin(a)
            )
    elif name in ("clock", "snooze"):
        if name == "snooze":
            p.drawArc(QRectF(2.8, 3.2, 17.8, 17.8), 90 * 16, 275 * 16)
            line(16, 3, 21, 3, 16, 8, 21, 8)
        else:
            circle(12, 12, 9.2)
        line(12, 7.5, 12, 12.4, 15, 14)
    elif name == "bolt":
        line(14, 2, 4, 14, 11, 14, 10, 22, 20, 10, 13, 10, 14, 2)
    elif name == "down":
        line(6, 9, 12, 15, 18, 9)
    elif name == "check":
        line(4, 12, 9.5, 17.5, 20, 6.5)
    elif name == "settings":
        circle(12, 12, 3.4)
        points = []
        for k in range(8):
            for shift, r in (
                (-0.5, 8),
                (-0.27, 8),
                (-0.17, 10.1),
                (0.17, 10.1),
                (0.27, 8),
            ):
                a = (k + shift) * pi / 4
                points.append(QPointF(12 + r * cos(a), 12 + r * sin(a)))
        p.drawPolygon(QPolygonF(points))
    elif name == "play":
        p.setBrush(QColor(color))
        p.drawPolygon(QPolygonF([QPointF(7, 4), QPointF(20, 12), QPointF(7, 20)]))
    elif name == "folder":
        line(2, 19, 2, 5, 9, 5, 11, 8, 21, 8, 21, 19, 2, 19)
        line(3, 11, 21, 11)
    elif name == "repeat":
        line(4, 10, 4, 6, 19, 6, 16, 3)
        line(19, 6, 16, 9)
        line(20, 14, 20, 18, 5, 18, 8, 21)
        line(5, 18, 8, 15)
    elif name == "list":
        p.drawRoundedRect(QRectF(4, 4, 16, 17), 2, 2)
        line(8, 9, 16, 9)
        line(8, 13, 16, 13)
        line(8, 17, 12, 17)
    elif name == "exit":
        p.drawArc(QRectF(3.5, 4, 17, 17), 125 * 16, 290 * 16)
        line(12, 2, 12, 12)
    p.restore()


@lru_cache(maxsize=64)
def symbol(name: str, color: str = SUBTLE, size: int = 18) -> QPixmap:
    """Cache high-resolution icons for use in labels and buttons."""
    image = QPixmap(size * SCALE, size * SCALE)
    image.fill(Qt.GlobalColor.transparent)
    image.setDevicePixelRatio(SCALE)
    with QPainter(image) as painter:
        glyph(painter, name, QRectF(0, 0, size, size), color)
    return image


def button(text: str, icon: str = "", role: str = "", size: int = 18) -> QPushButton:
    """Construct a labeled, keyboard-focusable command."""
    control = QPushButton(text)
    control.setObjectName(role)
    control.setCursor(Qt.CursorShape.PointingHandCursor)
    control.setAutoDefault(False)
    if icon:
        color = "#102440" if role == "primary" else "#c0cfe6"
        control.setIcon(QIcon(symbol(icon, color, size)))
        control.setIconSize(QSize(size, size))
    return control


def label(text: str, role: str = "") -> QLabel:
    """Use plain text even for titles containing markup."""
    result = QLabel()
    result.setTextFormat(Qt.TextFormat.PlainText)
    result.setText(text)
    result.setObjectName(role)
    return result


def icon_label(name: str, color: str = BLUE, size: int = 18) -> QLabel:
    """Return a decorative icon on a transparent background."""
    result = label("")
    result.setPixmap(symbol(name, color, size))
    return result

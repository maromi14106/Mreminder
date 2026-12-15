"""Resolution-independent twilight scenery for the schedule banner."""

from math import sin
from random import Random

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPixmap,
    QPolygonF,
    QRadialGradient,
)

HEIGHT = 164
WIDTH = 900
SHORE = 120
MOON_X = 709
MOON_Y = 47
RADIUS = 16
SEED = 411


def _gradient(start: float, end: float, *stops: tuple[float, str]) -> QBrush:
    ramp = QLinearGradient(0, start, 0, end)
    for pos, color in stops:
        ramp.setColorAt(pos, QColor(color))
    return QBrush(ramp)


def _shape(p: QPainter, color: str, *coords: float) -> None:
    p.setBrush(QColor(color))
    p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in zip(coords[::2], coords[1::2])]))


def _light(p: QPainter, x: float, y: float, radius: float, color: str) -> None:
    halo = QRadialGradient(QPointF(x, y), radius)
    halo.setColorAt(0, QColor(color))
    clear = QColor(color)
    clear.setAlpha(0)
    halo.setColorAt(1, clear)
    p.setBrush(halo)
    p.drawEllipse(QPointF(x, y), radius, radius)


def _pine(p: QPainter, x: float, y: float, height: float, color: str) -> None:
    """Tapered branch tiers share the trunk of a single spruce."""
    p.save()
    p.translate(x, y)
    p.scale(height / 40, height / 40)
    _shape(
        p,
        color,
        -1,
        1,
        -0.7,
        -6,
        -8,
        -4,
        -4,
        -11,
        -7,
        -9,
        -3,
        -17,
        -5,
        -15,
        -2,
        -23,
        -3.5,
        -22,
        -1,
        -30,
        -2,
        -29,
        0,
        -40,
        2,
        -28,
        1,
        -29,
        4,
        -21,
        2,
        -23,
        5,
        -15,
        3,
        -16,
        7,
        -8,
        4,
        -11,
        8,
        -5,
        1,
        -6,
        1,
        1,
    )
    p.restore()


def _sky(p: QPainter, rng: Random) -> None:
    p.fillRect(
        QRectF(0, 0, WIDTH, SHORE + 1),
        _gradient(
            0,
            SHORE,
            (0, "#172d63"),
            (0.39, "#455eac"),
            (0.68, "#9798d7"),
            (0.9, "#ffbca3"),
            (1, "#ffe6bd"),
        ),
    )
    _light(p, MOON_X, 64, 137, "#6682d9ff")
    for _ in range(112):
        x, y = rng.randrange(255, WIDTH), rng.randrange(1, 88)
        c = QColor("#e1f1ff")
        c.setAlpha(rng.randrange(55, 230))
        p.setBrush(c)
        r = rng.random() ** 3 * 0.84 + 0.28
        p.drawEllipse(QPointF(x, y), r, r)
    for x, y, r in (
        (537, 31, 3.2),
        (622, 55, 2),
        (775, 21, 2.5),
        (444, 55, 2.6),
        (840, 44, 1.8),
    ):
        _light(p, x, y, r * 3, "#6099ddff")
        _shape(
            p,
            "#eafaff",
            x - r,
            y,
            x - 0.5,
            y - 0.5,
            x,
            y - r * 1.3,
            x + 0.5,
            y - 0.5,
            x + r,
            y,
            x + 0.5,
            y + 0.5,
            x,
            y + r * 1.3,
            x - 0.5,
            y + 0.5,
        )
    for x, y in ((600, 16), (800, 45)):
        _shape(p, "#66c7e2ff", x, y, x - 40, y + 15, x - 1, y + 1)
    for r, alpha in ((72, "#68b5deff"), (40, "#79bdedff"), (24, "#bbbbedff")):
        _light(p, MOON_X, MOON_Y, r, alpha)
    p.setBrush(QColor("#fffbe9"))
    p.drawEllipse(QPointF(MOON_X, MOON_Y), 17, 17)
    for x, y, w in (
        (541, 68, 85),
        (716, 60, 44),
        (731, 64, 75),
        (633, 85, 69),
        (786, 77, 84),
        (471, 51, 41),
        (638, 75, 34),
    ):
        _shape(
            p,
            "#54cbd7ff",
            x,
            y,
            x + w * 0.35,
            y - 2,
            x + w * 0.5,
            y - 1.4,
            x + w * 0.6,
            y - 3,
            x + w,
            y - 1,
            x + w * 0.79,
            y + 0.3,
        )


def _mountains(p: QPainter, rng: Random) -> None:
    """Angular snow faces and successively darker ridges give the horizon depth."""
    _shape(
        p,
        "#8382bd",
        320,
        120,
        320,
        53,
        424,
        91,
        515,
        65,
        582,
        91,
        623,
        72,
        645,
        84,
        658,
        81,
        700,
        103,
        731,
        87,
        745,
        91,
        780,
        77,
        821,
        101,
        900,
        49,
        900,
        121,
    )
    _shape(p, "#b2a3cf", 623, 72, 621, 82, 617, 83, 615, 88, 611, 85, 596, 90)
    _shape(
        p,
        "#485d9f",
        275,
        121,
        275,
        83,
        391,
        54,
        429,
        67,
        478,
        38,
        503,
        63,
        520,
        57,
        537,
        75,
        560,
        64,
        571,
        66,
        587,
        52,
        602,
        69,
        609,
        68,
        650,
        94,
        665,
        96,
        688,
        112,
        719,
        121,
    )
    _shape(
        p,
        "#abb8eb",
        587,
        52,
        602,
        69,
        609,
        68,
        650,
        94,
        622,
        83,
        611,
        73,
        615,
        81,
        600,
        76,
        599,
        72,
        590,
        68,
        586,
        63,
        574,
        70,
    )
    _shape(p, "#6579bd", 587, 52, 581, 72, 568, 75, 543, 95, 560, 64, 572, 66)
    _shape(
        p,
        "#879de1",
        478,
        38,
        501,
        61,
        519,
        57,
        538,
        77,
        514,
        66,
        510,
        72,
        490,
        59,
        489,
        66,
        482,
        51,
        468,
        58,
    )
    _shape(
        p,
        "#525f9f",
        675,
        121,
        722,
        102,
        742,
        96,
        779,
        66,
        789,
        69,
        815,
        43,
        836,
        70,
        858,
        53,
        900,
        68,
        900,
        121,
    )
    _shape(
        p,
        "#939fe0",
        815,
        43,
        807,
        67,
        797,
        72,
        793,
        79,
        786,
        77,
        760,
        91,
        779,
        66,
        789,
        69,
    )
    _shape(p, "#657cc1", 815, 43, 826, 70, 845, 90, 814, 72, 807, 67)
    _shape(
        p, "#3c508d", 706, 121, 764, 99, 785, 95, 823, 77, 853, 81, 900, 44, 900, 121
    )
    _shape(
        p,
        "#293f79",
        206,
        122,
        260,
        63,
        320,
        76,
        386,
        70,
        443,
        82,
        480,
        74,
        575,
        94,
        619,
        99,
        678,
        119,
        715,
        121,
    )
    for x1, x2, h, slope in ((390, 645, 83, 0.16), (725, 900, 119, -0.23)):
        for x in range(x1, x2, 2):
            y = h + (x - x1) * slope + sin(x / 19) * 3
            _shape(p, "#21396d", x - 2, 122, x, y - rng.randrange(2, 8), x + 4, 122)
    for _ in range(38):
        x = rng.choice((rng.uniform(580, 665), rng.uniform(733, 796)))
        y = rng.uniform(114, 120)
        _light(p, x, y, 3, "#70ffc684")
        p.fillRect(QRectF(x, y, rng.uniform(0.8, 2), 1), QColor("#ffdaa0"))


def _lake(p: QPainter, rng: Random) -> None:
    p.fillRect(
        QRectF(0, SHORE, WIDTH, HEIGHT - SHORE),
        _gradient(
            SHORE,
            HEIGHT,
            (0, "#9a96cf"),
            (0.15, "#637ec3"),
            (0.55, "#395c9e"),
            (1, "#203a70"),
        ),
    )
    for _ in range(240):
        x, y = rng.uniform(425, WIDTH), rng.uniform(SHORE, HEIGHT)
        color = rng.choice(("#504867a6", "#4683b9ed", "#286480ba", "#4089b3f0"))
        p.fillRect(
            QRectF(x, y, rng.uniform(3, 48), rng.uniform(0.35, 1.35)), QColor(color)
        )
    for _ in range(74):
        y = rng.uniform(SHORE, HEIGHT)
        w = rng.uniform(2, 27)
        x = MOON_X + rng.gauss(0, (y - SHORE) * 0.31 + 4)
        p.fillRect(
            QRectF(x - w / 2, y, w, rng.uniform(0.35, 1.1)),
            QColor(rng.choice(("#9fffe7bf", "#77fff7de", "#88ffe2d6"))),
        )
    for edge, end, base, delta, shade in (
        (340, 628, 106, 0.092, "#152f5a"),
        (900, 778, 99, 0.25, "#142a52"),
        (310, 552, 127, 0.14, "#101f3e"),
        (900, 748, 141, 0.151, "#0d2040"),
    ):
        direction = 1 if end > edge else -1
        yend = base + delta * abs(edge - end)
        _shape(p, shade, edge, base - 4, end, yend, edge, yend + 6)
        for x in range(edge, end, 3 * direction):
            progress = abs((end - x) / (edge - end))
            h = (rng.random() * 0.65 + 0.35) * progress * (90 if base > 110 else 49)
            _pine(p, x, base + delta * abs(x - edge) + 1, h + 2, shade)
    for x, y, h in (
        (883, 152, 112),
        (856, 151, 76),
        (838, 157, 48),
        (897, 157, 89),
        (480, 153, 59),
        (505, 156, 39),
    ):
        _pine(p, x, y, h, "#0c1c39")
    _shape(p, "#0c1c39", 775, 165, 818, 153, 838, 154, 873, 143, 900, 143, 900, 165)


def landscape(size: QSize, ratio: float) -> QPixmap:
    """Render scenery once per banner size, keeping the moon round on resize."""
    result = QPixmap(size * ratio)
    result.setDevicePixelRatio(ratio)
    result.fill(Qt.GlobalColor.transparent)
    rng = Random(SEED)
    with QPainter(result) as p:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        bounds = QRectF(0, 0, size.width(), size.height())
        clip = QPainterPath()
        clip.addRoundedRect(bounds, RADIUS, RADIUS)
        p.setClipPath(clip)
        p.fillRect(bounds, QColor("#192a4a"))
        p.save()
        factor = size.height() / HEIGHT
        p.translate(size.width() - WIDTH * factor, 0)
        p.scale(factor, factor)
        _sky(p, rng)
        _mountains(p, rng)
        _lake(p, rng)
        curtain = QLinearGradient(0, 0, WIDTH, 0)
        for pos, color in (
            (0, "#192a4a"),
            (0.16, "#192a4a"),
            (0.35, "#fc192a4a"),
            (0.48, "#b5182b4c"),
            (0.66, "#00192a4a"),
        ):
            curtain.setColorAt(pos, QColor(color))
        p.fillRect(QRectF(0, 0, WIDTH, HEIGHT), curtain)
        p.restore()
        if size.width() < WIDTH:
            shade = QLinearGradient(0, 0, size.width() * 0.65, 0)
            shade.setColorAt(0, QColor("#f2192a4a"))
            shade.setColorAt(0.5, QColor("#ab192a4a"))
            shade.setColorAt(1, QColor("#00192a4a"))
            p.fillRect(bounds, shade)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QColor("#30b4d3ff"))
        p.drawRoundedRect(bounds.adjusted(0.5, 0.5, -0.5, -0.5), RADIUS, RADIUS)
    return result

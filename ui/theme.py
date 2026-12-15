"""Shared desktop palette and reusable control styles."""

from PySide6.QtCore import QLocale, Qt
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication

INK = "#f1f5ff"
SUBTLE = "#a1afc6"
DIM = "#8291ab"
BLUE = "#95baff"
MINT = "#65dbbb"
VIOLET = "#beacff"
GOLD = "#ffd391"
SURFACE = "#171e2c"
CANVAS = "#0e131e"
LINE = "#283144"
FONT = "Yu Gothic UI"
LATIN = "Segoe UI"


def font(size: int, *, bold: bool = False, latin: bool = False) -> QFont:
    """Pixel-based typography for consistent Qt logical units across displays."""
    face = QFont(LATIN if latin else FONT)
    face.setPixelSize(size)
    if bold:
        face.setWeight(QFont.Weight.DemiBold)
    return face


def install_theme(app: QApplication) -> None:
    """Provide a dark base palette for native Qt popups and the calendar."""
    QLocale.setDefault(QLocale("ja_JP"))
    app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    app.setStyle("Fusion")
    palette = QPalette()
    roles = QPalette.ColorRole
    for role, color in {
        roles.Window: CANVAS,
        roles.WindowText: INK,
        roles.Base: SURFACE,
        roles.AlternateBase: "#1b2435",
        roles.Text: INK,
        roles.Button: SURFACE,
        roles.ButtonText: INK,
        roles.Highlight: "#3865ad",
        roles.HighlightedText: "#ffffff",
        roles.PlaceholderText: DIM,
        roles.ToolTipBase: SURFACE,
        roles.ToolTipText: INK,
        roles.Link: BLUE,
    }.items():
        palette.setColor(role, QColor(color))
    for role in (roles.Text, roles.WindowText, roles.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor("#77849a"))
    app.setPalette(palette)
    app.setFont(font(14))
    app.setStyleSheet(DARK_THEME)


DARK_THEME = """
QMainWindow, QDialog, QMessageBox, QWidget#canvas {background: #0e131e;}
QLabel {background: transparent; color: #eff3fc;}
QLabel#brand {font: 600 23px "Segoe UI";}
QLabel#section {font-size: 19px; font-weight: 600;}
QLabel#dialogTitle {font-size: 22px; font-weight: 600;}
QLabel#field {color: #c7d2e5; font-weight: 600;}
QLabel#hint {color: #a1afc6; font-size: 13px;}
QLabel#metric {color: #a8c6ff; font-weight: 600;}
QLabel#count {background: #202b40; color: #b9d0fd; border-radius: 11px;
             padding: 0 8px; font: 600 13px "Segoe UI";}
QFrame#panel {background-color: #171e2c; border: 1px solid #2a3447; border-radius: 14px;}
QFrame#divider {background: #2c3649; border: none;}
QPushButton, QToolButton {
    background-color: #1b2434; border: 1px solid #303b50; border-radius: 9px;
    padding: 0 14px; min-height: 36px; color: #dde7f8; font-weight: 600;
}
QPushButton:hover, QToolButton:hover {background: #273448; border-color: #435470;}
QPushButton:pressed, QToolButton:pressed {background: #111a2b;}
QPushButton:focus, QToolButton:focus {border: 1px solid #88afff;}
QPushButton:disabled, QToolButton:disabled {color: #748099; border-color: #283043; background: #171e2c;}
QPushButton#primary {background: #8bb6ff; border: 1px solid #a9cbff; color: #0b1b34;}
QPushButton#primary:hover {background: #a9cbff;}
QPushButton#primary:pressed {background: #719ff6;}
QPushButton#primary:disabled {color: #8096bb; background: #2d405e; border-color: #2d405e;}
QPushButton#primary:focus {border-color: white;}
QPushButton#quiet {background: transparent; border: 1px solid transparent; padding: 0 8px; color: #c1cde0;}
QPushButton#quiet:hover {background: #202b40;}
QPushButton#quiet:focus {border-color: #6684b7;}
QPushButton::menu-indicator {image: none; width: 0;}
QLineEdit, QComboBox, QDateTimeEdit {
    background: #171f2e; border: 1px solid #35415a; border-radius: 8px;
    min-height: 38px; padding: 0 11px; color: #f1f5ff; selection-background-color: #365b95;
}
QTimeEdit {font: 600 18px "Segoe UI"; padding-right: 33px;}
QTimeEdit::up-button, QTimeEdit::down-button {width: 32px; border: none; background: transparent;}
QTimeEdit::up-button:hover, QTimeEdit::down-button:hover {background: #35415a;}
QComboBox::drop-down,QDateEdit::drop-down {width: 26px; border: none; background: transparent;}
QComboBox::down-arrow,QDateEdit::down-arrow {width: 10px; height: 10px;}
QLineEdit:focus, QComboBox:focus, QDateTimeEdit:focus {border-color: #8bb6ff;}
QComboBox:disabled, QDateTimeEdit:disabled {border-color: #242d40; color: #77859a;}
QComboBox QAbstractItemView {background: #1c2638; border: 1px solid #35415a;
    selection-background-color: #31476a; padding: 4px; outline: none;}
QComboBox QAbstractItemView::item {min-height: 29px;}
QMenu {background: #1a2333; color: #eff4ff; border: 1px solid #344059;
       padding: 5px; border-radius: 8px;}
QMenu::item {padding: 8px 23px 8px 13px; border-radius: 5px;}
QMenu::item:selected {background-color: #304361;}
QMenu::item:disabled {color: #7e8ba4;}
QMenu::separator {height: 1px; margin: 5px 7px; background: #323e54;}
QScrollBar:vertical {border: none; width: 8px; margin: 4px 0; background: transparent;}
QScrollBar::handle:vertical {background: #394861; border-radius: 4px; min-height: 36px;}
QScrollBar::handle:vertical:hover {background: #53709a;}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {height: 0;}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {background: transparent;}
QSlider {min-height: 25px;}
QSlider::groove:horizontal {height: 5px; border-radius: 2px; background: #34415a;}
QSlider::add-page:horizontal {background: transparent;}
QSlider::sub-page:horizontal {background: #8bb6ff; border-radius: 2px;}
QSlider::handle:horizontal {margin: -6px 0; width: 16px; background: #d2e4ff;
    border: 1px solid #8bb6ff; border-radius: 8px;}
QSlider:disabled::sub-page:horizontal, QSlider:disabled::handle:horizontal {background: #4b5972;}
QToolTip {padding: 5px; color: #eef3ff; background-color: #222e42; border: 1px solid #364767;}
QCalendarWidget QWidget#qt_calendar_navigationbar {background: #202d43;}
QCalendarWidget QToolButton {min-height: 28px; padding: 0 7px; border: none;}
QCalendarWidget QTableView {color: #f1f5ff; background: #171f2e;
    alternate-background-color: #25344f; selection-background-color: #41619d;}
"""

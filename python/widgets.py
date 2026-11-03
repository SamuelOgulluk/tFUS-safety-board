"""Palettes and painted widgets of the safety console."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import QFrame, QLabel, QWidget

PALETTES = {
    "light": {"page": "#eef1f5", "card": "#ffffff", "border": "#dde3ea", "text": "#0f172a", "muted": "#64748b",
              "primary": "#2563eb", "field": "#f8fafc", "track": "#e5e9f0", "ok": "#16a34a", "hover": "#eef2f7",
              "ok_bg": "#e7f6ec", "ok_fg": "#15803d", "bad_bg": "#fdecec", "bad_fg": "#b91c1c",
              "warn_bg": "#fff3dc", "warn_fg": "#b45309", "info_bg": "#e8effd", "info_fg": "#1d4ed8"},
    "dark": {"page": "#0b1020", "card": "#131a2a", "border": "#232c40", "text": "#e5e9f0", "muted": "#8b95a8",
             "primary": "#3b82f6", "field": "#0d1322", "track": "#232c40", "ok": "#22c55e", "hover": "#1a2336",
             "ok_bg": "#0f2a1c", "ok_fg": "#4ade80", "bad_bg": "#3a1518", "bad_fg": "#f87171",
             "warn_bg": "#36290f", "warn_fg": "#fbbf24", "info_bg": "#13234a", "info_fg": "#93b4ff"},
}
RED = "#dc2626"
ORANGE = "#ea7a2e"
AMBER = "#d97706"
GREEN = "#16a34a"


def fmt(value, digits=3):
    """Compact number with about three significant digits."""
    if value >= 100:
        return f"{value:.0f}"
    if value >= 10:
        return f"{value:.1f}"
    return f"{value:.{digits - 1}f}"


def tint(color, alpha):
    """Stylesheet rgba() of a hex colour, alpha between 0 and 1."""
    rgb = QColor(color)
    return f"rgba({rgb.red()}, {rgb.green()}, {rgb.blue()}, {int(alpha * 255)})"


def label(text="", role="text", bold=False, size=None, tip=""):
    widget = QLabel(text)
    widget.setProperty("role", role)
    widget.setToolTip(tip)
    font = widget.font()
    font.setBold(bold)
    if size:
        font.setPointSizeF(size)
    if role == "section":
        font.setPointSizeF(7.5)
        font.setBold(True)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 1.2)
        widget.setText(text.upper())
    widget.setFont(font)
    return widget


def card():
    frame = QFrame()
    frame.setObjectName("card")
    return frame


def repolish(widget):
    widget.style().unpolish(widget)
    widget.style().polish(widget)


class Gauge(QWidget):
    """Thin rounded bar filled to a ratio of its limit."""

    def __init__(self):
        super().__init__()
        self.ratio = 0
        self.color = QColor(GREEN)
        self.track = QColor("#e5e9f0")
        self.setFixedHeight(6)

    def set_value(self, ratio, color):
        self.ratio = max(0.0, ratio)
        self.color = QColor(color)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(self.track)
        painter.drawRoundedRect(QRectF(0, 0, self.width(), 6), 3, 3)
        if self.ratio > 0:
            painter.setBrush(self.color)
            painter.drawRoundedRect(QRectF(0, 0, max(6, self.width() * min(self.ratio, 1)), 6), 3, 3)


class Ring(QWidget):
    """Progress ring with a large centre text, used for the emission state."""

    def __init__(self):
        super().__init__()
        self.fraction = 0
        self.text = ""
        self.sub = ""
        self.color = QColor(GREEN)
        self.track = QColor("#e5e9f0")
        self.text_color = QColor("#0f172a")
        self.sub_color = QColor("#64748b")
        self.setMinimumSize(172, 172)

    def set_state(self, text, sub, fraction, color):
        self.text, self.sub, self.fraction, self.color = text, sub, fraction, QColor(color)
        self.update()

    def set_palette(self, colors):
        self.track = QColor(colors["track"])
        self.text_color = QColor(colors["text"])
        self.sub_color = QColor(colors["muted"])
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        side = min(self.width(), self.height()) - 16
        rect = QRectF((self.width() - side) / 2, (self.height() - side) / 2, side, side)
        pen = QPen(self.track, 11, Qt.SolidLine, Qt.RoundCap)
        painter.setPen(pen)
        painter.drawArc(rect, 0, 360 * 16)
        if self.fraction > 0:
            pen.setColor(self.color)
            painter.setPen(pen)
            painter.drawArc(rect, 90 * 16, -int(360 * 16 * min(self.fraction, 1)))
        font = self.font()
        font.setPointSizeF(24)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(self.text_color)
        middle = rect.center().y()
        painter.drawText(QRectF(rect.left(), middle - 34, rect.width(), 44), Qt.AlignCenter, self.text)
        font.setPointSizeF(8.5)
        font.setBold(False)
        painter.setFont(font)
        painter.setPen(self.sub_color)
        inner = rect.width() * 0.72
        sub = QFontMetrics(font).elidedText(self.sub, Qt.ElideRight, int(inner))
        painter.drawText(QRectF(rect.center().x() - inner / 2, middle + 12, inner, 20), Qt.AlignCenter, sub)

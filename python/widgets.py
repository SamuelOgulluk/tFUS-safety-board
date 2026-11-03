"""Palettes and painted widgets of the safety console."""

import math

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QFrame, QGridLayout, QLabel, QWidget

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


class PlotGrid(QWidget):
    """Plots in 1, 2, 3 or 6 columns, whichever keeps the cells closest to a 3:2 shape."""

    def __init__(self, plots):
        super().__init__()
        self.plots = plots
        self.columns = 0
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(6)
        self.arrange(3)

    def arrange(self, columns):
        if columns == self.columns:
            return
        self.columns = columns
        for plot in self.plots:
            self.grid.removeWidget(plot)
        for index, plot in enumerate(self.plots):
            self.grid.addWidget(plot, index // columns, index % columns)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        count = len(self.plots)
        width, height = max(self.width(), 1), max(self.height(), 1)

        def misfit(columns):
            rows = math.ceil(count / columns)
            return abs(math.log((width / columns) / (height / rows) / 1.5))

        self.arrange(min((c for c in (1, 2, 3, 6) if c <= count), key=misfit))

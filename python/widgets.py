"""Palettes and painted widgets of the safety console."""

import math

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QFrame, QGridLayout, QLabel, QWidget

PALETTES = {
    "light": {"page": "#dfe5ec", "card": "#ffffff", "border": "#c3ccd8", "text": "#0b1220", "muted": "#475569",
              "primary": "#1d4ed8", "field": "#f5f7fa", "track": "#d5dce5", "ok": "#15803d", "hover": "#e6ebf2",
              "measured": "#ea580c", "grid": 0.3,
              "ok_bg": "#dcf3e4", "ok_fg": "#166534", "bad_bg": "#fde2e2", "bad_fg": "#b91c1c",
              "warn_bg": "#ffedc7", "warn_fg": "#9a4a06", "info_bg": "#dfe8fc", "info_fg": "#1e40af"},
    "dark": {"page": "#0b1020", "card": "#131a2a", "border": "#2a3550", "text": "#e5e9f0", "muted": "#9aa4b6",
             "primary": "#3b82f6", "field": "#0d1322", "track": "#2a3550", "ok": "#22c55e", "hover": "#1a2336",
             "measured": "#fb923c", "grid": 0.22,
             "ok_bg": "#0f2a1c", "ok_fg": "#4ade80", "bad_bg": "#3a1518", "bad_fg": "#f87171",
             "warn_bg": "#36290f", "warn_fg": "#fbbf24", "info_bg": "#13234a", "info_fg": "#93b4ff"},
}
RED = "#dc2626"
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
    """Plots in 1, 2, 3 or 6 columns, whichever keeps the cells closest to a 3:2 shape, plus one full-width plot below."""

    def __init__(self, plots, wide):
        super().__init__()
        self.plots = plots
        self.wide = wide
        self.columns = 0
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(6)
        self.arrange(3)

    def arrange(self, columns):
        if columns == self.columns:
            return
        self.columns = columns
        for plot in self.plots + [self.wide]:
            self.grid.removeWidget(plot)
        for index, plot in enumerate(self.plots):
            self.grid.addWidget(plot, index // columns, index % columns)
        self.grid.addWidget(self.wide, math.ceil(len(self.plots) / columns), 0, 1, columns)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        count = len(self.plots)
        width, height = max(self.width(), 1), max(self.height(), 1)

        def misfit(columns):
            rows = math.ceil(count / columns) + 1
            return abs(math.log((width / columns) / (height / rows) / 1.5))

        self.arrange(min((c for c in (1, 2, 3, 6) if c <= count), key=misfit))

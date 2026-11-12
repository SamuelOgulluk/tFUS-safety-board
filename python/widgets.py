"""Palettes and painted widgets of the safety console."""

import math
import re

from PySide6.QtCore import QLocale, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QValidator
from PySide6.QtWidgets import (QApplication, QBoxLayout, QDoubleSpinBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLayout,
                               QSplitter, QWidget)
import pyqtgraph as pg

COLORS = {"page": "#a8a29e", "card": "#f8fafc", "border": "#4a5668", "text": "#05080f", "muted": "#2b3648",
          "primary": "#1d4ed8", "field": "#ffffff", "track": "#b8c1ce", "ok": "#15803d", "hover": "#dde4ee",
          "measured": "#e04f00", "grid": 0.45, "section": "#1e3a8a", "plot": "#ffffff", "rule": "#9aa5b5",
          "ok_bg": "#d3f0dd", "ok_fg": "#14532d", "bad_bg": "#fcd9d9", "bad_fg": "#991b1b",
          "warn_bg": "#fde6b0", "warn_fg": "#7c3a03", "info_bg": "#d6e2fb", "info_fg": "#1e40af"}
TONES = {"indigo": "#4338ca", "teal": "#0f766e", "amber": "#b45309", "blue": "#1d4ed8", "cyan": "#0e7490",
         "slate": "#475569"}
PARAMS = {"pri": "#7c3aed", "on": "#ea580c", "gap": "#db2777", "tr_on": "#0f766e", "tr_off": "#64748b"}
RED = "#dc2626"
AMBER = "#d97706"
GREEN = "#16a34a"


class FlowLayout(QLayout):
    """Items left to right, wrapping when the width runs out; items from index `right` on are pushed to the right edge."""

    def __init__(self, parent=None, spacing=6, line=4, right=None):
        super().__init__(parent)
        self.items = []
        self.gap = spacing
        self.line = line
        self.right = right

    def addItem(self, item):
        self.items.append(item)

    def count(self):
        return len(self.items)

    def itemAt(self, index):
        return self.items[index] if 0 <= index < len(self.items) else None

    def takeAt(self, index):
        return self.items.pop(index) if 0 <= index < len(self.items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self.arrange(QRect(0, 0, width, 0), True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self.arrange(rect, False)

    def sizeHint(self):
        shown = [item for item in self.items if not item.isEmpty()]
        m = self.contentsMargins()
        width = sum(item.sizeHint().width() for item in shown) + self.gap * max(len(shown) - 1, 0)
        height = max((item.sizeHint().height() for item in shown), default=0)
        return QSize(width + m.left() + m.right(), height + m.top() + m.bottom())

    def minimumSize(self):
        m = self.contentsMargins()
        width = max((item.minimumSize().width() for item in self.items if not item.isEmpty()), default=0)
        return QSize(width + m.left() + m.right(), self.heightForWidth(width + m.left() + m.right()))

    def arrange(self, rect, test):
        m = self.contentsMargins()
        area = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        rows, row, x = [], [], area.x()
        for index, item in enumerate(self.items):
            if item.isEmpty():
                continue
            width = max(min(item.sizeHint().width(), area.width()), item.minimumSize().width())
            height = item.heightForWidth(width) if item.hasHeightForWidth() else item.sizeHint().height()
            if row and x + width > area.x() + area.width():
                rows.append(row)
                row, x = [], area.x()
            row.append((index, item, x, width, height))
            x += width + self.gap
        if row:
            rows.append(row)
        y = area.y()
        for row in rows:
            tall = max(height for *_, height in row)
            end = row[-1][2] + row[-1][3]
            push = area.x() + area.width() - end if self.right is not None else 0
            if not test:
                for index, item, left, width, height in row:
                    shift = push if self.right is not None and index >= self.right else 0
                    item.setGeometry(QRect(left + shift, y + (tall - height) // 2, width, height))
            y += tall + self.line
        return max(y - self.line - area.y(), 0) + m.top() + m.bottom()


def pair(*widgets, spacing=6):
    """Widgets kept side by side on one line of a FlowLayout."""
    holder = QWidget()
    row = QHBoxLayout(holder)
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(spacing)
    for widget in widgets:
        row.addWidget(widget)
    return holder


class Reflow(QWidget):
    """Widgets side by side with stretch factors, stacked instead when the width cannot hold them all."""

    def __init__(self, widgets, stretches, spacing=10):
        super().__init__()
        self.box = QBoxLayout(QBoxLayout.LeftToRight, self)
        self.box.setContentsMargins(0, 0, 0, 0)
        self.box.setSpacing(spacing)
        self.box.setSizeConstraint(QLayout.SetNoConstraint)
        self.widgets = widgets
        for widget, stretch in zip(widgets, stretches):
            self.box.addWidget(widget, stretch)

    def needed(self):
        return sum(widget.minimumSizeHint().width() for widget in self.widgets) + self.box.spacing() * (len(self.widgets) - 1)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        direction = QBoxLayout.LeftToRight if self.width() >= self.needed() else QBoxLayout.TopToBottom
        if direction != self.box.direction():
            self.box.setDirection(direction)
            self.updateGeometry()

    def minimumSizeHint(self):
        hints = [widget.minimumSizeHint() for widget in self.widgets]
        width = max(hint.width() for hint in hints)
        if self.box.direction() == QBoxLayout.LeftToRight:
            return QSize(width, max(hint.height() for hint in hints))
        return QSize(width, sum(hint.height() for hint in hints) + self.box.spacing() * (len(hints) - 1))

    def sizeHint(self):
        return self.minimumSizeHint()


class ProportionalSplitter(QSplitter):
    """Vertical splitter: panes in `fixed` keep their height, the others share the rest by `weights`."""

    def __init__(self):
        super().__init__(Qt.Vertical)
        self.weights = {}
        self.fixed = {}
        self.splitterMoved.connect(self.remember)

    def panes(self):
        return [self.widget(i) for i in range(self.count())]

    def remember(self, *_):
        for pane, size in zip(self.panes(), self.sizes()):
            if not pane.isHidden():
                (self.fixed if pane in self.fixed else self.weights)[pane] = size

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.refit()

    def refit(self):
        panes = self.panes()
        total = sum(self.sizes())
        shown = [pane for pane in panes if not pane.isHidden()]
        flex = [pane for pane in shown if pane not in self.fixed]
        if total <= 0 or not flex:
            return
        floor = sum(pane.minimumSizeHint().height() for pane in flex)
        new = {pane: max(pane.minimumHeight(), min(self.fixed[pane], total - floor)) for pane in shown if pane in self.fixed}
        rest = total - sum(new.values())
        weight = sum(self.weights.get(pane, 1) for pane in flex)
        for pane in flex:
            new[pane] = max(pane.minimumSizeHint().height(), round(rest * self.weights.get(pane, 1) / weight))
        self.setSizes([new.get(pane, 0) for pane in panes])


def font(size, bold=False, mono=False):
    """Segoe UI or Consolas on Windows, the closest system font elsewhere."""
    item = QFont("Consolas" if mono else "Segoe UI", size)
    item.setStyleHint(QFont.TypeWriter if mono else QFont.SansSerif)
    item.setBold(bold)
    return item


class UnitBox(QDoubleSpinBox):
    """Value kept in a base unit, shown in the unit of `units` that keeps it from 1 to 999; the wheel steps the leading digit and never reaches 0."""

    def __init__(self, units=((1, ""),), floor=1e-3, whole=False):
        super().__init__()
        self.units = sorted(units)
        self.floor = floor
        self.whole = whole
        self.stepper = None
        self.setLocale(QLocale.c())
        self.setAlignment(Qt.AlignRight)
        self.lineEdit().setTextMargins(0, 0, 3, 0)
        self.setDecimals(9)

    def unit(self, value):
        if value == 0:
            return next((unit for unit in self.units if unit[0] == 1), self.units[0])
        fits = [unit for unit in self.units if abs(value) >= unit[0] * (1 - 1e-9)]
        return fits[-1] if fits else self.units[0]

    def textFromValue(self, value):
        factor, suffix = self.unit(value)
        shown = value / factor
        digits = max(0, 3 - math.floor(math.log10(abs(shown)))) if shown else 0
        number = f"{shown:.{digits}f}"
        if "." in number:
            number = number.rstrip("0").rstrip(".")
        return number + suffix

    def parse(self, text):
        match = re.fullmatch(r"\s*([0-9]*\.?[0-9]*)\s*([^\s0-9.]*)\s*", text)
        if not match or match.group(1) in ("", "."):
            return None, match is not None
        suffixes = {suffix.strip(): factor for factor, suffix in self.units}
        if match.group(2) and match.group(2) not in suffixes:
            return None, any(name.startswith(match.group(2)) for name in suffixes)
        value = float(match.group(1)) * suffixes.get(match.group(2), self.unit(self.value())[0])
        return (round(value) if self.whole else value), True

    def valueFromText(self, text):
        value = self.parse(text)[0]
        return self.value() if value is None else value

    def validate(self, text, pos):
        value, partial = self.parse(text)
        if value is not None and self.minimum() <= value <= self.maximum():
            return QValidator.Acceptable, text, pos
        return (QValidator.Intermediate if partial else QValidator.Invalid), text, pos

    def stepBy(self, steps):
        fine = bool(QApplication.keyboardModifiers() & Qt.ControlModifier)
        if fine and abs(steps) >= 10:
            steps = int(steps / 10)
        if self.stepper:
            self.stepper(steps)
            return
        value = self.value()
        for _ in range(abs(steps)):
            if steps > 0 and value < self.floor * (1 - 1e-9):
                value = self.floor
                continue
            if steps < 0 and value <= self.floor * (1 + 1e-9):
                continue
            factor = self.unit(value)[0]
            value = max(self.floor, self.next(value / factor, 1 if steps > 0 else -1, fine) * factor)
        self.setValue(min(max(round(value) if self.whole else value, self.minimum()), self.maximum()))

    def next(self, shown, direction, fine):
        """Next multiple of the leading digit's decade, or of the decade below when `fine`, in the shown unit."""
        decade = 10 ** math.floor(math.log10(shown * (1 - 1e-9 if direction < 0 else 1)))
        if fine:
            decade /= 10
        if self.whole:
            decade = max(decade, 1)
        count = shown / decade
        return (math.floor(count + 1e-6) + 1 if direction > 0 else math.ceil(count - 1e-6) - 1) * decade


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


def mix(color, base, amount):
    """Solid hex colour `amount` of the way from `base` to `color`."""
    a, b = QColor(color), QColor(base)
    return QColor(*(round(y + amount * (x - y)) for x, y in zip(a.getRgb()[:3], b.getRgb()[:3]))).name()


def label(text="", role="text", bold=False, size=None, tip=""):
    widget = QLabel(text)
    widget.setProperty("role", role)
    widget.setToolTip(tip)
    face = widget.font()
    face.setBold(bold)
    if size:
        face.setPointSizeF(size)
    if role == "section":
        face.setPointSizeF(8)
        face.setBold(True)
        face.setLetterSpacing(QFont.AbsoluteSpacing, 1.2)
        widget.setText(text.upper())
    widget.setFont(face)
    return widget


def card(tone=""):
    """Rounded panel; `tone` picks its accent colour in TONES."""
    frame = QFrame()
    frame.setObjectName("card")
    frame.setProperty("tone", tone)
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
    """Plots in a row, a column or a grid, whichever keeps the cells closest to a 3:2 shape."""

    def __init__(self, plots):
        super().__init__()
        self.plots = plots
        self.columns = 0
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(8)
        self.grid.setSizeConstraint(QLayout.SetNoConstraint)
        self.arrange(len(plots))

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
        self.fit()

    def showEvent(self, event):
        super().showEvent(event)
        self.fit()
        self.updateGeometry()

    def cell(self):
        return (max(plot.minimumWidth() for plot in self.plots), max(plot.minimumHeight() for plot in self.plots))

    def minimumSizeHint(self):
        """Two cells wide and two high: fit then picks the arrangement that suits the space given."""
        if not self.isVisible():
            return QSize(0, 0)
        width, height = self.cell()
        return QSize(2 * width + 8, 2 * height + 8)

    def fit(self):
        if not self.isVisible():
            return
        count = len(self.plots)
        width, height = max(self.width(), 1), max(self.height(), 1)
        low_w, low_h = self.cell()

        def misfit(columns):
            return abs(math.log((width / columns) / (height / math.ceil(count / columns)) / 1.5))

        def fits(columns):
            rows = math.ceil(count / columns)
            return width >= columns * low_w + (columns - 1) * 8, height >= rows * low_h + (rows - 1) * 8

        options = [c for c in range(1, count + 1) if count % c == 0]
        both = [c for c in options if all(fits(c))]
        wide = [c for c in options if fits(c)[0]]
        self.arrange(min(both or wide or options, key=misfit))


class Dimension:
    """Double-headed arrow with a label starting at its left end, to dimension a duration on a plot."""

    def __init__(self, plot):
        self.line = pg.PlotCurveItem()
        self.heads = [pg.ArrowItem(angle=0, headLen=8, tipAngle=35, tailLen=0),
                      pg.ArrowItem(angle=180, headLen=8, tipAngle=35, tailLen=0)]
        self.text = pg.TextItem(anchor=(0.5, 1.05))
        self.text.setFont(font(8, True))
        self.items = [self.line, *self.heads, self.text]
        for item in self.items:
            item.setZValue(5)
            plot.addItem(item, ignoreBounds=True)

    def set(self, x1, x2, y, text, color, fill, below=False, center=False):
        """Text may hold rich text such as T<sub>RF</sub>."""
        self.line.setData([x1, x2], [y, y], pen=pg.mkPen(color, width=1.4))
        for head, x in zip(self.heads, (x1, x2)):
            head.setPos(x, y)
            head.setStyle(brush=pg.mkBrush(color), pen=pg.mkPen(color))
        self.text.setAnchor((0.5 if center else 0, -0.05 if below else 1.05))
        self.text.setHtml(f"<span style='color:{color}'>{text}</span>")
        self.text.fill = pg.mkBrush(fill)
        self.text.setPos((x1 + x2) / 2 if center else x1, y)
        self.show(True)

    def show(self, visible):
        for item in self.items:
            item.setVisible(visible)

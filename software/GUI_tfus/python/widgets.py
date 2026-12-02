"""Reusable layouts, unit-aware spinboxes, gauges, and plot helpers for the safety console.

Structure of this file:
1. Responsive layout classes (`FlowLayout`, `pair`, `Reflow`, `ProportionalSplitter`, `PlotGrid`).
2. `UnitBox` — auto-ranging numeric spinbox with SI prefix switching and leading-digit wheel stepping.
3. Styling and formatting helpers (`font`, `fmt`, `label`, `card`, `repolish`).
4. Painted indicators (`Gauge`, `Dimension`).
"""

import math
import re

from PySide6.QtCore import QLocale, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QValidator
from PySide6.QtWidgets import (
    QApplication, QBoxLayout, QDoubleSpinBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLayout, QSplitter, QWidget,
)
import pyqtgraph as pg

# Re-export palette constants and color helpers from theme.py for convenience.
from theme import AMBER, COLORS, GREEN, PARAMS, RED, TONES, mix, tint


# =============================================================================
# 1. Responsive layouts and splitters
# =============================================================================

class FlowLayout(QLayout):
    """Wraps items left-to-right across lines; items from index `right` onward align to the right edge."""

    def __init__(self, parent=None, spacing=6, line=4, right=None):
        """Initialize the flow layout with horizontal `spacing`, vertical `line` gap, and optional `right` split."""
        super().__init__(parent)
        self.items = []
        self.gap = spacing
        self.line = line
        self.right = right

    def addItem(self, item):
        """Append a QLayoutItem to the flow sequence."""
        self.items.append(item)

    def count(self):
        """Return the number of managed layout items."""
        return len(self.items)

    def itemAt(self, index):
        """Return the layout item at `index`, or None if out of bounds."""
        return self.items[index] if 0 <= index < len(self.items) else None

    def takeAt(self, index):
        """Remove and return the layout item at `index`, or None if out of bounds."""
        return self.items.pop(index) if 0 <= index < len(self.items) else None

    def expandingDirections(self):
        """Report that the flow layout does not expand independently of its parent."""
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        """Report that required height depends on available width."""
        return True

    def heightForWidth(self, width):
        """Compute total height needed to wrap all items within `width` pixels."""
        return self.arrange(QRect(0, 0, width, 0), True)

    def setGeometry(self, rect):
        """Place all items inside `rect`."""
        super().setGeometry(rect)
        self.arrange(rect, False)

    def sizeHint(self):
        """Return the preferred single-line size of all visible items."""
        shown = [item for item in self.items if not item.isEmpty()]
        m = self.contentsMargins()
        width = sum(item.sizeHint().width() for item in shown) + self.gap * max(len(shown) - 1, 0)
        height = max((item.sizeHint().height() for item in shown), default=0)
        return QSize(width + m.left() + m.right(), height + m.top() + m.bottom())

    def minimumSize(self):
        """Return the narrowest valid size based on the widest single item."""
        m = self.contentsMargins()
        width = max((item.minimumSize().width() for item in self.items if not item.isEmpty()), default=0)
        return QSize(width + m.left() + m.right(), self.heightForWidth(width + m.left() + m.right()))

    def arrange(self, rect, test):
        """Lay out (or measure when `test=True`) items row by row inside `rect`."""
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
    """Group widgets side-by-side inside one indivisible QWidget for a FlowLayout."""
    holder = QWidget()
    row = QHBoxLayout(holder)
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(spacing)
    for widget in widgets:
        row.addWidget(widget)
    return holder


class Reflow(QWidget):
    """Places widgets side by side with stretch factors, stacking vertically when space runs out."""

    def __init__(self, widgets, stretches, spacing=10):
        """Create the responsive horizontal/vertical container for `widgets`."""
        super().__init__()
        self.box = QBoxLayout(QBoxLayout.LeftToRight, self)
        self.box.setContentsMargins(0, 0, 0, 0)
        self.box.setSpacing(spacing)
        self.box.setSizeConstraint(QLayout.SetNoConstraint)
        self.widgets = widgets
        for widget, stretch in zip(widgets, stretches):
            self.box.addWidget(widget, stretch)

    def needed(self):
        """Return minimum total width required to keep all child widgets side by side."""
        return sum(widget.minimumSizeHint().width() for widget in self.widgets) + self.box.spacing() * (len(self.widgets) - 1)

    def resizeEvent(self, event):
        """Switch between LeftToRight and TopToBottom orientation as width crosses `needed()`."""
        super().resizeEvent(event)
        direction = QBoxLayout.LeftToRight if self.width() >= self.needed() else QBoxLayout.TopToBottom
        if direction != self.box.direction():
            self.box.setDirection(direction)
            self.updateGeometry()

    def minimumSizeHint(self):
        """Return minimum size matching the current horizontal or stacked layout direction."""
        hints = [widget.minimumSizeHint() for widget in self.widgets]
        width = max(hint.width() for hint in hints)
        if self.box.direction() == QBoxLayout.LeftToRight:
            return QSize(width, max(hint.height() for hint in hints))
        return QSize(width, sum(hint.height() for hint in hints) + self.box.spacing() * (len(hints) - 1))

    def sizeHint(self):
        """Return preferred size equal to `minimumSizeHint()`."""
        return self.minimumSizeHint()


class ProportionalSplitter(QSplitter):
    """Vertical splitter where panes in `fixed` keep exact height and the rest split by `weights`."""

    def __init__(self):
        """Initialize the vertical proportional splitter with empty weight and fixed maps."""
        super().__init__(Qt.Vertical)
        self.weights = {}
        self.fixed = {}
        self.splitterMoved.connect(self.remember)

    def panes(self):
        """Return the ordered list of child widgets inside the splitter."""
        return [self.widget(i) for i in range(self.count())]

    def remember(self, *_):
        """Store user-dragged heights into `fixed` or `weights`."""
        for pane, size in zip(self.panes(), self.sizes()):
            if not pane.isHidden():
                (self.fixed if pane in self.fixed else self.weights)[pane] = size

    def resizeEvent(self, event):
        """Redistribute pane heights on window resize."""
        super().resizeEvent(event)
        self.refit()

    def refit(self):
        """Recompute splitter pane sizes honoring `fixed` heights and relative `weights`."""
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


class PlotGrid(QWidget):
    """Arranges plots into a row, column, or grid keeping each cell closest to a 3:2 aspect ratio."""

    def __init__(self, plots):
        """Initialize the responsive plot grid with `plots`."""
        super().__init__()
        self.plots = plots
        self.columns = 0
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(8)
        self.grid.setSizeConstraint(QLayout.SetNoConstraint)
        self.arrange(len(plots))

    def arrange(self, columns):
        """Reflow all plots into `columns` columns when the column count changes."""
        if columns == self.columns:
            return
        self.columns = columns
        for plot in self.plots:
            self.grid.removeWidget(plot)
        for index, plot in enumerate(self.plots):
            self.grid.addWidget(plot, index // columns, index % columns)

    def resizeEvent(self, event):
        """Pick the best column count whenever the grid is resized."""
        super().resizeEvent(event)
        self.fit()

    def showEvent(self, event):
        """Compute initial grid arrangement when the tab becomes visible."""
        super().showEvent(event)
        self.fit()
        self.updateGeometry()

    def cell(self):
        """Return `(min_cell_width, min_cell_height)` across all contained plots."""
        return (max(plot.minimumWidth() for plot in self.plots), max(plot.minimumHeight() for plot in self.plots))

    def minimumSizeHint(self):
        """Reserve room for a 2x2 grid when visible (0x0 while hidden)."""
        if not self.isVisible():
            return QSize(0, 0)
        width, height = self.cell()
        return QSize(2 * width + 8, 2 * height + 8)

    def fit(self):
        """Choose the divisor column count that minimizes deviation from a 3:2 plot shape."""
        if not self.isVisible():
            return
        count = len(self.plots)
        width, height = max(self.width(), 1), max(self.height(), 1)
        low_w, low_h = self.cell()

        def misfit(columns):
            """Log-ratio distance between resulting cell aspect ratio and target 1.5."""
            return abs(math.log((width / columns) / (height / math.ceil(count / columns)) / 1.5))

        def fits(columns):
            """Return `(fits_width, fits_height)` against plot minimum sizes."""
            rows = math.ceil(count / columns)
            return width >= columns * low_w + (columns - 1) * 8, height >= rows * low_h + (rows - 1) * 8

        options = [c for c in range(1, count + 1) if count % c == 0]
        both = [c for c in options if all(fits(c))]
        wide = [c for c in options if fits(c)[0]]
        self.arrange(min(both or wide or options, key=misfit))


# =============================================================================
# 2. Auto-ranging numeric spinbox
# =============================================================================

class UnitBox(QDoubleSpinBox):
    """Stores a value in a base unit, displays it with adaptive prefixes, and steps the leading digit."""

    def __init__(self, units=((1, ""),), floor=1e-3, whole=False):
        """Configure available `(scale_factor, suffix)` pairs, wheel floor, and integer rounding."""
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
        """Select the largest `(scale, suffix)` pair that keeps `abs(value / scale) >= 1`."""
        if value == 0:
            return next((unit for unit in self.units if unit[0] == 1), self.units[0])
        fits = [unit for unit in self.units if abs(value) >= unit[0] * (1 - 1e-9)]
        return fits[-1] if fits else self.units[0]

    def textFromValue(self, value):
        """Format `value` with up to 4 significant digits and its chosen unit suffix."""
        factor, suffix = self.unit(value)
        shown = value / factor
        digits = max(0, 3 - math.floor(math.log10(abs(shown)))) if shown else 0
        number = f"{shown:.{digits}f}"
        if "." in number:
            number = number.rstrip("0").rstrip(".")
        return number + suffix

    def parse(self, text):
        """Parse typed text with optional unit suffix into `(base_value_or_None, is_partial)`."""
        match = re.fullmatch(r"\s*([0-9]*\.?[0-9]*)\s*([^\s0-9.]*)\s*", text)
        if not match or match.group(1) in ("", "."):
            return None, match is not None
        suffixes = {suffix.strip(): factor for factor, suffix in self.units}
        if match.group(2) and match.group(2) not in suffixes:
            return None, any(name.startswith(match.group(2)) for name in suffixes)
        value = float(match.group(1)) * suffixes.get(match.group(2), self.unit(self.value())[0])
        return (round(value) if self.whole else value), True

    def valueFromText(self, text):
        """Return parsed float value, falling back to the current value on incomplete input."""
        value = self.parse(text)[0]
        return self.value() if value is None else value

    def validate(self, text, pos):
        """Validate user input against allowed range and unit suffixes."""
        value, partial = self.parse(text)
        if value is not None and self.minimum() <= value <= self.maximum():
            return QValidator.Acceptable, text, pos
        return (QValidator.Intermediate if partial else QValidator.Invalid), text, pos

    def stepBy(self, steps):
        """Step the leading digit (or next digit with Ctrl) without wheeling down to zero."""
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
        """Return the next decade multiple in the displayed unit (one decade finer when `fine=True`)."""
        decade = 10 ** math.floor(math.log10(shown * (1 - 1e-9 if direction < 0 else 1)))
        if fine:
            decade /= 10
        if self.whole:
            decade = max(decade, 1)
        count = shown / decade
        return (math.floor(count + 1e-6) + 1 if direction > 0 else math.ceil(count - 1e-6) - 1) * decade


# =============================================================================
# 3. Typography, number formatting, and widget factory helpers
# =============================================================================

def font(size, bold=False, mono=False):
    """Create a Segoe UI (or Consolas monospace) QFont at `size` pt."""
    item = QFont("Consolas" if mono else "Segoe UI", size)
    item.setStyleHint(QFont.TypeWriter if mono else QFont.SansSerif)
    item.setBold(bold)
    return item


def fmt(value, digits=3):
    """Format a positive scalar compactly with roughly three significant digits."""
    if value >= 100:
        return f"{value:.0f}"
    if value >= 10:
        return f"{value:.1f}"
    return f"{value:.{digits - 1}f}"


def label(text="", role="text", bold=False, size=None, tip=""):
    """Create a styled QLabel (section headings are uppercased with subtle letter spacing)."""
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
    """Create a rounded QFrame card styled with the optional accent `tone` from `TONES`."""
    frame = QFrame()
    frame.setObjectName("card")
    frame.setProperty("tone", tone)
    return frame


def repolish(widget):
    """Force Qt to re-evaluate dynamic QSS properties on `widget`."""
    widget.style().unpolish(widget)
    widget.style().polish(widget)


# =============================================================================
# 4. Custom painted indicators (Gauge and plot Dimension arrows)
# =============================================================================

class Gauge(QWidget):
    """Thin rounded progress bar filled proportionally to a ratio of its limit."""

    def __init__(self):
        """Initialize the 6 px rounded gauge bar with default green fill."""
        super().__init__()
        self.ratio = 0
        self.color = QColor(GREEN)
        self.track = QColor("#e5e9f0")
        self.setFixedHeight(6)

    def set_value(self, ratio, color):
        """Update the bar fill ratio (>= 0) and fill color, then repaint."""
        self.ratio = max(0.0, ratio)
        self.color = QColor(color)
        self.update()

    def paintEvent(self, event):
        """Paint the background track and clamped foreground fill bar."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(self.track)
        painter.drawRoundedRect(QRectF(0, 0, self.width(), 6), 3, 3)
        if self.ratio > 0:
            painter.setBrush(self.color)
            painter.drawRoundedRect(QRectF(0, 0, max(6, self.width() * min(self.ratio, 1)), 6), 3, 3)


class Dimension:
    """Double-headed horizontal dimension arrow with rich-text caption overlaid on a pyqtgraph plot."""

    def __init__(self, plot):
        """Add the line segment, two arrowheads, and label item to `plot`."""
        self.line = pg.PlotCurveItem()
        self.heads = [
            pg.ArrowItem(angle=0, headLen=8, tipAngle=35, tailLen=0),
            pg.ArrowItem(angle=180, headLen=8, tipAngle=35, tailLen=0),
        ]
        self.text = pg.TextItem(anchor=(0.5, 1.05))
        self.text.setFont(font(8, True))
        self.items = [self.line, *self.heads, self.text]
        for item in self.items:
            item.setZValue(5)
            plot.addItem(item, ignoreBounds=True)

    def set(self, x1, x2, y, text, color, fill, below=False, center=False):
        """Position and style the dimension arrow from `x1` to `x2` at height `y`."""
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
        """Show or hide every graphic item composing this dimension arrow."""
        for item in self.items:
            item.setVisible(visible)

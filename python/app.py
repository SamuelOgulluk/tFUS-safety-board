"""Single-screen tFUS safety console in Python (port of tfus_operator.m)."""

import html
import json
import math
import os
import sys
import time
from datetime import datetime

from PySide6.QtCore import QFileSystemWatcher, QLocale, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QKeySequence, QShortcut, QWindow
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy, QSplitter, QStackedWidget,
    QTabBar, QVBoxLayout, QWidget,
)
import numpy as np
import pyqtgraph as pg

import mbn
import safety
import timing
from board_view import BoardPanel
import signals
import waveforms
from widgets import AMBER, COLORS, RED, Dimension, Gauge, PlotGrid, card, fmt, label, repolish, tint

SOURCES = ["Simulation", "AD3 scope CH1", "CSV file"]
WATCH = {"Live": "The scope runs all the time and shows what is on the amplifier output right now.",
         "On fire": "The scope records only during the sonication, then keeps the last shot on screen."}
FORMULAS = {"mi": "MI = p / sqrt(f0)", "isppa": "ISPPA = p² / (2 rho c)", "ispta": "ISPTA = ISPPA x duty cycle"}
TIPS = {
    "Train": "Drive envelope over 2.5 PRF periods, shaped by the pulse window.\nRed dashed: ± circuit threshold.",
    "Spectrum": "Carrier spectrum normalised to its peak.\nHarmonics reveal distortion.",
    "Pressure": "Acoustic pressure in water = pressure per volt x drive.\nRed dashed: pressure at the circuit threshold.",
    "Intensity": "Instantaneous intensity p² / (2 rho c) in water.\nRed dashed: time average (ISPTA).",
    "Timeline": "Every pulse sent since the start of the sonication, drawn as it goes.\n"
                "Blue: commanded drive. Orange: simulated or measured drive. Red dashed: circuit threshold.",
    "Window": "The last pulses sent, scrolling in real time; the right edge is now.",
    "Now": "Carrier on the amplifier output right now (Live) or during the last shot (On fire).",
    "Experiment": "Experiment design: ON blocks of pulsed sonication separated by OFF rests.",
    "Shape": "Planned drive envelope, shaped by the pulse window.\nRed dashed: ± circuit threshold.",
}
TITLES = {
    "Train": "Pulse train",
    "Spectrum": "Drive spectrum",
    "Pressure": "Pressure in water",
    "Intensity": "Intensity in water",
    "Timeline": "Shot: every pulse sent",
    "Window": "Last pulses, real time",
    "Now": "Carrier now",
    "Experiment": "Exp. timing",
}
SHOT_VIEWS = ("Timeline", "Window", "Now")
PAGES = {"Drive": ("Train",), "Acoustic": ("Pressure", "Intensity", "Spectrum"), "Shot": SHOT_VIEWS}
PAGE_TIPS = {"Drive": "Prepared drive sent to the amplifier.",
             "Acoustic": "Pressure and intensity in water, and the drive spectrum.",
             "Shot": "What is sent during the sonication, in real time."}
LINE_NAMES = {"Train": "threshold", "Pressure": "at threshold", "Intensity": "ISPTA"}
DRIVE_VIEWS = ("Train",)
PHASE_TONES = {"STANDBY": "info", "ARMED": "warn", "FIRING": "ok", "DONE": "info", "CUT": "bad"}


def finite(value):
    """JSON has no infinity."""
    if isinstance(value, dict):
        return {key: finite(item) for key, item in value.items()}
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


class ScopeWorker(QThread):
    """AD3 acquisitions in a loop, off the interface thread; protocol and ratio can be swapped while it runs."""
    captured = Signal(object)
    failed = Signal(str)

    def __init__(self, protocol, ratio):
        super().__init__()
        self.protocol = protocol
        self.ratio = ratio

    def run(self):
        try:
            scope = signals.Ad3Scope()
            scope.open()
        except (OSError, RuntimeError) as err:
            self.failed.emit(str(err))
            return
        try:
            while not self.isInterruptionRequested():
                if signals.valid(self.protocol):
                    self.captured.emit(scope.capture(self.protocol, self.ratio))
                else:
                    self.msleep(200)
        except (OSError, RuntimeError) as err:
            self.failed.emit(str(err))
        finally:
            scope.close()


class Console(QMainWindow):

    def __init__(self):
        super().__init__()
        self.limits = safety.load_limits()
        self.transducers, transducer_error = self.read_transducers()
        self.watcher = QFileSystemWatcher([str(safety.TRANSDUCERS_FILE)], self)
        self.watcher.fileChanged.connect(self.watch_transducers)
        self.bridge = mbn.MbnBridge()
        self.colors = COLORS
        self.result = None
        self.estop = False
        self.counting = False
        self.firing = False
        self.phase = "STANDBY"
        self.outcome = ""
        self.note = ""
        self.refused = False
        self.t0 = 0.0
        self.test_on = False
        self.mbn = self.blank_mbn()
        self.mbn_info = None
        self.mbn_window = None
        self.mbn_container = None
        self.capture = None
        self.capture_note = ""
        self.measured = None
        self.log_lines = []
        self.field_tips = {}
        self.focused = None
        self.seed = 0
        self.elapsed = 0.0
        self.watch = "Live"
        self.shot_time = None
        self.scope = None
        self.retired = []
        self.confirming = False
        self.plots = {}
        self.layers = {}
        pg.setConfigOptions(antialias=True)
        self.setWindowTitle("tFUS safety console")
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1600, int(0.9 * screen.width())), min(960, int(0.9 * screen.height())))
        root = QWidget()
        root.setObjectName("page")
        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.tab_bar = QTabBar()
        self.tab_bar.setDrawBase(False)
        self.tab_pages = QStackedWidget()
        self.board = BoardPanel(self.board_scene, self.log)
        for page, name in ((self.build_safety(), "Console"), (self.build_scope(), "Scope && acoustic"),
                           (self.build_log_page(), "Session log"), (self.build_mbn(), "Neuronavigation (MBN)"),
                           (self.board, "Safety board (STM32)")):
            self.tab_bar.addTab(name)
            self.tab_pages.addWidget(page)
        self.tab_bar.currentChanged.connect(self.tab_pages.setCurrentIndex)
        layout.addWidget(self.build_header())
        layout.addWidget(self.tab_pages)
        self.setCentralWidget(root)
        self.clock = QTimer(self, interval=100, timeout=self.on_tick)
        self.clock.start()
        self.scope_clock = QTimer(self, interval=200, timeout=self.refresh_live)
        self.scope_clock.start()
        self.mbn_clock = QTimer(self, interval=1000, timeout=self.poll_mbn)
        self.mbn_clock.start()
        self.apply_style()
        self.log(f"Console ready. {self.limits['source']}.")
        if transducer_error:
            self.log(f"{safety.TRANSDUCERS_FILE.name} unreadable ({transducer_error}): no transducer available.")

    @staticmethod
    def blank_mbn():
        return {"ready": False, "folder": "", "target": "", "pose": 0, "freq_mhz": 0, "intensity": 0}

    def build_header(self):
        bar = QFrame()
        bar.setObjectName("header")
        row = QHBoxLayout(bar)
        row.setContentsMargins(6, 0, 10, 0)
        row.setSpacing(8)
        row.addWidget(self.tab_bar, 0, Qt.AlignBottom)
        row.addStretch(1)
        self.phase_label = label()
        self.phase_label.setFixedSize(440, 28)
        self.phase_shown = None
        row.addWidget(self.phase_label)
        arm = QPushButton("Arm", clicked=self.arm)
        arm.setToolTip("3 s countdown, then emission for the set duration.\nRefused if an interlock is red.")
        stop = QPushButton("Stop", clicked=self.disarm)
        stop.setToolTip("Stops the emission (console shot and AD3 test tone).\n"
                        "The safety board is not commanded: use EMERGENCY STOP for a hardware stop.")
        stop.setProperty("role", "danger")
        for button in (arm, stop):
            button.setFixedSize(76, 28)
            row.addWidget(button)
        row.addSpacing(6)
        emergency = QPushButton("EMERGENCY STOP", clicked=self.emergency)
        emergency.setObjectName("emergency")
        emergency.setFixedHeight(28)
        emergency.setToolTip("Esc. Stops at once: firmware STOP (resent until acknowledged), Out and CONFIG_VALID low,\n"
                             "so CLEAR_N falls, the ARMED latch clears and the gate is blanked; the console emission "
                             "stops too.\nThen asks for confirmation to latch the board in FAULT (ESTOP) until Clear "
                             "faults.")
        row.addWidget(emergency)
        QShortcut(QKeySequence(Qt.Key_Escape), self, activated=self.emergency, context=Qt.WindowShortcut)
        return bar

    def build_safety(self):
        page = QWidget()
        page.setObjectName("page")
        row = QHBoxLayout(page)
        row.setContentsMargins(10, 10, 10, 10)
        left = self.side_column([self.build_transducer(), self.build_exp(), self.build_limits(), self.build_interlocks(),
                                 self.build_target()])
        graphs = QWidget()
        graphs.setObjectName("page")
        column = QVBoxLayout(graphs)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(10)
        column.addWidget(self.build_pulse())
        stack = QSplitter(Qt.Vertical)
        stack.setHandleWidth(10)
        stack.addWidget(self.build_shape())
        stack.addWidget(self.build_experiment())
        for index, factor in enumerate((5, 2)):
            stack.setStretchFactor(index, factor)
            stack.setCollapsible(index, False)
        column.addWidget(stack, 1)
        split = QSplitter(Qt.Horizontal)
        split.setHandleWidth(10)
        split.addWidget(left)
        split.addWidget(graphs)
        split.setStretchFactor(1, 1)
        split.setCollapsible(0, False)
        split.setCollapsible(1, False)
        split.setSizes([300, 1300])
        row.addWidget(split)
        return page

    @staticmethod
    def side_column(cards):
        """Parameter column that scrolls on short screens instead of squeezing its cards."""
        inner = QWidget()
        inner.setObjectName("page")
        column = QVBoxLayout(inner)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(10)
        for frame in cards:
            column.addWidget(frame)
        column.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidget(inner)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setMinimumWidth(inner.minimumSizeHint().width() + 10)
        return scroll

    def spin(self, value, low, high, decimals, step):
        box = QDoubleSpinBox()
        box.setLocale(QLocale.c())
        box.setButtonSymbols(QDoubleSpinBox.NoButtons)
        box.setRange(low, high)
        box.setDecimals(decimals)
        box.setSingleStep(step)
        box.setValue(value)
        box.setAlignment(Qt.AlignRight)
        box.valueChanged.connect(self.on_input)
        return box

    def read(self):
        widget = label("-", "read", True)
        widget.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        return widget

    def form(self, title, columns, tip="", head=(), width=100):
        """Card with a section title, full-width rows, then label / field rows in side-by-side columns."""
        frame = card()
        grid = QGridLayout(frame)
        grid.setContentsMargins(16, 14, 16, 14)
        grid.setVerticalSpacing(6)
        grid.setHorizontalSpacing(8)
        span = 3 * len(columns) - 1
        grid.addWidget(label(title, "section", tip=tip), 0, 0, 1, span)

        def field(widget, text):
            widget.setToolTip(text)
            self.field_tips[widget] = text
            if not isinstance(widget, (QComboBox, QLabel)):
                widget.setFixedWidth(width)

        for row, (text, widget, hint) in enumerate(head, start=1):
            field(widget, hint)
            grid.addWidget(label(text, tip=hint), row, 0)
            grid.addWidget(widget, row, 1, 1, span - 1)
        for index, rows in enumerate(columns):
            for row, (text, widget, hint) in enumerate(rows, start=1 + len(head)):
                field(widget, hint)
                grid.addWidget(label(text, tip=hint), row, 3 * index)
                grid.addWidget(widget, row, 3 * index + 1, Qt.AlignRight)
            grid.setColumnStretch(3 * index, 1)
            if index:
                grid.setColumnMinimumWidth(3 * index - 1, 18)
        return frame

    def build_transducer(self):
        self.probe = QComboBox()
        self.probe.currentIndexChanged.connect(self.on_probe)
        self.td_reads = {key: self.read() for key in safety.TRANSDUCER_VALUES}
        reads = self.td_reads
        medium = self.limits["medium"]
        tip = (f"Safety is computed in free-field {medium['name']} (rho = {medium['rho_kg_m3']} kg/m3, "
               f"c = {medium['c_m_s']} m/s): no derating, no skull, no subject data.\n"
               f"Values come from {safety.TRANSDUCERS_FILE}: edit the file to change them.")
        frame = self.form("TD (transducer)", [
            [("f", reads["f0_mhz"], "Carrier frequency f0."),
             ("Pa/V", reads["kpa_per_v"], "Peak pressure at the focus in water, measured with the hydrophone,\n"
                                          "divided by the drive amplitude. Every limit is computed from it.")],
            [("F", reads["focal_mm"], "Focal distance. Information only."),
             ("Ap", reads["aperture_mm"], "Aperture diameter. Information only.")],
        ], tip, head=[("Name", self.probe, f"Transducers of {safety.TRANSDUCERS_FILE.name}.\n"
                                           "Only the choice is made here: edit the file to change the values.")])
        self.fill_probes("")
        return frame

    def read_transducers(self):
        try:
            return safety.load_transducers(), ""
        except (OSError, ValueError, KeyError, TypeError) as error:
            return [], str(error)

    def transducer(self):
        index = self.probe.currentIndex()
        if 0 <= index < len(self.transducers):
            return self.transducers[index]
        return {"name": "", **{key: None for key in safety.TRANSDUCER_VALUES}, "measured": False, "source": ""}

    def fill_probes(self, name):
        """Fills the transducer list, keeping `name` selected when it is still in the file."""
        self.probe.blockSignals(True)
        self.probe.clear()
        for item in self.transducers:
            self.probe.addItem(f"{item['name']}  {item['f0_mhz']:g} MHz")
        names = [item["name"] for item in self.transducers]
        self.probe.setCurrentIndex(names.index(name) if name in names else 0)
        self.probe.blockSignals(False)
        self.paint_transducer()

    def paint_transducer(self):
        td = self.transducer()
        formats = {"f0_mhz": "{:g} MHz", "kpa_per_v": "{:.4g} kPa/V", "focal_mm": "{:g} mm", "aperture_mm": "{:g} mm"}
        for key, read in self.td_reads.items():
            value = td[key]
            read.setText(formats[key].format(value) if value is not None else "not measured" if key == "kpa_per_v" else "-")
        read = self.td_reads["kpa_per_v"]
        source = f"\n\nSource: {td['source']}" if td["source"] else ""
        if td["kpa_per_v"] is None:
            read.setStyleSheet(f"color: {RED}")
            read.setToolTip(f"Set kpa_per_v for {td['name'] or 'this transducer'} in {safety.TRANSDUCERS_FILE.name}.")
        elif not td["measured"]:
            read.setStyleSheet(f"color: {AMBER}")
            read.setToolTip(f"Datasheet value, not measured on this transducer: check it with the hydrophone, then set "
                            f"kpa_per_v_measured to true in {safety.TRANSDUCERS_FILE.name}.{source}")
        else:
            read.setStyleSheet("")
            read.setToolTip(self.field_tips[read] + source)
        self.probe.setToolTip(f"{self.field_tips[self.probe]}{source}")

    def watch_transducers(self, *_):
        QTimer.singleShot(300, self.reload_transducers)

    def reload_transducers(self):
        path = str(safety.TRANSDUCERS_FILE)
        if path not in self.watcher.files() and os.path.exists(path):
            self.watcher.addPath(path)
        found, error = self.read_transducers()
        if error:
            self.log(f"{safety.TRANSDUCERS_FILE.name} not reloaded ({error}); previous values kept.")
            return
        if found == self.transducers:
            return
        name = self.transducer()["name"]
        self.transducers = found
        self.fill_probes(name)
        self.log(f"{safety.TRANSDUCERS_FILE.name} reloaded.")
        self.on_input()

    def build_exp(self):
        self.duration = self.spin(40, 0, 3600, 1, 1)
        self.rest = self.spin(0, 0, 3600, 1, 1)
        return self.form("Exp. timing", [[
            ("T<sub>on</sub> (s)", self.duration, "Sonication time of one ON block."),
            ("T<sub>off</sub> (s)", self.rest, "Rest between two ON blocks (0: a single block)."),
        ]], "Experiment design: ON blocks of sonication separated by OFF rests.")

    def build_pulse(self):
        self.prf = self.pulse_spin("prf_hz", 10, 0, 1e5, 3)
        self.pulse = self.pulse_spin("on_ms", 10, 0, 1e5, 3)
        self.off = self.pulse_spin("off_ms", 90, 0, 1e6, 3)
        self.duty = self.pulse_spin("duty_pct", 10, 0, 100, 2)
        self.pulse_order = ["on_ms", "prf_hz"]
        self.drive = self.spin(0, 0, 1000, 2, 0.1)
        self.pulses_read = self.read()
        self.window_box = QComboBox()
        self.window_box.addItems(signals.WINDOWS)
        self.window_box.currentIndexChanged.connect(self.on_input)
        frame = card()
        row = QHBoxLayout(frame)
        row.setContentsMargins(16, 8, 16, 8)
        row.setSpacing(6)
        row.addWidget(label("Pulse", "section", tip="PRF, T_RF, T_gap and duty cycle are linked: editing one "
                                                    "recomputes the others,\nkeeping the one edited just before."))
        self.window_box.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        linked = QFrame()
        linked.setObjectName("linked")
        linked.setToolTip("Linked: set any two, the other two are computed (shown in italics).")
        group = QHBoxLayout(linked)
        group.setContentsMargins(6, 3, 10, 3)
        group.setSpacing(6)
        row.addSpacing(12)
        row.addWidget(linked)
        for text, widget, unit, hint in (
                ("PRF", self.prf, " Hz", "Pulse repetition frequency = 1 / (T_RF + T_gap)."),
                ("T<sub>RF</sub>", self.pulse, " ms", "RF burst duration: one pulse."),
                ("T<sub>gap</sub>", self.off, " ms", "Silence between two RF bursts."),
                ("DC", self.duty, " %", "Duty cycle = T_RF / (T_RF + T_gap)."),
                ("Window", self.window_box, "", "Envelope of each pulse. The FDA limits still assume a rectangular pulse."),
                ("PC", self.pulses_read, "", "Pulse count in one ON block = PRF x T_on."),
                ("A<sub>pk</sub>", self.drive, " V", "Peak drive amplitude at the transducer.")):
            widget.setToolTip(hint)
            self.field_tips[widget] = hint
            widget.setProperty("compact", True)
            if isinstance(widget, QDoubleSpinBox):
                widget.setSuffix(unit)
                widget.setDecimals(1 if widget is self.duty else 2)
                widget.setFixedWidth(widget.fontMetrics().horizontalAdvance(f"0000.00{unit}") + 14)
            target = group if widget in self.pulse_boxes().values() else row
            if widget in (self.pulse, self.off, self.duty):
                target.addWidget(label("·", "link"))
            elif widget is not self.prf:
                target.addSpacing(12)
            target.addWidget(label(text, tip=hint))
            target.addWidget(widget)
        row.addStretch(1)
        self.pulse_hints = {key: self.field_tips[box] for key, box in self.pulse_boxes().items()}
        self.paint_pulse_links()
        return frame

    def paint_pulse_links(self):
        """Italicise the two linked fields computed from the two set last."""
        names = {"prf_hz": "PRF", "on_ms": "T_RF", "off_ms": "T_gap", "duty_pct": "DC"}
        inputs = self.pulse_order[:2]
        for key, box in self.pulse_boxes().items():
            derived = key not in inputs
            box.setProperty("derived", derived)
            repolish(box)
            note = f"Computed from {names[inputs[0]]} and {names[inputs[1]]}." if derived else "Set by you."
            self.field_tips[box] = f"{self.pulse_hints[key]}\n{note}"
            box.setToolTip(self.field_tips[box])

    def pulse_spin(self, key, value, low, high, decimals):
        box = QDoubleSpinBox()
        box.setLocale(QLocale.c())
        box.setButtonSymbols(QDoubleSpinBox.NoButtons)
        box.setRange(low, high)
        box.setDecimals(decimals)
        box.setValue(value)
        box.setAlignment(Qt.AlignRight)
        box.setKeyboardTracking(False)
        box.valueChanged.connect(lambda _, name=key: self.on_pulse(name))
        return box

    def pulse_boxes(self):
        return {"prf_hz": self.prf, "on_ms": self.pulse, "off_ms": self.off, "duty_pct": self.duty}

    def on_pulse(self, key):
        """Keep PRF, T_RF, T_gap and duty cycle consistent after one of them is edited."""
        boxes = self.pulse_boxes()
        current = {name: box.value() for name, box in boxes.items()}
        result = timing.update(current, key, current[key], self.pulse_order)[0]
        if result is not None:
            for name, box in boxes.items():
                if name != key:
                    box.blockSignals(True)
                    box.setValue(result[name])
                    box.blockSignals(False)
            self.pulse_order = [key] + [name for name in self.pulse_order if name != key]
            self.paint_pulse_links()
        self.on_input()

    def build_target(self):
        frame = card()
        grid = QGridLayout(frame)
        grid.setContentsMargins(16, 14, 16, 14)
        grid.setVerticalSpacing(6)
        tip = "Read from the Neuronavigation tab. Display only: the safety check stays in water."
        grid.addWidget(label("Target (MBN)", "section", tip=tip), 0, 0, 1, 2)
        self.target_reads = {}
        for row, (key, text) in enumerate((("target", "Target"), ("pose", "Pose"), ("freq", "Frequency")), start=1):
            grid.addWidget(label(text, tip=tip), row, 0)
            self.target_reads[key] = self.read()
            grid.addWidget(self.target_reads[key], row, 1)
        grid.setColumnStretch(0, 1)
        return frame

    def build_limits(self):
        frame = card()
        grid = QGridLayout(frame)
        grid.setContentsMargins(16, 14, 16, 14)
        grid.setVerticalSpacing(7)
        grid.setHorizontalSpacing(8)
        tip = "Computed in free-field water from the pressure per volt and the drive. Bar: fraction of the limit."
        grid.addWidget(label("Safety · FDA limits", "section", tip=tip), 0, 0, 1, 5)
        self.readouts = {}
        names = [("pressure", "Pressure", "MPa")] + \
            [(key, self.limits["limits"][key]["label"], self.limits["limits"][key]["unit"]) for key in safety.KEYS] + \
            [("drive", "Drive", "V")]
        for row, (key, title, unit) in enumerate(names, start=1):
            name = label(title)
            value = label("-", bold=True)
            value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            units = label(unit.replace("cm2", "cm²"), "muted", size=8)
            gauge = Gauge()
            foot = label("", "muted", size=8)
            foot.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            foot.setFixedWidth(36)
            for column, widget in enumerate((name, value, units)):
                grid.addWidget(widget, row, column)
            grid.addWidget(gauge, row, 3, Qt.AlignVCenter)
            grid.addWidget(foot, row, 4)
            self.readouts[key] = {"row": (name, value, units, gauge, foot), "value": value, "gauge": gauge, "foot": foot}
        grid.setColumnStretch(3, 1)
        return frame

    def build_signal(self):
        frame = card()
        box = QVBoxLayout(frame)
        box.setContentsMargins(14, 10, 14, 12)
        box.setSpacing(8)
        top = QHBoxLayout()
        top.setSpacing(0)
        self.page_group = QButtonGroup(self)
        for index, name in enumerate(PAGES):
            button = QPushButton(name)
            button.setCheckable(True)
            button.setChecked(index == 0)
            button.setProperty("role", "seg")
            button.setProperty("pos", "first" if index == 0 else "last" if index == len(PAGES) - 1 else "middle")
            button.setToolTip(PAGE_TIPS[name])
            self.page_group.addButton(button, index)
            top.addWidget(button)
        self.page_group.idClicked.connect(self.show_page)
        top.addSpacing(14)
        self.legend = label("", "muted")
        self.legend.setTextFormat(Qt.RichText)
        self.legend.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        top.addWidget(self.legend, 1)
        top.addSpacing(8)
        self.watch_group = QButtonGroup(self)
        self.watch_buttons = []
        for index, (name, tip) in enumerate(WATCH.items()):
            button = QPushButton(name)
            button.setCheckable(True)
            button.setChecked(name == self.watch)
            button.setProperty("role", "seg")
            button.setProperty("pos", "first" if index == 0 else "last")
            button.setToolTip(tip)
            self.watch_group.addButton(button, index)
            self.watch_buttons.append(button)
            top.addWidget(button)
        self.watch_group.idClicked.connect(self.on_watch)
        top.addSpacing(8)
        self.source = QComboBox()
        self.source.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.source.addItems(SOURCES)
        self.source.setToolTip("Where the measured waveform comes from.")
        self.source.currentIndexChanged.connect(self.on_source)
        top.addWidget(self.source)
        top.addSpacing(6)
        self.ratio = QDoubleSpinBox()
        self.ratio.setLocale(QLocale.c())
        self.ratio.setButtonSymbols(QDoubleSpinBox.NoButtons)
        self.ratio.setRange(0.1, 1000)
        self.ratio.setDecimals(1)
        self.ratio.setValue(1)
        self.ratio.setPrefix("x")
        self.ratio.setFixedWidth(55)
        self.ratio.setToolTip("Scope probe attenuation (x10 for a 10:1 probe).")
        self.ratio.valueChanged.connect(self.on_ratio)
        top.addWidget(self.ratio)
        top.addSpacing(6)
        self.acquire_button = QPushButton("Load CSV", clicked=self.acquire)
        top.addWidget(self.acquire_button)
        self.ratio.setVisible(False)
        self.acquire_button.setVisible(False)
        box.addLayout(top)
        for view in signals.VIEWS + SHOT_VIEWS:
            self.make_plot(view)
            self.plots[view].scene().sigMouseClicked.connect(
                lambda event, name=view: self.toggle_plot(name) if event.double() else None)
        self.pages = QStackedWidget()
        for name, views in PAGES.items():
            self.pages.addWidget(self.build_shot() if name == "Shot" else PlotGrid([self.plots[view] for view in views]))
        box.addWidget(self.pages, 1)
        return frame

    def make_plot(self, view):
        plot = pg.PlotWidget()
        plot.setMouseEnabled(x=True, y=False)
        plot.setMenuEnabled(False)
        plot.hideButtons()
        plot.setMinimumSize(160, 120)
        plot.getPlotItem().setContentsMargins(4, 4, 10, 4)
        ticks = QFont("Segoe UI", 8)
        for side in ("left", "bottom"):
            plot.getAxis(side).setStyle(tickFont=ticks, tickTextOffset=4)
            plot.getAxis(side).enableAutoSIPrefix(False)
        plot.getAxis("left").setWidth(58)
        plot.getAxis("bottom").setStyle(maxTextLevel=0)
        plot.setDownsampling(auto=True, mode="peak")
        plot.setClipToView(True)
        plot.setToolTip(f"{TIPS[view]}\nMouse wheel: zoom in time. Double click: enlarge / restore.")
        note = pg.TextItem("", anchor=(0.5, 0.5))
        plot.addItem(note, ignoreBounds=True)
        count = (2 if view == "Train" else 1) if view in DRIVE_VIEWS else 0
        self.layers[view] = {"note": note, "dims": [Dimension(plot) for _ in range(count)]}
        self.plots[view] = plot
        return plot

    def build_scope(self):
        page = QWidget()
        page.setObjectName("page")
        box = QVBoxLayout(page)
        box.setContentsMargins(10, 10, 10, 10)
        box.addWidget(self.build_signal())
        return page

    def build_log_page(self):
        page = QWidget()
        page.setObjectName("page")
        box = QVBoxLayout(page)
        box.setContentsMargins(10, 10, 10, 10)
        box.addWidget(self.build_log())
        return page

    def build_shape(self):
        frame = card()
        box = QVBoxLayout(frame)
        box.setContentsMargins(14, 10, 14, 12)
        box.setSpacing(6)
        box.addWidget(label("Pulse shape", "section", tip="Planned drive envelope over 2.5 PRF periods."))
        plot = self.make_plot("Shape")
        plot.setToolTip(TIPS["Shape"] + "\nMouse wheel: zoom in time.")
        plot.getPlotItem().setContentsMargins(4, 8, 10, 4)
        self.layers["Shape"]["dims"] = [Dimension(plot) for _ in range(3)]
        box.addWidget(plot, 1)
        return frame

    def draw_shape(self):
        """Planned pulse train only: envelope, circuit threshold, T_RF, T_gap and PRI dimensions above the pulses."""
        c = self.colors
        view = "Shape"
        plot = self.plots[view]
        layer = self.layers[view]
        protocol = self.protocol()
        style = {"color": c["text"], "font-size": "9pt"}
        if not signals.valid(protocol):
            self.draw(view, "theory", {"curves": [], "lines": []}, None, None, 1, 1)
            for dim in layer["dims"]:
                dim.show(False)
            plot.setXRange(0, 1, padding=0)
            plot.setYRange(0, 1, padding=0)
            layer["note"].setText("Set f0, PRF and T_RF", color=c["muted"])
            layer["note"].setPos(0.5, 0.5)
            plot.setLabel("bottom", "", **style)
            plot.setLabel("left", "", **style)
            return
        layer["note"].setText("")
        shape_only = protocol["drive_v"] <= 0
        preview = dict(protocol, drive_v=1.0) if shape_only else protocol
        spec = signals.plot_spec("Train", preview, self.result, self.limits)
        threshold = self.result["v_threshold"]
        lines = [] if shape_only or not math.isfinite(threshold) else [threshold, -threshold]
        a = preview["drive_v"]
        reach = max([a] + [abs(value) for value in lines])
        xs, xp = pg.siScale(max(abs(value) for value in spec["xrange"]))
        ys, yp = pg.siScale(1.8 * reach)
        self.draw(view, "theory", dict(spec, lines=lines), pg.mkPen(c["primary"], width=2.2), RED, xs, ys,
                  [f"threshold {threshold:.2f} V"] if lines else [])
        plot.setXRange(*(value * xs for value in spec["xrange"]), padding=0)
        plot.setYRange(-1.15 * reach * ys, 2.1 * reach * ys, padding=0)
        fill = QColor(c["plot"])
        fill.setAlpha(225)
        width = protocol["pulse_ms"] / 1000
        period = 1 / protocol["prf_hz"]
        gap = period - width
        dims = layer["dims"]
        dims[0].set(0, width * xs, 1.12 * a * ys, f"T<sub>RF</sub> = {protocol['pulse_ms']:.4g} ms", c["text"], fill,
                    center=True)
        if gap > 0:
            dims[2].set(width * xs, period * xs, 0.45 * a * ys, f"T<sub>gap</sub> = {1000 * gap:.4g} ms", c["text"], fill,
                        center=True)
        else:
            dims[2].show(False)
        dims[1].set(0, period * xs, 1.65 * reach * ys, f"PRI = {1000 * period:.4g} ms", c["text"], fill, center=True)
        plot.setLabel("bottom", f"Time ({xp}s)", **style)
        plot.setLabel("left", "Drive (shape)" if shape_only else f"Drive ({yp}V)", **style)

    def build_experiment(self):
        frame = card()
        box = QVBoxLayout(frame)
        box.setContentsMargins(14, 10, 14, 12)
        box.setSpacing(8)
        plot = self.make_plot("Experiment")
        plot.setToolTip(TIPS["Experiment"] + "\nMouse wheel: zoom in time.")
        plot.setMinimumHeight(150)
        plot.getAxis("left").setTicks([[(0, "OFF"), (1, "ON")]])
        plot.setYRange(-0.25, 1.25, padding=0)
        layer = self.layers["Experiment"]
        layer["curve"] = plot.plot()
        layer["texts"] = []
        for _ in range(6):
            text = pg.TextItem("", anchor=(0.5, 0.5))
            plot.addItem(text, ignoreBounds=True)
            layer["texts"].append(text)
        box.addWidget(plot, 1)
        return frame

    def draw_experiment(self):
        """ON / OFF square wave of the experiment design, three cycles when there are rests."""
        c = self.colors
        layer = self.layers["Experiment"]
        on, off = self.duration.value(), self.rest.value()
        for text in layer["texts"]:
            text.setText("")
        if on <= 0:
            layer["curve"].setData([], [])
            self.plots["Experiment"].setXRange(0, 1, padding=0)
            layer["note"].setPos(0.5, 0.6)
            layer["note"].setText("Set the experiment T_on.", color=c["muted"])
            self.label_plot("Experiment", "Time (s)", "Emission")
            return
        layer["note"].setText("")
        cycles = 3 if off > 0 else 1
        end = cycles * (on + off) if off > 0 else on * 1.25
        t, y = [-0.04 * end], [0]
        for k in range(cycles):
            start = k * (on + off)
            t += [start, start, start + on, start + on]
            y += [0, 1, 1, 0]
            blocks = [(start + on / 2, f"T<sub>on</sub> {on:g} s", c["text"])]
            if off > 0:
                blocks.append((start + on + off / 2, f"T<sub>off</sub> {off:g} s", c["muted"]))
            for (x, text, color), item in zip(blocks, layer["texts"][2 * k:2 * k + 2]):
                item.setHtml(f"<span style='color:{color}'>{text}</span>")
                item.setPos(x, 0.5)
        t.append(end)
        y.append(0)
        color = QColor(c["primary"])
        fill = QColor(color)
        fill.setAlpha(60)
        layer["curve"].setData(t, y, pen=pg.mkPen(color, width=2), fillLevel=0, brush=fill)
        self.plots["Experiment"].setXRange(t[0], end * 1.02, padding=0)
        sequence = "single ON block" if off <= 0 else f"cycle {on + off:g} s, {100 * on / (on + off):.0f} % ON"
        self.label_plot("Experiment", "Time (s)", "Emission", sequence)

    def build_shot(self):
        """Whole sonication on top, the rolling window and the carrier side by side below."""
        page = QWidget()
        column = QVBoxLayout(page)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(8)
        column.addWidget(self.plots["Timeline"], 1)
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(self.plots["Window"], 3)
        row.addWidget(self.plots["Now"], 2)
        column.addLayout(row, 1)
        return page

    def show_page(self, index):
        self.pages.setCurrentIndex(index)
        self.page_group.button(index).setChecked(True)
        self.render_plots()

    def page_views(self):
        return list(PAGES.values())[self.pages.currentIndex()]

    def toggle_plot(self, view):
        self.focused = None if self.focused == view else view
        for views in PAGES.values():
            for name in views:
                self.plots[name].setVisible(self.focused is None or self.focused == name or self.focused not in views)

    def build_interlocks(self):
        frame = card()
        box = QVBoxLayout(frame)
        box.setContentsMargins(16, 14, 16, 14)
        box.setSpacing(8)
        box.addWidget(label("Interlocks", "section", tip="All must be green to arm. Any red one cuts the emission."))
        lights = QGridLayout()
        lights.setVerticalSpacing(6)
        lights.setHorizontalSpacing(8)
        self.lights = {}
        names = [
            ("fda", "FDA limits", "MI, ISPPA and ISPTA within the FDA limits in water."),
            ("drive", "Drive", "Drive amplitude against the circuit threshold."),
            ("measured", "Measured", "Peak amplitude on the scope against the circuit threshold.\n"
                                     "Above it during a sonication, the emission is cut."),
            ("estop", "Subject e-stop", "Subject e-stop: must be closed to arm."),
            ("amp", "Amplifier", "Amplifier fault inputs."),
            ("mbn", "MBN frequency", "MBN simulation frequency against f0. Information only."),
        ]
        for index, (key, text, tip) in enumerate(names):
            lamp = QLabel()
            lamp.setFixedSize(10, 10)
            name = label(text, tip=tip)
            state = label("", "state")
            state.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            lights.addWidget(lamp, index, 0)
            lights.addWidget(name, index, 1)
            lights.addWidget(state, index, 2)
            self.lights[key] = (lamp, state, name)
        lights.setColumnStretch(1, 1)
        box.addLayout(lights)
        box.addSpacing(2)
        self.estop_button = QPushButton(clicked=self.toggle_estop)
        self.estop_button.setMinimumHeight(32)
        box.addWidget(self.estop_button)
        faults = QHBoxLayout()
        self.fault_thermal = QCheckBox("Thermal fault")
        self.fault_over = QCheckBox("Overload")
        for check in (self.fault_thermal, self.fault_over):
            check.setToolTip("Simulated amplifier fault input: cuts the emission.")
            check.toggled.connect(self.on_fault)
            faults.addWidget(check)
        box.addLayout(faults)
        self.test_button = QPushButton(clicked=self.test_tir)
        self.test_button.setMinimumHeight(30)
        self.test_button.setToolTip("Starts a 500 kHz, 1 V sine on AD3 wavegen 1 through WaveForms.")
        box.addWidget(self.test_button)
        return frame

    def build_log(self):
        frame = card()
        box = QVBoxLayout(frame)
        box.setContentsMargins(14, 8, 14, 10)
        box.setSpacing(6)
        top = QHBoxLayout()
        top.setSpacing(6)
        top.addWidget(label("Session log", "section"))
        top.addStretch(1)
        export = QPushButton("Export report", clicked=self.export_report)
        export.setToolTip("Saves the session as JSON in the reports folder.")
        folder = QPushButton("Open folder", clicked=self.open_reports)
        folder.setToolTip("Opens the reports folder.")
        folder.setProperty("role", "ghost")
        for button in (export, folder):
            button.setProperty("size", "small")
            top.addWidget(button)
        box.addLayout(top)
        self.log_view = QPlainTextEdit(readOnly=True)
        self.log_view.setFont(QFont("Consolas", 9))
        self.log_view.setMinimumHeight(50)
        box.addWidget(self.log_view, 1)
        return frame

    def build_mbn(self):
        page = QWidget()
        page.setObjectName("page")
        column = QVBoxLayout(page)
        column.setContentsMargins(14, 12, 14, 12)
        self.mbn_host = QWidget()
        self.mbn_host.setObjectName("page")
        host = QVBoxLayout(self.mbn_host)
        host.setContentsMargins(0, 0, 0, 0)
        self.mbn_placeholder = label("precalc_GUI runs in MATLAB. Click Start MBN: its window is embedded here.", "muted")
        self.mbn_placeholder.setAlignment(Qt.AlignCenter)
        host.addWidget(self.mbn_placeholder)
        column.addWidget(self.mbn_host, 1)
        bar = QHBoxLayout()
        self.mbn_start = QPushButton("Start MBN (MATLAB)", clicked=self.start_mbn)
        stop = QPushButton("Stop MATLAB", clicked=self.stop_mbn)
        stop.setProperty("role", "ghost")
        self.target = QComboBox()
        self.target.setFixedWidth(180)
        read = QPushButton("Read MBN results", clicked=self.read_mbn)
        self.mbn_status = label("MATLAB is not running. Display only, the safety check stays in water.")
        self.mbn_status.setWordWrap(True)
        self.mbn_status.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        for widget in (self.mbn_start, stop, self.target, read):
            bar.addWidget(widget)
        bar.addWidget(self.mbn_status, 1)
        column.addLayout(bar)
        return page

    def margin(self):
        """Circuit threshold margin below the tightest FDA drive limit, from fda_limits.json."""
        return float(self.limits.get("circuit_margin_pct", 12))

    def protocol(self):
        td = self.transducer()
        return {
            "f0_mhz": td["f0_mhz"] or 0.0, "drive_v": self.drive.value(), "sensitivity_kpa_v": td["kpa_per_v"] or 0.0,
            "prf_hz": self.prf.value(), "pulse_ms": self.pulse.value(), "duration_s": self.duration.value(),
            "rest_s": self.rest.value(), "margin_pct": self.margin(), "window": self.window_box.currentText(),
        }

    def board_scene(self):
        """What the simulated safety board sees: shot phase, peak power into 50 ohm and duty cycle."""
        p = self.protocol()
        return {"phase": self.phase, "drive_w": p["drive_v"] ** 2 / 100, "duty": p["prf_hz"] * p["pulse_ms"] / 1000}

    def on_input(self):
        self.refused = False
        if self.counting or self.firing:
            self.cutoff("Protocol changed during emission")
        else:
            if self.phase in ("DONE", "CUT"):
                self.phase = "STANDBY"
                self.elapsed = 0.0
                self.paint_emission()
            if self.watch == "On fire" and self.source.currentIndex() != 2 and self.capture is not None:
                self.capture = None
                self.capture_note = "protocol changed since the last shot"
        self.recompute()

    def on_probe(self):
        self.paint_transducer()
        self.on_input()

    def on_fault(self):
        thermal = "on" if self.fault_thermal.isChecked() else "off"
        over = "on" if self.fault_over.isChecked() else "off"
        self.log(f"Amplifier faults: thermal {thermal}, overload {over}.")
        self.recompute()

    def level(self, ratio):
        if ratio > 1:
            return RED
        if ratio > 0.8:
            return AMBER
        return self.colors["ok"]

    def recompute(self):
        r = safety.evaluate(self.protocol(), self.limits)
        self.result = r
        self.pulses_read.setText(str(r["pulses"]))
        self.paint_fields(r)
        self.paint_readouts(r)
        self.update_signal()
        self.draw_shape()
        self.draw_experiment()
        self.paint_lights(r)
        self.paint_emission()

    def paint_fields(self, r):
        p = self.protocol()
        issues = {}
        for box, key in ((self.prf, "prf_hz"), (self.pulse, "pulse_ms"), (self.duration, "duration_s")):
            if p[key] <= 0:
                issues[box] = "Must be positive."
        if not issues and r["duty"] > 1:
            issues[self.pulse] = issues[self.prf] = "The pulse is longer than the PRF period."
        if not r["errors"] and p["drive_v"] > r["v_threshold"]:
            issues[self.drive] = f"Above the circuit threshold {r['v_threshold']:.2f} V."
        for box in (self.drive, self.pulse, self.prf, self.off, self.duty, self.duration, self.rest):
            issue = issues.get(box, "")
            box.setProperty("invalid", bool(issue))
            box.setToolTip(f"{self.field_tips[box]}\n\n⚠ {issue}" if issue else self.field_tips[box])
            repolish(box)

    def paint_readouts(self, r):
        c = self.colors
        measured = self.transducer()["kpa_per_v"] is not None
        calibrated = measured and not r["errors"]
        for key in ("pressure",) + safety.KEYS:
            if not calibrated:
                why = f"Needs kpa_per_v in {safety.TRANSDUCERS_FILE.name}." if not measured else "Incomplete protocol."
                self.paint_readout(key, "-", c["muted"], None, why)
                continue
            if key == "pressure":
                pmax = min(r["pmax_mpa"].values())
                ratio = r["pressure_mpa"] / pmax
                self.paint_readout(key, f"{r['pressure_mpa']:.3f}", self.level(ratio), ratio,
                                   f"Peak pressure in water = pressure per volt x drive.\nMax allowed by the tightest limit "
                                   f"({self.limits['limits'][r['binding']]['label']}): {pmax:.3f} MPa.")
            else:
                lim = self.limits["limits"][key]
                ratio = r["ratio"][key]
                self.paint_readout(key, fmt(r[key]), self.level(ratio), ratio,
                                   f"{FORMULAS[key]}\nLimit {lim['max']:g} {lim['unit']}.\n"
                                   f"Max drive for this limit: {r['vmax'][key]:.2f} V.")
        drive = self.drive.value()
        if r["errors"]:
            self.paint_readout("drive", f"{drive:.2f}", c["text"], None, "Circuit threshold unknown: incomplete protocol.")
        else:
            ratio = drive / r["v_threshold"]
            self.paint_readout("drive", f"{drive:.2f}", RED if ratio > 1 else self.level(ratio), ratio,
                               f"Circuit threshold {r['v_threshold']:.2f} V = tightest drive limit "
                               f"({self.limits['limits'][r['binding']]['label']}, {r['v_limit']:.2f} V) "
                               f"minus the {self.margin():g} % margin.")

    def paint_readout(self, key, text, color, ratio, tip):
        row = self.readouts[key]
        row["value"].setText(text)
        row["value"].setStyleSheet(f"color: {color}")
        row["gauge"].set_value(ratio or 0, color)
        row["foot"].setText("" if ratio is None else f"{100 * ratio:.0f} %")
        for widget in row["row"]:
            widget.setToolTip(tip)

    def on_source(self):
        index = self.source.currentIndex()
        self.capture = None
        self.shot_time = None
        self.capture_note = ""
        self.acquire_button.setVisible(index == 2)
        self.ratio.setVisible(index != 0)
        for button in self.watch_buttons:
            button.setEnabled(index != 2)
        self.log("Signal source: " + self.source.currentText() + ".")
        self.sync_scope()
        self.recompute()

    def on_watch(self, index):
        self.watch = list(WATCH)[index]
        self.capture = None
        self.shot_time = None
        self.capture_note = ""
        self.log(f"Scope view: {self.watch}.")
        self.sync_scope()
        self.recompute()

    def on_ratio(self):
        if self.scope is not None:
            self.scope.ratio = self.ratio.value()
        if self.capture is not None and self.capture["source"] == "csv":
            self.capture = None
            self.capture_note = "probe ratio changed, load the file again"
        self.recompute()

    def acquire(self):
        protocol = self.protocol()
        if not signals.valid(protocol):
            self.capture_note = "set f0, PRF and pulse first"
            self.render_plots()
            return
        path, _ = QFileDialog.getOpenFileName(self, "Scope export", str(safety.ROOT), "CSV (*.csv *.txt)")
        if not path:
            return
        try:
            self.capture = signals.load_csv(path, protocol, self.ratio.value())
            self.log(f"Signal loaded from {path}.")
        except (OSError, ValueError) as err:
            self.capture = None
            self.capture_note = "file not readable, see the log"
            self.log(f"CSV load failed: {err}")
        self.recompute()

    def watching(self):
        """True when the scope should be recording now: always in Live, only during the sonication in On fire."""
        return self.watch == "Live" or self.firing

    def line_state(self):
        return "firing" if self.firing else "test" if self.test_on else "idle"

    def update_signal(self):
        protocol = self.protocol()
        valid = signals.valid(protocol)
        if self.scope is not None:
            self.scope.protocol = protocol
        if self.source.currentIndex() == 0 and self.watching():
            self.capture = signals.simulate_line(protocol, self.line_state(), self.seed) if valid else None
            if self.firing:
                self.shot_time = datetime.now()
        self.measured = signals.analyze(self.capture, protocol) if valid and self.capture else None
        self.render_plots()

    def refresh_live(self):
        """Live view between sonications; during one, on_tick drives the refresh at its own pace."""
        if self.firing or self.result is None or self.source.currentIndex() != 0 or self.watch != "Live":
            return
        self.seed += 1
        self.update_signal()
        self.paint_lights(self.result)

    def sync_scope(self):
        """Runs the AD3 acquisition thread only while the selected view needs it."""
        wanted = self.source.currentIndex() == 1 and self.watching()
        if wanted and self.scope is None:
            for old in self.retired:
                old.wait()
            self.retired = []
            self.scope = ScopeWorker(self.protocol(), self.ratio.value())
            self.scope.captured.connect(self.on_scope)
            self.scope.failed.connect(self.on_scope_error)
            self.scope.start()
        elif not wanted and self.scope is not None:
            self.stop_scope()

    def stop_scope(self):
        """Asks the thread to stop after its current record, without blocking the interface."""
        scope, self.scope = self.scope, None
        if scope is not None:
            scope.captured.disconnect(self.on_scope)
            scope.failed.disconnect(self.on_scope_error)
            scope.requestInterruption()
            self.retired = [old for old in self.retired if old.isRunning()] + [scope]

    def on_scope(self, capture):
        protocol = self.protocol()
        self.capture = capture
        self.capture_note = ""
        if self.firing:
            self.shot_time = datetime.now()
        self.measured = signals.analyze(capture, protocol) if signals.valid(protocol) else None
        self.render_plots()
        self.paint_lights(self.result)

    def on_scope_error(self, message):
        if self.scope is not None:
            self.retired.append(self.scope)
        self.scope = None
        self.capture = None
        self.capture_note = "AD3 unavailable, see the log"
        self.log("AD3 scope: " + message)
        self.render_plots()

    def render_plots(self, *_):
        c = self.colors
        protocol = self.protocol()
        valid = signals.valid(protocol)
        self.paint_legend(protocol, valid)
        empty = {"curves": [], "lines": []}
        shape_only = valid and protocol["drive_v"] <= 0
        preview = dict(protocol, drive_v=1.0) if shape_only else protocol
        if self.page_views() == SHOT_VIEWS:
            self.render_shot()
            return
        for view in self.page_views():
            plot = self.plots[view]
            layer = self.layers[view]
            if not valid:
                self.draw(view, "measured", empty, None, None, 1, 1)
                self.draw(view, "theory", empty, None, None, 1, 1)
                for dim in layer["dims"]:
                    dim.show(False)
                plot.setXRange(0, 1, padding=0)
                plot.setYRange(0, 1, padding=0)
                layer["note"].setText("Set f0, PRF and pulse duration")
                layer["note"].setColor(c["muted"])
                layer["note"].setPos(0.5, 0.5)
                self.label_plot(view, "", "")
                continue
            drive_view = view in DRIVE_VIEWS
            theory = signals.plot_spec(view, preview if drive_view else protocol, self.result, self.limits)
            if shape_only and drive_view:
                theory["lines"] = []
            measured = signals.plot_spec(view, protocol, self.result, self.limits, self.capture) if self.capture else None
            if measured is not None and view != "Intensity":
                measured["lines"] = []
            if view == "Spectrum":
                span = (-70, 5)
                ys, yp = 1, ""
            else:
                values = [np.asarray(y) for spec in (theory, measured) if spec for _, y in spec["curves"]]
                values += [np.asarray(spec["lines"]) for spec in (theory, measured) if spec and spec["lines"]]
                top = max([float(np.abs(v).max()) for v in values if v.size] + [0]) * 1.3 or 1
                if drive_view:
                    top = max(top, preview["drive_v"] * 1.7)
                low = min([float(v.min()) for v in values if v.size] + [0])
                ys, yp = pg.siScale(top)
                span = ((-0.03 * top if low >= 0 else -top) * ys, top * ys)
            xs, xp = pg.siScale(max(abs(value) for value in theory["xrange"]))
            unit = "dB re peak" if view == "Spectrum" else f"{yp}{theory['y'][1]}"
            digits = ".2f" if unit == "V" else ".3g"
            labels = [f"{LINE_NAMES[view]} {theory['lines'][0] * ys:{digits}} {unit}"] if theory["lines"] else []
            measured_labels = [f"measured ISPTA {measured['lines'][0] * ys:.3g} {unit}"] if measured and measured["lines"] else []
            self.draw(view, "measured", measured or empty, pg.mkPen(c["measured"], width=1.5), c["measured"], xs, ys,
                      measured_labels)
            self.draw(view, "theory", theory, pg.mkPen(c["primary"], width=2.2), RED, xs, ys, labels)
            plot.setXRange(*(value * xs for value in theory["xrange"]), padding=0)
            plot.setYRange(*span, padding=0)
            layer["note"].setText(theory["missing"] or (measured["missing"] if measured else ""))
            layer["note"].setColor(c["muted"])
            layer["note"].setPos(sum(theory["xrange"]) / 2 * xs, sum(span) / 2)
            if shape_only and drive_view:
                unit = "shape at 1 V"
            self.label_plot(view, f"{theory['x'][0].capitalize()} ({xp}{theory['x'][1]})",
                            f"{theory['y'][0].capitalize()} ({unit})", "preview" if shape_only and drive_view else "")
            self.annotate(view, preview, xs, ys, not shape_only)

    def render_shot(self):
        """Shot page: every pulse sent since the start, the last pulses scrolling, the carrier now."""
        c = self.colors
        protocol = self.protocol()
        empty = {"curves": [], "lines": []}
        if not signals.valid(protocol) or self.result["errors"]:
            for view in SHOT_VIEWS:
                self.draw(view, "measured", empty, None, None, 1, 1)
                self.draw(view, "theory", empty, None, None, 1, 1)
                self.layers[view]["note"].setText("Complete the protocol first")
                self.layers[view]["note"].setColor(c["muted"])
                self.layers[view]["note"].setPos(0.5, 0.5)
                self.plots[view].setXRange(0, 1, padding=0)
                self.plots[view].setYRange(0, 1, padding=0)
                self.label_plot(view, "", "")
            return
        simulated = self.source.currentIndex() == 0
        started = self.phase in ("FIRING", "DONE", "CUT")
        sent = self.elapsed if started else 0.0
        total = protocol["duration_s"]
        drive = protocol["drive_v"]
        threshold = self.result["v_threshold"]
        top = max(drive, threshold) * 1.6 or 1
        blue = pg.mkPen(c["primary"], width=2)
        orange = pg.mkPen(c["measured"], width=1.5)
        names = [f"threshold {threshold:.2f} V"]
        pulses = self.result["pulses"]
        done = min(int(sent * protocol["prf_hz"]) + 1, pulses) if sent > 0 else 0
        if self.phase == "FIRING":
            status = f"{sent:.1f} / {total:g} s · pulse {done} / {pulses}"
        elif self.phase in ("DONE", "CUT"):
            status = f"{self.phase.lower()} at {sent:.1f} s · {done} / {pulses} pulses sent"
        elif self.phase == "ARMED":
            status = "arming, starts in a few seconds"
        else:
            status = "waiting for the shot"

        edges, peak = signals.shot_timeline(protocol, sent, False)
        steps = np.repeat(edges, 2)[1:-1]
        sent_spec = {"curves": [(steps, np.repeat(peak, 2))], "lines": [threshold]}
        sim_spec = empty
        if simulated and started:
            _, real = signals.shot_timeline(protocol, sent, True)
            sim_spec = {"curves": [(steps, np.repeat(real, 2))], "lines": []}
        self.draw("Timeline", "measured", sim_spec, orange, None, 1, 1)
        self.draw("Timeline", "theory", sent_spec, blue, RED, 1, 1, names)
        fill = QColor(c["primary"])
        fill.setAlpha(60)
        curve = self.layers["Timeline"]["theory"]["curves"][0]
        curve.setFillLevel(0)
        curve.setBrush(pg.mkBrush(fill))
        self.plots["Timeline"].setXRange(0, total, padding=0)
        self.plots["Timeline"].setYRange(-0.03 * top, top, padding=0)
        self.layers["Timeline"]["note"].setText("" if started else status)
        self.layers["Timeline"]["note"].setColor(c["muted"])
        self.layers["Timeline"]["note"].setPos(total / 2, top / 2)
        self.label_plot("Timeline", "Time since start (s)", "Drive (V)", status)

        span = min(max(3 / protocol["prf_hz"], 4 * protocol["pulse_ms"] / 1000), total)
        stop = max(sent, span)
        t, env = signals.shot_window(protocol, stop - span, sent, False) if started else (np.array([0, span]), np.zeros(2))
        sent_spec = {"curves": [(t, env), (t, -env)], "lines": [threshold, -threshold]}
        sim_spec = empty
        if simulated and started:
            t, env = signals.shot_window(protocol, stop - span, sent, True)
            sim_spec = {"curves": [(t, env), (t, -env)], "lines": []}
        self.draw("Window", "measured", sim_spec, orange, None, 1, 1)
        self.draw("Window", "theory", sent_spec, blue, RED, 1, 1, names)
        self.plots["Window"].setXRange(stop - span, stop, padding=0)
        self.plots["Window"].setYRange(-top, top, padding=0)
        self.layers["Window"]["note"].setText("" if started else "nothing sent yet")
        self.layers["Window"]["note"].setColor(c["muted"])
        self.layers["Window"]["note"].setPos(stop - span / 2, 0.5 * top)
        self.label_plot("Window", "Time since start (s)", "Drive (V)", f"last {span * 1000:.3g} ms")

        theory = signals.plot_spec("Carrier", protocol, self.result, self.limits)
        measured = signals.plot_spec("Carrier", protocol, self.result, self.limits, self.capture) if self.capture else None
        if measured is not None:
            measured["lines"] = []
        xs, xp = pg.siScale(max(abs(value) for value in theory["xrange"]))
        self.draw("Now", "measured", measured or empty, orange, None, xs, 1)
        self.draw("Now", "theory", theory, pg.mkPen(c["primary"], width=1.2, style=Qt.DotLine), RED, xs, 1, names)
        self.plots["Now"].setXRange(*(value * xs for value in theory["xrange"]), padding=0)
        self.plots["Now"].setYRange(-top, top, padding=0)
        self.layers["Now"]["note"].setText("")
        self.label_plot("Now", f"Time ({xp}s)", "Drive (V)", self.scope_status())

    def annotate(self, view, protocol, xs, ys, calibrated):
        """Dimension arrows on the drive views: pulse duration, PRI, carrier period."""
        if view not in DRIVE_VIEWS:
            return
        c = self.colors
        dims = self.layers[view]["dims"]
        fill = QColor(c["plot"])
        fill.setAlpha(225)
        a = protocol["drive_v"]
        width = protocol["pulse_ms"] / 1000
        period = 1 / protocol["prf_hz"]
        duty = 100 * protocol["prf_hz"] * width
        amplitude = f"  ·  {a:.2f} Vpk" if calibrated else ""
        dims[0].set(0, width * xs, 1.12 * a * ys, f"T<sub>RF</sub> {protocol['pulse_ms']:g} ms  ·  {protocol['window']}",
                    c["text"], fill)
        dims[1].set(0, period * xs, -1.22 * a * ys, f"PRI {1000 * period:g} ms  ·  PRF {protocol['prf_hz']:g} Hz  ·  "
                    f"duty {duty:.3g} %{amplitude}", c["text"], fill, below=True)

    def label_plot(self, view, bottom, left, note=""):
        """Title and axis names, only touched when they change so live frames stay cheap."""
        c = self.colors
        key = (bottom, left, note, c["text"])
        if self.layers[view].get("labels") == key:
            return
        self.layers[view]["labels"] = key
        plot = self.plots[view]
        extra = f"<span style='color:{c['muted']}; font-weight:normal'>&nbsp;&nbsp;·&nbsp;&nbsp;{note}</span>" if note else ""
        plot.setTitle(f"<b>{TITLES[view]}</b>{extra}", color=c["text"], size="10pt")
        plot.getPlotItem().titleLabel.setMinimumWidth(0)
        style = {"color": c["text"], "font-size": "9pt"}
        plot.setLabel("bottom", bottom, **style)
        plot.setLabel("left", left, **style)

    def paint_legend(self, protocol, valid):
        c = self.colors
        if not valid:
            self.legend.setText("Set f0, PRF and pulse to draw the waveforms.")
            self.legend.setToolTip("")
            return
        swatch = "<span style='color:{}; font-size:13pt; font-weight:bold'>▬</span>"
        theory = f"{swatch.format(c['primary'])} " + ("Planned (shape at 1 V)" if protocol["drive_v"] <= 0 else "Planned")
        name = "Simulated" if self.source.currentIndex() == 0 else "Measured"
        measured = f"{swatch.format(c['measured'])} {name}: <b>{self.scope_status()}</b>"
        if self.measured is None:
            self.legend.setToolTip("")
        else:
            summary = self.measured_summary()
            self.legend.setToolTip((f"<b>{summary}</b><br><br>" if summary else "") + self.measured_text(protocol))
        self.legend.setText(f"{theory}&nbsp;&nbsp;&nbsp;{measured}")

    def scope_status(self):
        source = self.source.currentIndex()
        if source == 2:
            return "CSV file" if self.capture is not None else self.capture_note or "load a scope export"
        if self.capture is None and self.capture_note:
            return self.capture_note
        if self.watch == "Live":
            if source == 1:
                return "live" if self.capture is not None else "live, waiting for the AD3"
            return {"idle": "live, line idle", "test": "live, test tone 500 kHz", "firing": "live, firing"}[self.line_state()]
        if self.firing:
            return "recording the shot"
        if self.capture is not None and self.shot_time is not None:
            return f"last shot at {self.shot_time:%H:%M:%S}"
        return "waiting for a shot"

    def threshold_line(self, plot):
        line = pg.InfiniteLine(angle=0, movable=False, label=" ", labelOpts={"position": 0.98, "anchors": [(1, 1), (1, 1)]})
        line.label.setFont(QFont("Segoe UI", 8, QFont.Bold))
        plot.addItem(line)
        return line

    def paint_line(self, line, value, color, text):
        fill = QColor(self.colors["plot"])
        fill.setAlpha(225)
        line.setPos(value)
        line.setPen(pg.mkPen(color, width=1.4, style=Qt.DashLine))
        line.label.setFormat(text)
        line.label.setColor(color)
        line.label.fill = pg.mkBrush(fill)

    def draw(self, view, layer, spec, pen, line_color, xs, ys, labels=()):
        """Moves the data of one reusable layer, so live frames do not rebuild the plot items."""
        plot = self.plots[view]
        pool = self.layers[view].setdefault(layer, {"curves": [], "lines": []})
        while len(pool["curves"]) < len(spec["curves"]):
            curve = plot.plot(antialias=layer == "theory")
            curve.setZValue(2 if layer == "theory" else 1)
            pool["curves"].append(curve)
        while len(pool["lines"]) < len(spec["lines"]):
            pool["lines"].append(self.threshold_line(plot))
        for index, curve in enumerate(pool["curves"]):
            curve.setVisible(index < len(spec["curves"]))
            if index < len(spec["curves"]):
                x, y = spec["curves"][index]
                curve.setData(np.asarray(x) * xs, np.asarray(y) * ys)
                curve.setPen(pen)
        for index, line in enumerate(pool["lines"]):
            line.setVisible(index < len(spec["lines"]))
            if index < len(spec["lines"]):
                self.paint_line(line, spec["lines"][index] * ys, line_color, labels[index] if index < len(labels) else "")

    def measured_summary(self):
        m = self.measured
        parts = []
        if m["vpk"] is not None:
            parts.append(f"{m['vpk']:.2f} Vpk")
        if m["f_mhz"] is not None:
            parts.append(f"{m['f_mhz']:.3f} MHz")
        return " · ".join(parts)

    def measured_text(self, protocol):
        m = self.measured
        rows = [("", "measured", "theory")]
        if m["vpk"] is not None:
            rows.append(("amplitude", f"{m['vpk']:.2f} Vpk", f"{protocol['drive_v']:.2f} Vpk"))
        if m["f_mhz"] is not None:
            rows.append(("frequency", f"{m['f_mhz']:.3f} MHz", f"{protocol['f0_mhz']:.3f} MHz"))
        if m["pulse_ms"] is not None:
            rows.append(("pulse", f"{m['pulse_ms']:.2f} ms", f"{protocol['pulse_ms']:g} ms"))
        if m["prf_hz"] is not None:
            rows.append(("PRF", f"{m['prf_hz']:.1f} Hz", f"{protocol['prf_hz']:g} Hz"))
        cells = "".join(f"<tr><td>{a}</td><td align='right'>&nbsp;&nbsp;{b}</td><td align='right'>&nbsp;&nbsp;{c}</td></tr>"
                        for a, b, c in rows)
        return f"<table>{cells}</table>"

    def measured_over(self):
        m = self.measured
        return m is not None and m["vpk"] is not None and not self.result["errors"] and m["vpk"] > self.result["v_threshold"]

    def paint_light(self, key, level, text):
        tones = {"ok": self.colors["ok"], "bad": RED, "warn": AMBER, "idle": self.colors["muted"]}
        lamp, state, name = self.lights[key]
        lamp.setStyleSheet(f"background: {tones[level]}; border-radius: 5px")
        state.setText(text)
        state.setStyleSheet(f"color: {tones[level]}; font-weight: bold")
        state.setToolTip(name.toolTip())

    def paint_lights(self, r):
        ready = not r["errors"]
        limits_ok = ready and all(r["ratio"][key] <= 1 for key in safety.KEYS)
        if not ready:
            self.paint_light("fda", "idle", "incomplete")
            self.paint_light("drive", "idle", "-")
        else:
            self.paint_light("fda", "ok" if limits_ok else "bad", "within" if limits_ok else "exceeded")
            drive_ok = self.drive.value() <= r["v_threshold"]
            self.paint_light("drive", "ok" if drive_ok else "bad", f"{self.drive.value():.2f} / {r['v_threshold']:.2f} V")
        if self.measured is None or self.measured["vpk"] is None:
            self.paint_light("measured", "idle", "no capture")
        else:
            sim = " (sim)" if self.capture["source"] == "sim" else ""
            self.paint_light("measured", "bad" if self.measured_over() else "ok", f"{self.measured['vpk']:.2f} V{sim}")
        self.paint_light("estop", "ok" if self.estop else "bad", "closed" if self.estop else "open")
        amp_ok = not self.fault_thermal.isChecked() and not self.fault_over.isChecked()
        self.paint_light("amp", "ok" if amp_ok else "bad", "ready" if amp_ok else "fault")
        m = self.mbn
        if not m["ready"]:
            self.paint_light("mbn", "idle", "not read")
            for read in self.target_reads.values():
                read.setText("-")
                read.setStyleSheet("")
        else:
            f0 = self.protocol()["f0_mhz"]
            match = abs(m["freq_mhz"] - f0) <= 0.05
            self.paint_light("mbn", "ok" if match else "warn", "match" if match else f"{m['freq_mhz']:.2f} MHz")
            self.target_reads["target"].setText(str(m["target"]))
            self.target_reads["pose"].setText(str(m["pose"]))
            self.target_reads["freq"].setText(f"{m['freq_mhz']:.3f} MHz")
            self.target_reads["freq"].setStyleSheet("" if match else f"color: {AMBER}")
            self.target_reads["freq"].setToolTip("" if match else f"Differs from f0 = {f0:.3f} MHz.")

    def paint_emission(self, elapsed=0.0):
        c = self.colors
        self.estop_button.setText("Subject e-stop closed" if self.estop else "Subject e-stop open")
        self.estop_button.setToolTip("Simulated subject e-stop. Click to " + ("open it." if self.estop else "close it."))
        state = "ok" if self.estop else "bad"
        self.estop_button.setStyleSheet(f"background: {c[state + '_bg']}; color: {c[state + '_fg']}; "
                                        f"border: 1px solid {c[state + '_fg']}; font-weight: bold")
        self.test_button.setText("Stop test tir" if self.test_on else "Test tir  (AD3, 500 kHz)")
        self.test_button.setProperty("role", "danger" if self.test_on else "ghost")
        repolish(self.test_button)
        self.paint_status(elapsed)

    def paint_status(self, elapsed=0.0):
        """Header pill: whether Arm would pass and why not, then the countdown or the shot progress."""
        c = self.colors
        total = self.duration.value()
        pulses = self.result["pulses"] if self.result else 0
        tone = PHASE_TONES[self.phase]
        progress = None
        if self.phase == "ARMED":
            head, detail = "Armed", f"firing in {max(1, math.ceil(3 - elapsed))} s"
        elif self.phase == "FIRING":
            done = min(int(elapsed * self.prf.value()) + 1, pulses)
            head, detail = "Firing", f"{elapsed:.0f} / {total:g} s · pulse {done} / {pulses}"
            progress = min(elapsed / total, 1) if total else 1
        elif self.phase == "DONE":
            head, detail = "Done", f"{total:g} s, {pulses} pulses"
        elif self.phase == "CUT":
            head, detail = "Cut", self.note
        elif self.refused:
            head, detail, tone = "Refused", self.note, "bad"
        else:
            reason = self.arm_block() if self.result else "computing"
            head, detail, tone = ("Not ready", reason, "warn") if reason else ("Ready", f"{total:g} s, {pulses} pulses", "ok")
        shown = (head, detail, tone, None if progress is None else round(progress, 3))
        if shown == self.phase_shown:
            return
        self.phase_shown = shown
        metrics = self.phase_label.fontMetrics()
        bold = QFont(self.phase_label.font())
        bold.setBold(True)
        room = self.phase_label.width() - 36 - metrics.horizontalAdvance("●   ") - QFontMetrics(bold).horizontalAdvance(head)
        text = f"● <b>{head}</b>&nbsp;&nbsp;{html.escape(metrics.elidedText(detail, Qt.ElideRight, room))}"
        self.phase_label.setText(text)
        self.phase_label.setToolTip(f"{head}: {detail}\nSimulated emission: no RF is sent to the amplifier.")
        fill = c[tone + "_bg"]
        if progress is not None:
            done = tint(c[tone + "_fg"], 0.25)
            fill = (f"qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {done}, stop:{progress:.3f} {done}, "
                    f"stop:{min(progress + 0.001, 1):.3f} {c[tone + '_bg']}, stop:1 {c[tone + '_bg']})")
        self.phase_label.setStyleSheet(f"background: {fill}; color: {c[tone + '_fg']}; border-radius: 14px; "
                                       f"border: 1px solid {tint(c[tone + '_fg'], 0.3)}; padding: 0 12px")

    def arm_block(self):
        r = self.result
        td = self.transducer()
        if not td["name"]:
            return f"No transducer: check {safety.TRANSDUCERS_FILE.name}."
        if td["kpa_per_v"] is None:
            return f"{td['name']} has no pressure per volt: set kpa_per_v in {safety.TRANSDUCERS_FILE.name}."
        if r["errors"]:
            return r["errors"][0]
        if not r["ok"]:
            return r["failures"][0]
        if self.firing and self.measured_over():
            return f"Measured amplitude {self.measured['vpk']:.2f} V is above the circuit threshold {r['v_threshold']:.2f} V."
        if not self.estop:
            return "Subject e-stop is open."
        if self.fault_thermal.isChecked() or self.fault_over.isChecked():
            return "Amplifier reports a fault."
        return self.board.arm_block()

    def arm(self):
        if self.counting or self.firing:
            return
        reason = self.arm_block()
        if reason:
            self.phase = "STANDBY"
            self.refused = True
            self.note = reason
            self.log("Arming refused: " + reason)
            self.paint_emission()
            return
        self.refused = False
        self.counting = True
        self.t0 = time.monotonic()
        self.seed = 0
        self.elapsed = 0.0
        self.phase = "ARMED"
        self.outcome = ""
        if self.watch == "On fire" and self.source.currentIndex() != 2:
            self.capture = None
            self.shot_time = None
            self.capture_note = ""
            self.measured = None
        self.show_page(list(PAGES).index("Shot"))
        self.log(f"Armed: {self.drive.value():.2f} V, threshold {self.result['v_threshold']:.2f} V, {self.duration.value():g} s.")
        self.paint_emission()

    def disarm(self):
        self.stop_tone()
        if self.counting or self.firing:
            self.cutoff("Stopped by the operator")
            return
        self.phase = "STANDBY"
        self.refused = False
        self.paint_emission()

    def emergency(self):
        """Cut at once (firmware STOP, then the console), and only then ask whether to latch the board."""
        sent = self.board.emergency()
        self.stop_tone()
        if self.counting or self.firing:
            self.cutoff("Emergency stop" + ("" if sent else " (safety board not connected)"))
        if self.confirming:
            return
        self.confirming = True
        try:
            if not sent:
                self.log("EMERGENCY STOP: safety board not connected, hardware stop NOT sent. Use the physical stop.")
                QMessageBox.warning(self, "Emergency stop", "The console emission is stopped.\n\nThe safety board is "
                                    "NOT connected: no hardware stop was sent. Use the physical stop if needed.")
                return
            self.log("EMERGENCY STOP: emission stopped, STOP sent to the safety board.")
            box = QMessageBox(QMessageBox.Warning, "Emergency stop", "Emission stopped. The safety board received "
                              "STOP: Out and CONFIG_VALID are low, CLEAR_N has dropped the arming.", parent=self)
            box.setInformativeText("Are you sure you want an emergency stop?\nThe board will stay in FAULT and refuse "
                                   "any configuration until Clear faults in the Safety board tab.")
            latch = box.addButton("Yes, emergency stop", QMessageBox.DestructiveRole)
            plain = box.addButton("No, plain stop", QMessageBox.RejectRole)
            latch.setProperty("role", "danger")
            plain.setProperty("role", "ghost")
            for button in (latch, plain):
                repolish(button)
            box.setDefaultButton(plain)
            box.setEscapeButton(plain)
            box.exec()
            if box.clickedButton() is latch:
                self.log("EMERGENCY STOP confirmed: ESTOP sent, the board latches in FAULT.")
                self.board.latch()
            else:
                self.log("Emergency stop not latched: plain STOP only, the board can be configured again.")
        finally:
            self.confirming = False

    def stop_tone(self):
        if self.test_on:
            self.log("Test tir: " + waveforms.sine("stop")[0])
            self.test_on = False
            self.paint_emission()

    def cutoff(self, why):
        elapsed = time.monotonic() - self.t0
        self.elapsed = elapsed if self.firing else 0.0
        self.counting = False
        self.firing = False
        self.phase = "CUT"
        self.note = why
        self.outcome = "Cut: " + why
        self.log("Emission cut: " + why)
        self.end_shot()

    def on_tick(self):
        if not (self.counting or self.firing):
            self.paint_status()
            return
        reason = self.arm_block()
        if reason:
            self.cutoff(reason)
            return
        elapsed = time.monotonic() - self.t0
        if self.counting:
            if elapsed < 3:
                self.paint_status(elapsed)
                return
            self.counting = False
            self.firing = True
            self.t0 = time.monotonic()
            self.phase = "FIRING"
            self.log("Emission started (simulated).")
            self.paint_emission()
            self.sync_scope()
            return
        total = self.duration.value()
        if elapsed >= total:
            self.firing = False
            self.elapsed = total
            self.phase = "DONE"
            self.outcome = "Completed within limits"
            self.log(f"Emission completed: {total:g} s, {self.result['pulses']} pulses.")
            self.end_shot()
        else:
            self.paint_status(elapsed)
            self.sample_live(elapsed)

    def end_shot(self):
        """Back to the idle line in Live, last shot kept on screen in On fire."""
        self.paint_emission()
        self.sync_scope()
        self.render_plots()

    def sample_live(self, elapsed):
        """One 100 ms frame of the sonication with a fresh simulated record."""
        self.seed += 1
        self.elapsed = elapsed
        if self.source.currentIndex() == 0:
            self.update_signal()
            self.paint_lights(self.result)
        elif self.page_views() == SHOT_VIEWS:
            self.render_shot()

    def toggle_estop(self):
        self.estop = not self.estop
        self.log("Subject e-stop " + ("closed." if self.estop else "opened."))
        if not self.estop and self.test_on:
            self.log("Test tir: " + waveforms.sine("stop")[0])
            self.test_on = False
        self.recompute()
        if not self.estop and (self.counting or self.firing):
            self.cutoff("E-stop opened")

    def test_tir(self):
        if self.test_on:
            message = waveforms.sine("stop")[0]
            self.test_on = False
        else:
            message, self.test_on = waveforms.sine("start")
        self.log("Test tir: " + message)
        self.paint_emission()

    def start_mbn(self):
        self.mbn_status.setText(self.bridge.start())

    def stop_mbn(self):
        self.bridge.stop()
        self.detach_mbn()
        self.mbn_status.setText("MATLAB stopped.")

    def attach_mbn(self):
        hwnd = mbn.find_window()
        if not hwnd:
            return
        self.mbn_window = QWindow.fromWinId(hwnd)
        self.mbn_container = QWidget.createWindowContainer(self.mbn_window, self.mbn_host)
        self.mbn_host.layout().addWidget(self.mbn_container)
        self.mbn_placeholder.hide()
        self.log("MBN window embedded.")

    def detach_mbn(self):
        if self.mbn_container is not None:
            self.mbn_container.setParent(None)
            self.mbn_container.deleteLater()
        self.mbn_container = None
        self.mbn_window = None
        self.mbn_placeholder.show()

    def poll_mbn(self):
        if not self.bridge.running():
            if self.mbn_container is not None:
                self.detach_mbn()
                self.mbn_status.setText("MATLAB closed.")
            return
        if self.mbn_container is None:
            self.attach_mbn()
        info = self.bridge.status()
        if info is None:
            return
        self.mbn_info = info
        labels = [str(name) for name in info["labels"]]
        current = [self.target.itemText(index) for index in range(self.target.count())]
        if labels and labels != current:
            self.target.clear()
            self.target.addItems(labels)
        if info.get("ready"):
            self.mbn_status.setText(f"Results ready in {info['folder']} at {info['freq_mhz']:.3f} MHz.")
        elif info.get("alive"):
            self.mbn_status.setText("Waiting for results: " + ", ".join(info["missing"]))

    def read_mbn(self):
        info = self.mbn_info
        self.mbn = self.blank_mbn()
        if not info or not info.get("ready"):
            self.mbn_status.setText("No MBN results to read yet.")
        else:
            hits = [t for t in info["targets"] if t["name"] == self.target.currentText()]
            if not hits:
                self.mbn_status.setText(f"No map for {self.target.currentText()} in this folder.")
            else:
                t = hits[0]
                self.mbn = {"ready": True, "folder": info["folder"], "target": t["name"], "pose": t["pose"],
                            "freq_mhz": info["freq_mhz"], "intensity": t["intensity"]}
                self.mbn_status.setText(f"{t['name']}: pose {t['pose']} at {info['freq_mhz']:.3f} MHz, relative intensity "
                                        f"{t['intensity']:.3g} (not a calibrated pressure).")
                self.log("MBN read: " + self.mbn_status.text())
        self.recompute()

    def export_report(self):
        folder = safety.ROOT / "reports"
        folder.mkdir(exist_ok=True)
        now = datetime.now()
        file = folder / f"session_{now:%Y%m%d_%H%M%S}.json"
        r = self.result
        payload = {
            "app": "python", "time": now.isoformat(timespec="seconds"),
            "phase": self.phase, "outcome": self.outcome, "limits": self.limits, "protocol": self.protocol(),
            "transducer": self.transducer(),
            "result": {key: value for key, value in r.items() if key not in ("errors", "failures")},
            "errors": r["errors"], "failures": r["failures"], "mbn": self.mbn,
            "signal": {"source": self.capture["source"] if self.capture else None, "probe_ratio": self.ratio.value(), "measured": self.measured},
            "log": self.log_lines,
        }
        file.write_text(json.dumps(finite(payload), indent=2), encoding="utf-8")
        self.log(f"Exported {file}")

    def open_reports(self):
        folder = safety.ROOT / "reports"
        folder.mkdir(exist_ok=True)
        os.startfile(folder)

    def log(self, text):
        self.log_lines.insert(0, f"{datetime.now():%H:%M:%S}  {text}")
        del self.log_lines[200:]
        self.log_view.setPlainText("\n".join(self.log_lines))

    def apply_style(self):
        c = self.colors
        self.setStyleSheet(f"""
            QMainWindow, QWidget#page {{ background: {c['page']}; }}
            QFrame#header {{ background: {c['card']}; border-bottom: 2px solid {c['border']}; }}
            QFrame#card {{ background: {c['card']}; border: 1px solid {c['border']}; border-radius: 8px; }}
            QFrame#rule {{ background: {c['rule']}; border: none; }}
            QLabel {{ color: {c['text']}; background: transparent; border: none; }}
            QLabel[role="muted"] {{ color: {c['muted']}; }}
            QLabel[role="section"] {{ color: {c['section']}; }}
            QCheckBox {{ color: {c['text']}; }}
            QPushButton {{ background: {c['primary']}; color: white; border: none; padding: 7px 14px; border-radius: 6px;
                font-weight: bold; }}
            QPushButton:hover {{ background: {c['info_fg']}; }}
            QPushButton[role="ghost"] {{ background: {c['card']}; color: {c['text']}; border: 1px solid {c['border']}; }}
            QPushButton[role="ghost"]:hover {{ background: {c['hover']}; }}
            QPushButton[role="danger"] {{ background: {RED}; color: white; }}
            QPushButton[role="danger"]:hover {{ background: #b91c1c; }}
            QPushButton[size="small"] {{ padding: 3px 10px; font-weight: normal; }}
            QPushButton#emergency {{ background: #b91c1c; color: white; border: 2px solid #7f1d1d; border-radius: 6px;
                padding: 4px 16px; font-weight: bold; letter-spacing: 1px; }}
            QPushButton#emergency:hover {{ background: #991b1b; }}
            QPushButton#emergency:pressed {{ background: #7f1d1d; }}
            QPushButton[role="seg"] {{ background: {c['field']}; color: {c['text']}; border: 1px solid {c['border']};
                border-radius: 0; padding: 5px 14px; font-weight: normal; }}
            QPushButton[role="seg"][pos="first"] {{ border-top-left-radius: 6px; border-bottom-left-radius: 6px; }}
            QPushButton[role="seg"][pos="last"] {{ border-top-right-radius: 6px; border-bottom-right-radius: 6px;
                border-left: none; }}
            QPushButton[role="seg"][pos="middle"] {{ border-left: none; }}
            QPushButton[role="seg"]:hover {{ background: {c['hover']}; }}
            QPushButton[role="seg"]:checked {{ background: {c['primary']}; color: white; border-color: {c['primary']}; }}
            QSplitter::handle {{ background: transparent; }}
            QScrollArea {{ background: transparent; border: none; }}
            QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
            QScrollBar::handle:vertical {{ background: {tint(c['muted'], 0.45)}; border-radius: 4px; min-height: 30px; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
            QLineEdit, QDoubleSpinBox, QComboBox, QPlainTextEdit {{ background: {c['field']}; color: {c['text']};
                border: 1px solid {c['border']}; border-radius: 6px; padding: 4px 6px; }}
            QLineEdit:focus, QDoubleSpinBox:focus, QComboBox:focus {{ border: 1px solid {c['primary']}; }}
            QDoubleSpinBox[compact="true"], QComboBox[compact="true"] {{ padding: 1px 5px; border-radius: 4px; }}
            QFrame#linked {{ background: {tint(c['primary'], 0.07)}; border: 1px solid {tint(c['primary'], 0.45)};
                border-radius: 6px; }}
            QLabel[role="link"] {{ color: {c['primary']}; font-style: italic; }}
            QDoubleSpinBox[derived="true"] {{ background: {tint(c['primary'], 0.04)}; color: {c['muted']};
                font-style: italic; border-style: dashed; }}
            QDoubleSpinBox[invalid="true"] {{ border: 1px solid {RED}; background: {c['bad_bg']}; }}
            QComboBox QAbstractItemView {{ background: {c['card']}; color: {c['text']}; border: 1px solid {c['border']}; }}
            QTabBar {{ background: {c['card']}; }}
            QTabBar::tab {{ background: {c['card']}; color: {c['muted']}; padding: 8px 18px; border: none;
                border-bottom: 2px solid transparent; }}
            QTabBar::tab:selected {{ color: {c['text']}; border-bottom: 2px solid {c['primary']}; font-weight: bold; }}
            QTabBar::tab:hover {{ color: {c['text']}; }}
            QMessageBox {{ background: {c['card']}; }}
            QToolTip {{ background: {c['card']}; color: {c['text']}; border: 1px solid {c['border']}; padding: 6px; }}
        """)
        for gauge in [row["gauge"] for row in self.readouts.values()]:
            gauge.track = QColor(c["track"])
        self.style_plots()
        self.board.apply_theme(c)
        self.recompute()

    def style_plots(self):
        c = self.colors
        for plot in self.plots.values():
            plot.setBackground(c["plot"])
            plot.setStyleSheet(f"border: 1px solid {c['border']}; border-radius: 6px;")
            plot.showGrid(x=True, y=True, alpha=c["grid"])
            for side in ("left", "bottom"):
                plot.getAxis(side).setPen(pg.mkPen(c["text"], width=1))
                plot.getAxis(side).setTextPen(c["text"])

    def closeEvent(self, event):
        self.clock.stop()
        self.scope_clock.stop()
        self.mbn_clock.stop()
        self.board.shutdown()
        self.stop_scope()
        for scope in self.retired:
            scope.wait()
        if self.test_on:
            waveforms.sine("stop")
        self.bridge.stop()
        self.detach_mbn()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 9))
    window = Console()
    window.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

"""Single-screen tFUS safety console in Python (port of tfus_operator.m)."""

import json
import math
import os
import sys
import time
from datetime import datetime

from PySide6.QtCore import QFileSystemWatcher, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QKeySequence, QShortcut, QWindow
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy, QSplitter, QStackedWidget,
    QTabBar, QVBoxLayout, QWidget,
)
import numpy as np
import pyqtgraph as pg

import mbn
import safety
import timing
from board_view import BoardPanel
import shot_dialog
import signals
from widgets import AMBER, COLORS, GREEN, RED, TONES, Dimension, Gauge, ProportionalSplitter, card, fmt, font, label, number_box, repolish, tint

FORMULAS = {"mi": "MI = p / sqrt(f0)", "isppa": "ISPPA = p² / (2 rho c)", "ispta": "ISPTA = ISPPA x duty cycle"}
TIPS = {
    "Experiment": "Experiment design: ON blocks of pulsed sonication separated by OFF rests.",
    "Shape": "Planned drive envelope, shaped by the pulse window.\nRed dashed: ± max voltage before a FDA limit is exceeded.",
}
TITLES = {"Experiment": "Experiment"}
SESSION_NAMES = {"tr_s": "TR", "on_tr": "TR on", "off_tr": "TR off", "blocks": "blocks", "acq_min": "acquisition"}
PHASE_TONES = {"STANDBY": "info", "FIRING": "ok", "DONE": "info", "CUT": "bad"}
SHOT_KEYS = ("prf_hz", "pulse_ms", "drive_v", "tr_s", "on_tr", "off_tr", "blocks")
SHOT_FOLDER = safety.ROOT / "protocols"


def finite(value):
    """JSON has no infinity."""
    if isinstance(value, dict):
        return {key: finite(item) for key, item in value.items()}
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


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
        self.firing = False
        self.emitting = False
        self.phase = "STANDBY"
        self.outcome = ""
        self.note = ""
        self.refused = False
        self.t0 = 0.0
        self.mbn = self.blank_mbn()
        self.mbn_info = None
        self.mbn_window = None
        self.mbn_container = None
        self.log_lines = []
        self.field_tips = {}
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
        self.tab_bar.setUsesScrollButtons(True)
        self.tab_bar.setElideMode(Qt.ElideNone)
        self.tab_pages = QStackedWidget()
        footer = self.build_log()
        self.board = BoardPanel(self.board_scene, self.log)
        for page, name in ((self.build_safety(), "Console"), (self.build_mbn(), "Neuronavigation (MBN)"),
                           (self.board, "Safety board (STM32)")):
            self.tab_bar.addTab(name)
            self.tab_pages.addWidget(page)
        self.tab_bar.currentChanged.connect(self.tab_pages.setCurrentIndex)
        self.tab_bar.currentChanged.connect(self.place_log)
        self.log_dock = QWidget()
        self.log_dock.setObjectName("page")
        self.log_dock.setMinimumHeight(100)
        QVBoxLayout(self.log_dock).setContentsMargins(10, 0, 10, 10)
        self.log_dock.hide()
        self.body = ProportionalSplitter()
        self.body.setHandleWidth(4)
        self.body.addWidget(self.tab_pages)
        self.body.addWidget(self.log_dock)
        self.body.setCollapsible(0, False)
        self.body.setCollapsible(1, False)
        self.body.fixed[self.log_dock] = self.log_height + 10
        self.body.splitterMoved.connect(self.log_dragged)
        self.graph_split.splitterMoved.connect(self.log_dragged)
        frame = QScrollArea()
        frame.setWidget(self.body)
        frame.setWidgetResizable(True)
        frame.setFrameShape(QFrame.NoFrame)
        frame.viewport().setObjectName("page")
        self.body.setObjectName("page")
        layout.addWidget(self.build_header())
        layout.addWidget(frame, 1)
        layout.addWidget(footer)
        self.setCentralWidget(root)
        self.clock = QTimer(self, interval=100, timeout=self.on_tick)
        self.clock.start()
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
        row.setContentsMargins(6, 4, 10, 1)
        row.setSpacing(8)
        row.addWidget(self.tab_bar, 0, Qt.AlignBottom)
        row.addStretch(1)
        self.phase_label = label()
        self.phase_label.setAlignment(Qt.AlignCenter)
        self.phase_label.setFixedHeight(28)
        self.phase_label.setMinimumWidth(150)
        self.phase_label.hide()
        row.addWidget(self.phase_label)
        for text, slot, tip in (("Import", self.import_shot, "Load shot parameters from a JSON file."),
                                ("Export", self.export_shot, "Save the shot parameters to a JSON file.")):
            button = QPushButton(text, clicked=slot)
            button.setToolTip(tip + "\nTransducer, single pulse, window, transducer voltage, derating and experiment.")
            button.setProperty("role", "ghost")
            button.setProperty("scale", "small")
            button.setFixedHeight(28)
            row.addWidget(button)
        row.addSpacing(6)
        start = QPushButton("Start", clicked=self.start)
        start.setProperty("role", "go")
        start.setToolTip("Shows the shot and its FDA values, then starts on confirmation.\n"
                         "Refused if the transducer voltage exceeds the FDA max.")
        stop = QPushButton("Stop", clicked=self.disarm)
        stop.setToolTip("Stops the console emission.\n"
                        "The safety board is not commanded: use EMERGENCY STOP for a hardware stop.")
        stop.setProperty("role", "danger")
        for button in (start, stop):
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
        left = self.side_column([self.build_transducer(), self.build_exp(), self.build_limits()])
        graphs = QWidget()
        graphs.setObjectName("page")
        column = QVBoxLayout(graphs)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(10)
        column.addWidget(self.build_pulse())
        stack = ProportionalSplitter()
        stack.setHandleWidth(10)
        for widget, weight in ((self.build_shape(), 3), (self.build_experiment(), 2)):
            stack.addWidget(widget)
            stack.weights[widget] = weight
        stack.addWidget(self.log_panel)
        stack.fixed[self.log_panel] = self.log_height
        for index in range(3):
            stack.setCollapsible(index, False)
        self.graph_split = stack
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
        box = number_box()
        box.setRange(low, high)
        box.setDecimals(decimals)
        box.setSingleStep(step)
        box.setValue(value)
        box.valueChanged.connect(self.on_input)
        return box

    def read(self):
        widget = label("-", "read", True)
        widget.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        return widget

    def form(self, title, columns, tip="", head=(), width=100, tone=""):
        """Card with a section title, full-width rows, then label / field rows in side-by-side columns."""
        frame = card(tone)
        grid = QGridLayout(frame)
        grid.setContentsMargins(16, 10, 16, 10)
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
               f"c = {medium['c_m_s']} m/s), no skull, no subject data.\n"
               f"Values come from {safety.TRANSDUCERS_FILE}: edit the file to change them.")
        frame = self.form("Transducer", [
            [("Frequency", reads["f0_mhz"], "Carrier frequency f0."),
             ("Sensitivity", reads["kpa_per_v"], "Peak pressure at the focus in water per peak volt at the transducer input.\n"
                                                 "Every limit is computed from it."),
             ("Focal length", reads["focal_mm"], "Focal distance: depth of the optional FDA derating."),
             ("Aperture", reads["aperture_mm"], "Aperture diameter. Information only.")],
        ], tip, tone="indigo", head=[("Name", self.probe, f"Transducers of {safety.TRANSDUCERS_FILE.name}.\n"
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
            self.probe.addItem(item["name"])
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
        self.tr = self.linked_spin(self.on_session, "tr_s", 2, 0.1, 60, 2)
        self.on_tr = self.linked_spin(self.on_session, "on_tr", 15, 1, 10000, 0)
        self.off_tr = self.linked_spin(self.on_session, "off_tr", 15, 0, 10000, 0)
        self.blocks = self.linked_spin(self.on_session, "blocks", 5, 1, 1000, 0)
        self.acq = self.linked_spin(self.on_session, "acq_min", 5, 0, 10000, 2)
        self.session_derived = "acq_min"
        self.session_values = {"tr_s": 2, "on_tr": 15, "off_tr": 15, "blocks": 5, "acq_min": 5}
        frame = card("teal")
        column = QVBoxLayout(frame)
        column.setContentsMargins(16, 10, 16, 10)
        column.setSpacing(6)
        column.addWidget(label("Experiment", "section", tip="Each block is TR on volumes of sonication, then TR off "
                                                           "volumes of rest.\nAcquisition = blocks x (TR on + TR off) x TR."))
        linked = QFrame()
        linked.setObjectName("linked")
        linked.setToolTip("Blocks and acquisition are linked: set one, the other is computed (shown in italics).")
        grid = QGridLayout(linked)
        grid.setContentsMargins(10, 5, 6, 5)
        grid.setVerticalSpacing(4)
        grid.setColumnStretch(0, 1)
        for row, (text, box, hint) in enumerate((
                ("TR (s)", self.tr, "Repetition time of the MRI: one volume every TR."),
                ("TR<sub>on</sub>", self.on_tr, "ON part of each block, in TR: sonication = TR on x TR."),
                ("TR<sub>off</sub>", self.off_tr, "OFF part after each ON, in TR: rest = TR off x TR."),
                ("Blocks", self.blocks, "Number of ON + OFF blocks."),
                ("Acquisition (min)", self.acq, "Acquisition time = blocks x (TR on + TR off) x TR, the last OFF included."))):
            box.setFixedWidth(100)
            self.field_tips[box] = hint
            grid.addWidget(label(text, tip=hint), row, 0)
            grid.addWidget(box, row, 1)
        column.addWidget(linked)
        self.pulses_read = self.read()
        hint = "Pulse count in one ON part = PRF x TR on x TR."
        self.pulses_read.setToolTip(hint)
        line = QHBoxLayout()
        line.setContentsMargins(11, 0, 7, 0)
        line.addWidget(label("Pulses per block", tip=hint))
        line.addStretch(1)
        line.addWidget(self.pulses_read)
        column.addLayout(line)
        self.session_hints = {key: self.field_tips[box] for key, box in self.session_boxes().items()}
        self.paint_session_links()
        return frame

    def session_boxes(self):
        return {"tr_s": self.tr, "on_tr": self.on_tr, "off_tr": self.off_tr, "blocks": self.blocks, "acq_min": self.acq}

    def session_s(self):
        """Seconds of one ON part, one OFF part and the whole acquisition."""
        return timing.session(self.tr.value(), round(self.on_tr.value()), round(self.off_tr.value()),
                              round(self.blocks.value()))

    def paint_session_links(self):
        """Italicise blocks or acquisition, whichever is computed from the other."""
        notes = {"blocks": "Computed from the acquisition time, rounded to whole blocks.",
                 "acq_min": "Computed: blocks x (TR on + TR off) x TR."}
        for key, box in self.session_boxes().items():
            derived = key == self.session_derived
            box.setProperty("derived", derived)
            repolish(box)
            note = notes[key] if derived else "Set by you." if key in notes else ""
            self.field_tips[box] = f"{self.session_hints[key]}\n{note}".strip()
            box.setToolTip(self.field_tips[box])

    def on_session(self, key):
        """Keep blocks and acquisition consistent after any session field is edited."""
        boxes = self.session_boxes()
        current = {name: box.value() for name, box in boxes.items()}
        result, derived = timing.session_update(current, key, self.session_derived)
        if result is None:
            result = self.session_values
            self.log(f"Experiment: {SESSION_NAMES[key]} {current[key]:g} is not possible, put back.")
        else:
            self.session_derived = derived
            self.session_values = result
        for name, box in boxes.items():
            box.blockSignals(True)
            box.setValue(result[name])
            box.blockSignals(False)
        self.paint_session_links()
        self.on_input()

    def build_pulse(self):
        self.prf = self.linked_spin(self.on_pulse, "prf_hz", 10, 0, 1e5, 3)
        self.pulse = self.linked_spin(self.on_pulse, "on_ms", 10, 0, 1e5, 3)
        self.off = self.linked_spin(self.on_pulse, "off_ms", 90, 0, 1e6, 3)
        self.duty = self.linked_spin(self.on_pulse, "duty_pct", 10, 0, 100, 2)
        self.pulse_order = ["on_ms", "prf_hz"]
        self.drive = self.spin(0, 0, 1000, 2, 0.1)
        self.window_box = QComboBox()
        self.window_box.addItems(signals.WINDOWS)
        self.window_box.currentIndexChanged.connect(self.on_input)
        frame = card("blue")
        row = QHBoxLayout(frame)
        row.setContentsMargins(12, 8, 12, 8)
        row.setSpacing(6)
        row.addWidget(label("Single pulse", "section", tip="PRF, T_RF, T_gap and duty cycle are linked: editing one "
                                                    "recomputes the others,\nkeeping the one edited just before."))
        self.window_box.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        linked = QFrame()
        linked.setObjectName("linked")
        linked.setToolTip("Linked: set any two, the other two are computed (shown in italics).")
        group = QHBoxLayout(linked)
        group.setContentsMargins(6, 3, 10, 3)
        group.setSpacing(6)
        row.addSpacing(8)
        row.addWidget(linked)
        for text, widget, unit, hint in (
                ("PRF", self.prf, " Hz", "Pulse repetition frequency = 1 / (T_RF + T_gap)."),
                ("T<sub>RF</sub>", self.pulse, " ms", "RF burst duration: one pulse."),
                ("T<sub>gap</sub>", self.off, " ms", "Silence between two RF bursts."),
                ("Duty cycle", self.duty, " %", "Duty cycle = T_RF / (T_RF + T_gap)."),
                ("Transducer voltage", self.drive, " V", "Peak voltage of the RF sine at the transducer input, on the 50 ohm cable "
                 "after the amplifier.\nNot the generator amplitude: that one is multiplied by the amplifier gain.")):
            widget.setToolTip(hint)
            self.field_tips[widget] = hint
            widget.setProperty("compact", True)
            if isinstance(widget, QDoubleSpinBox):
                widget.setSuffix(unit)
                widget.setDecimals(1 if widget is self.duty else 2)
                widget.setFixedWidth(widget.fontMetrics().horizontalAdvance(f"000.00{unit}") + 22)
            target = group if widget in self.pulse_boxes().values() else row
            if widget in (self.pulse, self.off, self.duty):
                target.addWidget(label("·", "link"))
            elif widget is not self.prf:
                target.addSpacing(8)
            target.addWidget(label(text, tip=hint))
            target.addWidget(widget)
        self.drive_limit = label("", "muted")
        row.addWidget(self.drive_limit)
        row.addStretch(1)
        self.pulse_hints = {key: self.field_tips[box] for key, box in self.pulse_boxes().items()}
        self.paint_pulse_links()
        return frame

    def paint_pulse_links(self):
        """Italicise the two linked fields computed from the two set last."""
        names = {"prf_hz": "PRF", "on_ms": "T_RF", "off_ms": "T_gap", "duty_pct": "duty cycle"}
        inputs = self.pulse_order[:2]
        for key, box in self.pulse_boxes().items():
            derived = key not in inputs
            box.setProperty("derived", derived)
            repolish(box)
            note = f"Computed from {names[inputs[0]]} and {names[inputs[1]]}." if derived else "Set by you."
            self.field_tips[box] = f"{self.pulse_hints[key]}\n{note}"
            box.setToolTip(self.field_tips[box])

    def linked_spin(self, slot, key, value, low, high, decimals):
        box = number_box()
        box.setRange(low, high)
        box.setDecimals(decimals)
        box.setValue(value)
        box.setKeyboardTracking(False)
        box.valueChanged.connect(lambda _, name=key: slot(name))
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

    def build_limits(self):
        frame = card("amber")
        grid = QGridLayout(frame)
        grid.setContentsMargins(16, 8, 16, 8)
        grid.setVerticalSpacing(3)
        grid.setHorizontalSpacing(6)
        tip = "Computed in free-field water from the pressure per volt and the transducer voltage. Bar: fraction of the limit."
        grid.addWidget(label("FDA limits", "section", tip=tip), 0, 0, 1, 3)
        self.derate_box = QCheckBox(f"{self.limits.get('derating_db_cm_mhz', 0.3):g} dB/cm/MHz")
        self.derate_box.toggled.connect(self.on_input)
        grid.addWidget(self.derate_box, 0, 3, 1, 3, Qt.AlignRight)
        self.readouts = {}
        self.max_buttons = {}
        for index, key in enumerate(safety.KEYS):
            row = 2 + 3 * index
            lim = self.limits["limits"][key]
            unit = f" {lim['unit'].replace('cm2', 'cm²')}" if lim["unit"] else ""
            name = label(lim["label"])
            value = label("-", bold=True)
            value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            limit = label(f"/ {lim['max']:g}{unit}", "muted")
            gauge = Gauge()
            foot = label("", "muted", size=8)
            foot.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            foot.setMinimumWidth(30)
            button = QPushButton("Max", clicked=lambda _, name=key: self.go_to_max(name))
            button.setProperty("role", "ghost")
            button.setProperty("scale", "tiny")
            for column, widget in enumerate((name, value, limit)):
                grid.addWidget(widget, row, column)
            grid.addWidget(foot, row, 4)
            grid.addWidget(button, row, 5, 2, 1, Qt.AlignVCenter)
            grid.addWidget(gauge, row + 1, 0, 1, 5)
            if index < len(safety.KEYS) - 1:
                grid.setRowMinimumHeight(row + 2, 2)
            self.max_buttons[key] = button
            self.readouts[key] = {"row": (name, value, limit, gauge, foot), "value": value, "gauge": gauge, "foot": foot}
        grid.setRowMinimumHeight(11, 3)
        pills = QHBoxLayout()
        pills.setSpacing(6)
        self.fda_pills = [label("", bold=True, size=8) for _ in range(2)]
        for pill in self.fda_pills:
            pill.setAlignment(Qt.AlignCenter)
            pills.addWidget(pill, 1)
        grid.addLayout(pills, 12, 0, 1, 6)
        grid.setColumnStretch(3, 1)
        return frame

    def fda_modes(self):
        """(name, result, applied) of the FDA check in water and, if the focal length is known, derated."""
        p, td = self.protocol(), self.transducer()
        derate = self.derate_box.isChecked() and td["focal_mm"] is not None
        modes = [("In water", safety.evaluate(dict(p, depth_cm=0.0), self.limits), not derate)]
        if td["focal_mm"]:
            alpha = self.limits.get("derating_db_cm_mhz", 0.3)
            modes.append((f"Derated {alpha:g} dB", safety.evaluate(dict(p, depth_cm=td["focal_mm"] / 10), self.limits), derate))
        return modes

    def mode_text(self, name, r):
        """Whether `r` stays within every FDA limit, and its tightest coefficient."""
        worst = max(safety.KEYS, key=lambda key: r["ratio"][key])
        ok = r["ratio"][worst] <= 1
        state = "within FDA limits" if ok else "FDA limits exceeded"
        return ok, f"{name}: {state}, tightest {self.limits['limits'][worst]['label']} at {100 * r['ratio'][worst]:.0f} %"

    def pill_style(self, ok, applied):
        c = self.colors
        tone = "muted" if ok is None else "ok" if ok else "bad"
        fill, ink = (c["hover"], c["muted"]) if tone == "muted" else (c[tone + "_bg"], c[tone + "_fg"])
        return (f"background: {fill}; color: {ink}; border: {2 if applied else 1}px solid {tint(ink, 0.7 if applied else 0.3)}; "
                f"border-radius: 9px; padding: 1px 6px;")

    def make_plot(self, view):
        plot = pg.PlotWidget()
        plot.setMouseEnabled(x=True, y=False)
        plot.setMenuEnabled(False)
        plot.hideButtons()
        plot.setMinimumSize(160, 80)
        plot.getPlotItem().setContentsMargins(4, 4, 10, 4)
        ticks = font(8)
        for side in ("left", "bottom"):
            plot.getAxis(side).setStyle(tickFont=ticks, tickTextOffset=4)
            plot.getAxis(side).enableAutoSIPrefix(False)
        plot.getAxis("left").setWidth(58)
        plot.getAxis("bottom").setStyle(maxTextLevel=0)
        plot.setDownsampling(auto=True, mode="peak")
        plot.setClipToView(True)
        plot.setToolTip(f"{TIPS[view]}\nMouse wheel: zoom in time.")
        note = pg.TextItem("", anchor=(0.5, 0.5))
        plot.addItem(note, ignoreBounds=True)
        self.layers[view] = {"note": note}
        self.plots[view] = plot
        return plot

    def build_shape(self):
        frame = card("cyan")
        box = QVBoxLayout(frame)
        box.setContentsMargins(14, 10, 14, 12)
        box.setSpacing(6)
        top = QHBoxLayout()
        top.addWidget(label("Pulse shape", "section", tip="Planned envelope of the transducer voltage over 2.5 PRF periods."))
        top.addStretch(1)
        hint = "Envelope of each pulse. The FDA limits still assume a rectangular pulse."
        self.window_box.setToolTip(hint)
        self.window_box.setProperty("compact", True)
        top.addWidget(label("Window", tip=hint))
        top.addWidget(self.window_box)
        box.addLayout(top)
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
        spec = signals.train_spec(preview, self.result)
        threshold = self.result["v_threshold"]
        lines = [] if shape_only or not math.isfinite(threshold) else [threshold, -threshold]
        a = preview["drive_v"]
        reach = max([a] + [abs(value) for value in lines])
        xs, xp = pg.siScale(max(abs(value) for value in spec["xrange"]))
        ys, yp = pg.siScale(1.8 * reach)
        self.draw(view, "theory", dict(spec, lines=lines), pg.mkPen(c["primary"], width=2.2), RED, xs, ys,
                  [f"FDA max {threshold:.2f} V"] if lines else [])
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
        plot.setLabel("left", "Voltage (shape)" if shape_only else f"Transducer voltage ({yp}V)", **style)

    def build_experiment(self):
        frame = card("slate")
        box = QVBoxLayout(frame)
        box.setContentsMargins(14, 10, 14, 12)
        box.setSpacing(8)
        plot = self.make_plot("Experiment")
        plot.setToolTip(TIPS["Experiment"] + "\nMouse wheel: zoom in time.")
        plot.setMinimumHeight(80)
        plot.getAxis("left").setTicks([[(0, "OFF"), (1, "ON")]])
        plot.setYRange(-0.25, 1.25, padding=0)
        layer = self.layers["Experiment"]
        layer["curve"] = plot.plot()
        layer["texts"] = []
        for _ in range(40):
            text = pg.TextItem("", anchor=(0.5, 0.5))
            plot.addItem(text, ignoreBounds=True)
            layer["texts"].append(text)
        box.addWidget(plot, 1)
        return frame

    def draw_experiment(self):
        """ON / OFF square wave of the whole acquisition, labelled while the blocks are wide enough."""
        c = self.colors
        layer = self.layers["Experiment"]
        s = self.session_s()
        on, off, blocks = s["on_s"], s["off_s"], round(self.blocks.value())
        for text in layer["texts"]:
            text.setText("")
        layer["note"].setText("")
        unit = 60 if s["total_s"] >= 120 else 1
        end = s["total_s"] / unit
        t, y = [-0.04 * end], [0]
        for k in range(blocks):
            start = k * (on + off) / unit
            t += [start, start, start + on / unit, start + on / unit]
            y += [0, 1, 1, 0]
        spans = []
        for k in range(min(blocks, len(layer["texts"]) // 2)):
            start = k * (on + off) / unit
            spans.append((start + on / unit / 2, on / unit, f"ON {self.on_tr.value():g} TR<br>{on:g} s", c["text"]))
            if off > 0:
                spans.append((start + (on + off / 2) / unit, off / unit, f"OFF {self.off_tr.value():g} TR<br>{off:g} s", c["muted"]))
        for (x, width, text, color), item in zip(spans, layer["texts"]):
            if width > 0.07 * end:
                item.setHtml(f"<span style='color:{color}'>{text}</span>")
                page = item.textItem.document()
                option = page.defaultTextOption()
                option.setAlignment(Qt.AlignHCenter)
                page.setDefaultTextOption(option)
                page.setTextWidth(-1)
                page.setTextWidth(page.idealWidth())
                item.updateTextPos()
                item.setPos(x, 0.5)
        t.append(end)
        y.append(0)
        color = QColor(c["primary"])
        fill = QColor(color)
        fill.setAlpha(60)
        layer["curve"].setData(t, y, pen=pg.mkPen(color, width=2), fillLevel=0, brush=fill)
        self.plots["Experiment"].setXRange(t[0], end * 1.02, padding=0)
        sequence = f"{blocks} block{'s' if blocks > 1 else ''}, {blocks * on / unit:g} {'min' if unit == 60 else 's'} of sonication"
        self.label_plot("Experiment", f"Time ({'min' if unit == 60 else 's'})", "Emission", sequence)

    def build_log(self):
        """Footer with the last log line; clicking it opens the full log above."""
        self.log_panel = QFrame()
        self.log_panel.setObjectName("logpanel")
        box = QVBoxLayout(self.log_panel)
        box.setContentsMargins(10, 8, 10, 8)
        box.setSpacing(6)
        top = QHBoxLayout()
        top.addWidget(label("Log", "section"))
        top.addStretch(1)
        export = QPushButton("Export report", clicked=self.export_report)
        export.setToolTip("Saves the session as JSON in the reports folder.")
        folder = QPushButton("Open folder", clicked=self.open_reports)
        folder.setToolTip("Opens the reports folder.")
        for button in (export, folder):
            button.setProperty("role", "ghost")
            button.setProperty("scale", "small")
            top.addWidget(button)
        box.addLayout(top)
        self.log_view = QPlainTextEdit(readOnly=True)
        self.log_view.setFont(font(9, mono=True))
        box.addWidget(self.log_view, 1)
        self.log_panel.setMinimumHeight(90)
        self.log_panel.hide()
        self.log_height = 130
        self.log_open = False
        footer = QFrame()
        footer.setObjectName("footer")
        row = QHBoxLayout(footer)
        row.setContentsMargins(12, 2, 8, 2)
        self.log_last = label("", "muted")
        self.log_last.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.log_last.setCursor(Qt.PointingHandCursor)
        self.log_last.setToolTip("Last log entry. Click to show the full log.")
        self.log_last.mousePressEvent = lambda _: self.toggle_log()
        self.log_button = QPushButton("Log ▴", clicked=self.toggle_log)
        self.log_button.setProperty("role", "ghost")
        self.log_button.setProperty("scale", "small")
        self.log_button.setToolTip("Shows or hides the session log (Ctrl+L).")
        row.addWidget(self.log_last, 1)
        row.addWidget(self.log_button)
        QShortcut(QKeySequence("Ctrl+L"), self, activated=self.toggle_log, context=Qt.WindowShortcut)
        return footer

    def toggle_log(self):
        self.log_open = not self.log_open
        self.log_button.setText("Log ▾" if self.log_open else "Log ▴")
        self.place_log()

    def log_dragged(self, *_):
        if self.log_panel.isVisible():
            self.log_height = self.log_panel.height()

    def place_log(self, *_):
        """Log under the graphs on the console, so its parameter column stays whole, under the page elsewhere."""
        console = self.tab_bar.currentIndex() == 0
        if console and self.log_panel.parent() is not self.graph_split:
            self.graph_split.addWidget(self.log_panel)
            self.graph_split.setCollapsible(2, False)
        elif not console and self.log_panel.parent() is not self.log_dock:
            self.log_dock.layout().addWidget(self.log_panel)
        self.log_dock.setVisible(self.log_open and not console)
        self.log_panel.setVisible(self.log_open)
        self.graph_split.fixed[self.log_panel] = self.log_height
        self.body.fixed[self.log_dock] = self.log_height + 10
        QApplication.processEvents()
        self.graph_split.refit()
        self.body.refit()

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
        """Optional margin below the FDA max voltage, from fda_limits.json."""
        return float(self.limits.get("circuit_margin_pct", 0))

    def protocol(self):
        td = self.transducer()
        s = self.session_s()
        return {
            "f0_mhz": td["f0_mhz"] or 0.0, "drive_v": self.drive.value(), "sensitivity_kpa_v": td["kpa_per_v"] or 0.0,
            "prf_hz": self.prf.value(), "pulse_ms": self.pulse.value(), "duration_s": s["on_s"], "rest_s": s["off_s"],
            "tr_s": self.tr.value(), "on_tr": round(self.on_tr.value()), "off_tr": round(self.off_tr.value()),
            "blocks": round(self.blocks.value()), "total_s": s["total_s"],
            "margin_pct": self.margin(), "window": self.window_box.currentText(),
            "depth_cm": td["focal_mm"] / 10 if self.derate_box.isChecked() and td["focal_mm"] else 0.0,
        }

    def board_scene(self):
        """What the simulated safety board sees: shot phase, peak power into 50 ohm and duty cycle."""
        p = self.protocol()
        return {"phase": self.phase, "drive_w": p["drive_v"] ** 2 / 100, "duty": p["prf_hz"] * p["pulse_ms"] / 1000}

    def on_input(self):
        self.refused = False
        if self.firing:
            self.cutoff("Protocol changed during emission")
        else:
            if self.phase in ("DONE", "CUT"):
                self.phase = "STANDBY"
                self.paint_emission()
        self.recompute()

    def on_probe(self):
        self.paint_transducer()
        self.on_input()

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
        self.draw_shape()
        self.draw_experiment()
        self.paint_emission()

    def paint_fields(self, r):
        p = self.protocol()
        issues = {}
        for box, key in ((self.prf, "prf_hz"), (self.pulse, "pulse_ms"), (self.tr, "tr_s")):
            if p[key] <= 0:
                issues[box] = "Must be positive."
        if not issues and r["duty"] > 1:
            issues[self.pulse] = issues[self.prf] = "The pulse is longer than the PRF period."
        if not r["errors"] and p["drive_v"] > r["v_threshold"]:
            issues[self.drive] = f"Above {r['v_threshold']:.2f} V: a FDA limit is exceeded."
        for box in (self.drive, self.pulse, self.prf, self.off, self.duty, *self.session_boxes().values()):
            issue = issues.get(box, "")
            box.setProperty("invalid", bool(issue))
            box.setToolTip(f"{self.field_tips[box]}\n\n⚠ {issue}" if issue else self.field_tips[box])
            repolish(box)

    def go_to_max(self, key):
        """Transducer voltage where `key` reaches its FDA limit, rounded down to the volt hundredth."""
        top = self.result["vmax"][key]
        if not self.result["errors"] and math.isfinite(top):
            self.drive.setValue(math.floor(round(top * 100, 6)) / 100)

    def paint_readouts(self, r):
        c = self.colors
        td = self.transducer()
        measured = td["kpa_per_v"] is not None
        calibrated = measured and not r["errors"]
        alpha = self.limits.get("derating_db_cm_mhz", 0.3)
        derated = r["derating"] < 1
        self.derate_box.setEnabled(td["focal_mm"] is not None)
        modes = self.fda_modes() if calibrated else []
        for index, pill in enumerate(self.fda_pills):
            pill.setVisible(index < max(len(modes), 1))
            if index >= len(modes):
                pill.setText("FDA check unknown")
                pill.setToolTip("Needs the pressure per volt and a complete protocol.")
                pill.setStyleSheet(self.pill_style(None, False))
                continue
            name, result, applied = modes[index]
            ok, text = self.mode_text(name, result)
            pill.setText(f"{'✓' if ok else '✗'} {name}")
            pill.setToolTip(f"{text}.\n{'Applied: Start follows this check.' if applied else 'Not applied: shown for comparison.'}")
            pill.setStyleSheet(self.pill_style(ok, applied))
        self.derate_box.setToolTip(
            f"Derate by {alpha:g} dB/cm/MHz at the focal depth, as the FDA defines MI, ISPPA.3 and ISPTA.3.\n"
            "Off: values in water, stricter." if td["focal_mm"] else "Needs focal_mm of the transducer.")
        for key, button in self.max_buttons.items():
            name = self.limits["limits"][key]["label"]
            button.setEnabled(calibrated and math.isfinite(r["vmax"][key]))
            if not button.isEnabled():
                button.setToolTip("Needs the pressure per volt and a complete protocol.")
                continue
            tip = f"Go to max: sets the transducer voltage where {name} reaches its limit, {r['vmax'][key]:.2f} V."
            if key != r["binding"]:
                tip += f"\nAbove the FDA max ({r['v_threshold']:.2f} V): " \
                       f"{self.limits['limits'][r['binding']]['label']} would be exceeded and Start refused."
            button.setToolTip(tip)
        for key in ("isppa", "ispta"):
            self.readouts[key]["row"][0].setText(self.limits["limits"][key]["label"] + (".3" if derated else ""))
        note = f"p = sensitivity x transducer voltage = {r['pressure_mpa']:.3f} MPa in water.\n"
        if derated:
            note += f"Derated at {td['focal_mm']:g} mm: p.3 = p x 10^(-{alpha:g} f0 z / 20) = {r['derated_mpa']:.3f} MPa.\n"
        for key in safety.KEYS:
            if not calibrated:
                why = f"Needs kpa_per_v in {safety.TRANSDUCERS_FILE.name}." if not measured else "Incomplete protocol."
                self.paint_readout(key, "-", c["muted"], None, why)
                continue
            lim = self.limits["limits"][key]
            ratio = r["ratio"][key]
            self.paint_readout(key, fmt(r[key]), self.level(ratio), ratio,
                               f"{note}{FORMULAS[key].replace('p', 'p.3', 1) if derated else FORMULAS[key]}\n"
                               f"Limit {lim['max']:g} {lim['unit']}".rstrip() + ".\n"
                               f"Max transducer voltage for this limit: {r['vmax'][key]:.2f} V.")
        if r["errors"] or not math.isfinite(r["v_threshold"]):
            self.drive_limit.setText("max -")
            self.drive_limit.setToolTip("FDA max unknown: incomplete protocol or no pressure per volt.")
        else:
            self.drive_limit.setText(f"max {r['v_threshold']:.2f} V")
            tip = f"Highest transducer voltage before a FDA limit is exceeded: {self.limits['limits'][r['binding']]['label']} " \
                  f"reaches its limit at {r['v_limit']:.3f} V."
            if self.margin():
                tip += f"\nMinus the {self.margin():g} % margin of fda_limits.json."
            self.drive_limit.setToolTip(tip + "\nStart is refused above it.")

    def paint_readout(self, key, text, color, ratio, tip):
        row = self.readouts[key]
        row["value"].setText(text)
        row["value"].setStyleSheet(f"color: {color}")
        row["gauge"].set_value(ratio or 0, color)
        row["foot"].setText("" if ratio is None else f"{100 * ratio:.0f} %")
        for widget in row["row"]:
            widget.setToolTip(tip)

    def label_plot(self, view, bottom, left, note=""):
        """Title and axis names, only touched when they change so live frames stay cheap."""
        c = self.colors
        key = (bottom, left, note, c["text"])
        if self.layers[view].get("labels") == key:
            return
        self.layers[view]["labels"] = key
        plot = self.plots[view]
        if view in TITLES:
            extra = f"<span style='color:{c['muted']}; font-weight:normal'>&nbsp;&nbsp;·&nbsp;&nbsp;{note}</span>" if note else ""
            plot.setTitle(f"<b>{TITLES[view]}</b>{extra}", color=c["text"], size="10pt")
            plot.getPlotItem().titleLabel.setMinimumWidth(0)
        style = {"color": c["text"], "font-size": "9pt"}
        plot.setLabel("bottom", bottom, **style)
        plot.setLabel("left", left, **style)

    def threshold_line(self, plot):
        line = pg.InfiniteLine(angle=0, movable=False, label=" ", labelOpts={"position": 0.98, "anchors": [(1, 1), (1, 1)]})
        line.label.setFont(font(8, True))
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

    def paint_emission(self, elapsed=0.0):
        self.paint_status(elapsed)

    def block_at(self, elapsed):
        """Block index, whether it emits, and the time spent in its ON or OFF part, `elapsed` s into the session."""
        s = self.session_s()
        on, off = s["on_s"], s["off_s"]
        index = min(int(elapsed // (on + off)), round(self.blocks.value()) - 1)
        inside = elapsed - index * (on + off)
        return index, inside < on, inside if inside < on else inside - on

    def paint_status(self, elapsed=0.0):
        """Header pill, hidden at rest: shot progress, or why the last shot was refused or cut."""
        c = self.colors
        total = self.session_s()["total_s"]
        blocks = round(self.blocks.value())
        pulses = self.result["pulses"] if self.result else 0
        tone = PHASE_TONES[self.phase]
        progress = None
        if self.phase == "FIRING":
            index, emitting, inside = self.block_at(elapsed)
            text = f"{'Block' if emitting else 'Rest'} {index + 1}/{blocks}  {inside:.0f} s"
            if emitting:
                tip = f"Pulse {min(int(inside * self.prf.value()) + 1, pulses)} / {pulses} of block {index + 1}."
            else:
                tip = f"Rest after block {index + 1}, {self.session_s()['off_s'] - inside:.0f} s left."
            tip += f"\nSession {elapsed:.0f} / {total:g} s."
            progress = min(elapsed / total, 1) if total else 1
            if not emitting:
                tone = "warn"
        elif self.phase == "DONE":
            text, tip = "Done", f"{total:g} s, {blocks} x {pulses} pulses."
        elif self.phase == "CUT":
            text, tip = "Cut", self.note
        elif self.refused:
            text, tip, tone = "Refused", self.note, "bad"
        else:
            self.phase_label.hide()
            return
        self.phase_label.show()
        self.phase_label.setText(text)
        self.phase_label.setToolTip(f"{tip}\nSimulated emission: no RF is sent to the amplifier.")
        fill = c[tone + "_bg"]
        if progress is not None:
            done = tint(c[tone + "_fg"], 0.25)
            fill = (f"qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {done}, stop:{progress:.3f} {done}, "
                    f"stop:{min(progress + 0.001, 1):.3f} {c[tone + '_bg']}, stop:1 {c[tone + '_bg']})")
        self.phase_label.setStyleSheet(f"background: {fill}; color: {c[tone + '_fg']}; border-radius: 14px; "
                                       f"border: 1px solid {tint(c[tone + '_fg'], 0.3)}; font-weight: bold")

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
        return self.board.arm_block()

    def start(self):
        if self.firing:
            return
        reason = self.arm_block()
        if reason:
            self.phase = "STANDBY"
            self.refused = True
            self.note = reason
            self.log("Start refused: " + reason)
            self.paint_emission()
            return
        if not self.confirm_shot():
            self.log("Start cancelled.")
            return
        self.refused = False
        self.firing = True
        self.emitting = True
        self.t0 = time.monotonic()
        self.phase = "FIRING"
        self.outcome = ""
        s = self.session_s()
        self.log(f"Started (simulated): {self.drive.value():.2f} V, FDA max {self.result['v_threshold']:.2f} V, "
                 f"{round(self.blocks.value())} x ({s['on_s']:g} s ON + {s['off_s']:g} s OFF), TR {self.tr.value():g} s.")
        self.paint_emission()

    def shot_view(self):
        """Everything the start confirmation shows about the shot and its FDA values."""
        r, td, s, c = self.result, self.transducer(), self.session_s(), self.colors
        lim = self.limits["limits"]
        derated = r["derating"] < 1
        alpha = self.limits.get("derating_db_cm_mhz", 0.3)
        blocks = round(self.blocks.value())
        unit = 60 if s["total_s"] >= 120 else 1
        protocol = self.protocol()
        spec = signals.train_spec(protocol, r)
        fda = []
        for key in safety.KEYS:
            units = lim[key]["unit"].replace("cm2", "cm²")
            units = f" {units}" if units else ""
            name = lim[key]["label"] + (".3" if derated and key != "mi" else "")
            fda.append((name, f"{fmt(r[key])}{units}", f"/ {lim[key]['max']:g}{units}", r["ratio"][key],
                        self.level(r["ratio"][key])))
        return {
            "transducer": f"{td['name']}  ·  {td['f0_mhz']:g} MHz  ·  {td['kpa_per_v']:g} kPa/V"
                          + ("" if td["measured"] else " (datasheet value)"),
            "tiles": [
                ("Transducer voltage", f"{self.drive.value():.2f} V", f"FDA max {r['v_threshold']:.2f} V", c["primary"]),
                ("Peak pressure", f"{r['pressure_mpa']:.3f} MPa", "in water", "#4338ca"),
                ("Acquisition", f"{self.acq.value():g} min", f"{blocks * s['on_s']:g} s of sonication", "#0f766e"),
                ("Pulses", f"{r['pulses'] * blocks}", f"{r['pulses']} per block", "#b45309"),
            ],
            "voltage": self.drive.value(), "pulse_curves": spec["curves"], "pulse_lines": spec["lines"],
            "pulse_range": spec["xrange"],
            "pulse": [("PRF", f"{self.prf.value():g} Hz"), ("T<sub>RF</sub>", f"{self.pulse.value():g} ms"),
                      ("T<sub>gap</sub>", f"{self.off.value():g} ms"), ("Duty cycle", f"{self.duty.value():g} %"),
                      ("Window", self.window_box.currentText())],
            "blocks": (s["on_s"], s["off_s"], blocks, unit),
            "experiment": [("TR", f"{self.tr.value():g} s"),
                           ("ON", f"{self.on_tr.value():g} TR  ·  {s['on_s']:g} s"),
                           ("OFF", f"{self.off_tr.value():g} TR  ·  {s['off_s']:g} s"),
                           ("Blocks", f"{blocks}"), ("Total", f"{s['total_s'] / 60:g} min")],
            "fda": fda,
            "verdicts": [(*self.mode_text(name, result), applied) for name, result, applied in self.fda_modes()],
            "styles": {(ok, applied): self.pill_style(ok, applied) for ok in (True, False) for applied in (True, False)},
        }

    def confirm_shot(self):
        return shot_dialog.confirm(self, self.shot_view(), self.colors)

    def shot_params(self):
        td = self.transducer()
        return {"tfus_shot": 1, "transducer": td["name"], "prf_hz": self.prf.value(), "pulse_ms": self.pulse.value(),
                "window": self.window_box.currentText(), "drive_v": self.drive.value(),
                "derated": self.derate_box.isChecked(), "tr_s": self.tr.value(), "on_tr": round(self.on_tr.value()),
                "off_tr": round(self.off_tr.value()), "blocks": round(self.blocks.value())}

    def export_shot(self):
        try:
            SHOT_FOLDER.mkdir(exist_ok=True)
        except OSError:
            pass
        name = QFileDialog.getSaveFileName(self, "Export shot parameters", str(SHOT_FOLDER / f"shot_{datetime.now():%Y%m%d_%H%M%S}.json"),
                                           "Shot parameters (*.json)")[0]
        if not name:
            return
        try:
            with open(name, "w", encoding="utf-8") as handle:
                json.dump(self.shot_params(), handle, indent=2)
        except OSError as error:
            self.log(f"Shot parameters not saved ({error}).")
            return
        self.log(f"Shot parameters exported to {name}")

    def import_shot(self):
        name = QFileDialog.getOpenFileName(self, "Import shot parameters", str(SHOT_FOLDER if SHOT_FOLDER.exists() else safety.ROOT),
                                           "Shot parameters (*.json)")[0]
        if not name:
            return
        try:
            with open(name, encoding="utf-8") as handle:
                data = json.load(handle)
            values = {key: float(data[key]) for key in SHOT_KEYS}
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            self.log(f"Import failed, {name} is not a shot file ({error}).")
            return
        pulse = timing.solve(("prf_hz", values["prf_hz"]), ("on_ms", values["pulse_ms"]))
        session = timing.session_update({"tr_s": values["tr_s"], "on_tr": values["on_tr"], "off_tr": values["off_tr"],
                                         "blocks": values["blocks"], "acq_min": 0}, "blocks", "acq_min")[0]
        if pulse is None or session is None or values["drive_v"] < 0:
            self.log(f"Import failed, inconsistent values in {name}.")
            return
        names = [item["name"] for item in self.transducers]
        wanted = str(data.get("transducer", ""))
        if wanted in names:
            self.probe.blockSignals(True)
            self.probe.setCurrentIndex(names.index(wanted))
            self.probe.blockSignals(False)
            self.paint_transducer()
        elif wanted:
            self.log(f"Import: transducer {wanted} is not in {safety.TRANSDUCERS_FILE.name}, kept {self.transducer()['name']}.")
        index = self.window_box.findText(str(data.get("window", "")))
        boxes = [(box, pulse[key]) for key, box in self.pulse_boxes().items()] + \
            [(box, session[key]) for key, box in self.session_boxes().items()] + [(self.drive, values["drive_v"])] + \
            ([(self.window_box, index)] if index >= 0 else []) + [(self.derate_box, bool(data.get("derated", False)))]
        for box, value in boxes:
            box.blockSignals(True)
            if isinstance(box, QComboBox):
                box.setCurrentIndex(value)
            elif isinstance(box, QCheckBox):
                box.setChecked(value)
            else:
                box.setValue(value)
            box.blockSignals(False)
        self.pulse_order = ["on_ms", "prf_hz"]
        self.session_derived = "acq_min"
        self.session_values = session
        self.paint_pulse_links()
        self.paint_session_links()
        self.on_input()
        self.log(f"Shot parameters imported from {name}")

    def disarm(self):
        if self.firing:
            self.cutoff("Stopped by the operator")
            return
        self.phase = "STANDBY"
        self.refused = False
        self.paint_emission()

    def emergency(self):
        """Cut at once (firmware STOP, then the console), and only then ask whether to latch the board."""
        sent = self.board.emergency()
        if self.firing:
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

    def cutoff(self, why):
        self.firing = False
        self.emitting = False
        self.phase = "CUT"
        self.note = why
        self.outcome = "Cut: " + why
        self.log("Emission cut: " + why)
        self.paint_emission()

    def on_tick(self):
        if not self.firing:
            return
        reason = self.arm_block()
        if reason:
            self.cutoff(reason)
            return
        elapsed = time.monotonic() - self.t0
        total = self.session_s()["total_s"]
        if elapsed >= total:
            self.firing = False
            self.emitting = False
            self.phase = "DONE"
            self.outcome = "Completed within limits"
            blocks = round(self.blocks.value())
            self.log(f"Emission completed: {total:g} s, {blocks} x {self.result['pulses']} pulses.")
            self.paint_emission()
            return
        index, emitting, _ = self.block_at(elapsed)
        if emitting != self.emitting:
            self.log(f"Block {index + 1} started." if emitting else f"Block {index + 1} done, rest.")
        self.emitting = emitting
        self.paint_status(elapsed)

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
        now = datetime.now()
        file = folder / f"session_{now:%Y%m%d_%H%M%S}.json"
        r = self.result
        payload = {
            "app": "python", "time": now.isoformat(timespec="seconds"),
            "phase": self.phase, "outcome": self.outcome, "limits": self.limits, "protocol": self.protocol(),
            "transducer": self.transducer(),
            "result": {key: value for key, value in r.items() if key not in ("errors", "failures")},
            "errors": r["errors"], "failures": r["failures"], "mbn": self.mbn,
            "log": self.log_lines,
        }
        try:
            folder.mkdir(exist_ok=True)
            file.write_text(json.dumps(finite(payload), indent=2), encoding="utf-8")
        except OSError as error:
            self.log(f"Report not saved ({error}).")
            return
        self.log(f"Exported {file}")

    def open_reports(self):
        folder = safety.ROOT / "reports"
        try:
            folder.mkdir(exist_ok=True)
        except OSError as error:
            self.log(f"Reports folder unavailable ({error}).")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def log(self, text):
        self.log_lines.insert(0, f"{datetime.now():%H:%M:%S}  {text}")
        del self.log_lines[200:]
        self.log_view.setPlainText("\n".join(self.log_lines))
        self.log_last.setText(self.log_lines[0])

    def apply_style(self):
        c = self.colors
        tones = "\n".join(f"QFrame#card[tone=\"{name}\"] QLabel[role=\"section\"] {{ color: {accent}; "
                          f"border-left: 3px solid {accent}; padding-left: 6px; }}" for name, accent in TONES.items())
        self.setStyleSheet(f"""
            QMainWindow, QWidget#page {{ background: {c['page']}; }}
            QFrame#header {{ background: {c['card']}; border: none; border-bottom: 1px solid {c['border']}; }}
            QFrame#card {{ background: {c['card']}; border: 1px solid {c['border']}; border-radius: 8px; }}
            {tones}
            QFrame#footer {{ background: {c['card']}; border: none; border-top: 1px solid {c['border']}; }}
            QFrame#logpanel {{ background: {c['card']}; border: 1px solid {c['border']}; border-radius: 8px; }}
            QFrame#rule {{ background: {c['rule']}; border: none; }}
            QLabel {{ color: {c['text']}; background: transparent; border: none; }}
            QLabel[role="muted"] {{ color: {c['muted']}; }}
            QLabel[role="section"] {{ color: {c['section']}; }}
            QPushButton {{ background: {c['primary']}; color: white; border: none; padding: 7px 14px; border-radius: 6px;
                font-weight: bold; }}
            QPushButton:hover {{ background: {c['info_fg']}; }}
            QPushButton[role="ghost"] {{ background: {c['card']}; color: {c['text']}; border: 1px solid {c['border']}; }}
            QPushButton[role="ghost"]:hover {{ background: {c['hover']}; }}
            QPushButton[role="go"] {{ background: {GREEN}; color: white; }}
            QPushButton[role="go"]:hover {{ background: #15803d; }}
            QPushButton[role="danger"] {{ background: {RED}; color: white; }}
            QPushButton[role="danger"]:hover {{ background: #b91c1c; }}
            QPushButton[scale="small"] {{ padding: 3px 10px; font-weight: normal; }}
            QPushButton[scale="tiny"] {{ padding: 2px 8px; font-weight: normal; border-radius: 4px; }}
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
            QScrollBar:horizontal {{ background: transparent; height: 8px; margin: 0; }}
            QScrollBar::handle:horizontal {{ background: {tint(c['muted'], 0.45)}; border-radius: 4px; min-width: 30px; }}
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
            QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: none; }}
            QLineEdit, QDoubleSpinBox, QComboBox, QPlainTextEdit {{ background: {c['field']}; color: {c['text']};
                border: 1px solid {c['border']}; border-radius: 6px; padding: 4px 6px; }}
            QLineEdit:focus, QDoubleSpinBox:focus, QComboBox:focus {{ border: 1px solid {c['primary']}; }}
            QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ width: 0px; border: none; image: none; }}
            QDoubleSpinBox[compact="true"], QComboBox[compact="true"] {{ padding: 1px 5px; border-radius: 4px; }}
            QFrame#linked {{ background: {tint(c['primary'], 0.07)}; border: 1px solid {tint(c['primary'], 0.45)};
                border-radius: 6px; }}
            QCheckBox {{ color: {c['text']}; spacing: 5px; }}
            QCheckBox:disabled {{ color: {c['muted']}; }}
            QCheckBox::indicator {{ width: 11px; height: 11px; border: 1px solid {c['border']}; border-radius: 3px;
                background: {c['field']}; }}
            QCheckBox::indicator:checked {{ background: {c['primary']}; border-color: {c['primary']}; }}
            QLabel[role="link"] {{ color: {c['primary']}; font-style: italic; }}
            QDoubleSpinBox[derived="true"] {{ background: {tint(c['primary'], 0.04)}; color: {c['muted']};
                font-style: italic; border-style: dashed; }}
            QDoubleSpinBox[invalid="true"] {{ border: 1px solid {RED}; background: {c['bad_bg']}; }}
            QComboBox QAbstractItemView {{ background: {c['card']}; color: {c['text']}; border: 1px solid {c['border']}; }}
            QTabBar {{ background: transparent; }}
            QTabBar::tab {{ background: transparent; color: {c['muted']}; padding: 8px 18px; border: none;
                border-bottom: 2px solid transparent; }}
            QTabBar::tab:selected {{ color: {c['primary']}; border-bottom: 2px solid {c['primary']}; }}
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
        self.mbn_clock.stop()
        self.board.shutdown()
        self.bridge.stop()
        self.detach_mbn()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setFont(font(9))
    window = Console()
    window.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

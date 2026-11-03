"""Single-screen tFUS safety console in Python (port of tfus_operator.m)."""

import json
import math
import os
import sys
import time
from datetime import datetime

from PySide6.QtCore import QLocale, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QWindow
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QLineEdit, QMainWindow, QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy, QTabWidget, QVBoxLayout,
    QWidget,
)
import numpy as np
import pyqtgraph as pg

import mbn
import safety
import signals
import waveforms
from widgets import AMBER, GREEN, ORANGE, PALETTES, RED, Gauge, Ring, card, fmt, label, repolish, tint

SOURCES = ["Demo (simulated)", "AD3 scope CH1", "CSV file"]
PROBES = [("CTX-500  0.50 MHz", 0.50), ("CTX-250  0.25 MHz", 0.25), ("CTX-1000  1.00 MHz", 1.00)]
FORMULAS = {"mi": "MI = p / sqrt(f0)", "isppa": "ISPPA = p² / (2 rho c)", "ispta": "ISPTA = ISPPA x duty cycle"}
TIPS = {
    "Train": "Drive envelope over 2.5 PRF periods.\nRed dashed: ± circuit threshold.",
    "Pulse": "Envelope of a single pulse, with ring-up and ring-down.\nRed dashed: ± circuit threshold.",
    "Carrier": "First carrier cycles at the start of a pulse.\nRed dashed: ± circuit threshold.",
    "Spectrum": "Carrier spectrum normalised to its peak.\nHarmonics reveal distortion.",
    "Pressure": "Acoustic pressure in water = sensitivity x drive.\nRed dashed: pressure at the circuit threshold.",
    "Intensity": "Instantaneous intensity p² / (2 rho c) in water.\nRed dashed: time average (ISPTA).",
}
PLOT_COLUMNS = 3
PHASE_TONES = {"STANDBY": "info", "ARMED": "warn", "FIRING": "ok", "DONE": "info", "CUT": "bad"}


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
        self.bridge = mbn.MbnBridge()
        self.theme = "light"
        self.colors = PALETTES[self.theme]
        self.result = None
        self.estop = False
        self.counting = False
        self.firing = False
        self.phase = "STANDBY"
        self.outcome = ""
        self.note = ""
        self.refused = False
        self.cut_fraction = 0.0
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
        self.setWindowTitle("tFUS safety console")
        self.resize(1600, 960)
        root = QWidget()
        root.setObjectName("page")
        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.build_header())
        self.tabs = QTabWidget()
        self.tabs.addTab(self.build_safety(), "Console")
        self.tabs.addTab(self.build_mbn(), "Neuronavigation (MBN)")
        layout.addWidget(self.tabs)
        self.setCentralWidget(root)
        self.clock = QTimer(self, interval=100, timeout=self.on_tick)
        self.clock.start()
        self.mbn_clock = QTimer(self, interval=1000, timeout=self.poll_mbn)
        self.mbn_clock.start()
        self.apply_theme("light")
        self.log(f"Console ready. {self.limits['source']}.")

    @staticmethod
    def blank_mbn():
        return {"ready": False, "folder": "", "target": "", "pose": 0, "freq_mhz": 0, "intensity": 0}

    def build_header(self):
        bar = QFrame()
        bar.setObjectName("header")
        row = QHBoxLayout(bar)
        row.setContentsMargins(16, 10, 16, 10)
        row.setSpacing(10)
        mark = label("tFUS", bold=True)
        mark.setObjectName("mark")
        mark.setAlignment(Qt.AlignCenter)
        mark.setFixedSize(56, 34)
        row.addWidget(mark)
        titles = QVBoxLayout()
        titles.setSpacing(0)
        titles.addWidget(label("Safety console", bold=True, size=13))
        medium = self.limits["medium"]
        titles.addWidget(label(f"FDA Track 3 · free-field {medium['name']} · simulated emission", "muted", size=8.5,
                               tip=self.limits["source"]))
        row.addLayout(titles)
        row.addSpacing(24)
        self.subject = QLineEdit(placeholderText="Subject")
        self.operator = QLineEdit(placeholderText="Operator")
        for field, tip in ((self.subject, "Subject ID, for the report only."), (self.operator, "Operator, for the report only.")):
            field.setFixedWidth(150)
            field.setToolTip(tip)
            row.addWidget(field)
        row.addStretch(1)
        self.phase_label = label("STANDBY", bold=True)
        self.phase_label.setAlignment(Qt.AlignCenter)
        self.phase_label.setFixedSize(130, 32)
        self.phase_label.setToolTip("Emission state.")
        row.addWidget(self.phase_label)
        self.theme_button = QPushButton(clicked=self.toggle_theme)
        self.theme_button.setProperty("role", "ghost")
        self.theme_button.setFixedWidth(70)
        row.addWidget(self.theme_button)
        return bar

    def build_safety(self):
        page = QWidget()
        page.setObjectName("page")
        row = QHBoxLayout(page)
        row.setContentsMargins(12, 12, 12, 12)
        row.setSpacing(12)
        left = self.side_column(290, [self.build_protocol(), self.build_target()])
        center = QVBoxLayout()
        center.setSpacing(12)
        self.verdict = label("", "verdict", True, 10)
        self.verdict.setWordWrap(True)
        self.verdict.setFixedHeight(42)
        center.addWidget(self.verdict)
        center.addLayout(self.build_readouts())
        center.addWidget(self.build_signal(), 1)
        session = self.build_session()
        right = self.side_column(310, [self.build_emission(), session], grow=session)
        row.addWidget(left)
        row.addLayout(center, 1)
        row.addWidget(right)
        return page

    @staticmethod
    def side_column(width, cards, grow=None):
        """Fixed-width column that scrolls on short screens instead of squeezing its cards."""
        inner = QWidget()
        inner.setObjectName("page")
        column = QVBoxLayout(inner)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(12)
        for frame in cards:
            column.addWidget(frame, 1 if frame is grow else 0)
        if grow is None:
            column.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidget(inner)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFixedWidth(width)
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

    def build_protocol(self):
        frame = card()
        grid = QGridLayout(frame)
        grid.setContentsMargins(16, 14, 16, 16)
        grid.setVerticalSpacing(6)
        grid.setHorizontalSpacing(8)
        self.probe = QComboBox()
        for name, mhz in PROBES:
            self.probe.addItem(name, mhz)
        self.probe.currentIndexChanged.connect(self.on_probe)
        self.f0 = self.spin(0.5, 0.01, 10, 3, 0.05)
        self.sens = self.spin(0, 0, 1e5, 1, 1)
        self.drive = self.spin(0, 0, 1000, 2, 0.1)
        self.pulse = self.spin(10, 0, 1e4, 3, 1)
        self.prf = self.spin(10, 0, 1e5, 1, 1)
        self.duration = self.spin(40, 0, 3600, 1, 1)
        self.margin = self.spin(12, 0, 99, 1, 1)
        self.hydrophone = QLineEdit(placeholderText="ID")
        self.cal_date = QLineEdit(placeholderText="YYYY-MM-DD")
        self.pri_read = self.read()
        self.duty_read = self.read()
        self.pulses_read = self.read()
        self.threshold_read = self.read()
        sections = [
            ("Transducer", [
                ("Model", self.probe, "Selecting a transducer sets the frequency."),
                ("Frequency (MHz)", self.f0, "Carrier frequency f0."),
                ("Sensitivity (kPa/V)", self.sens, "Hydrophone calibration in water: peak pressure per drive volt."),
            ]),
            ("Pulsing", [
                ("Drive (Vpk)", self.drive, "Peak drive amplitude at the transducer."),
                ("Pulse duration (ms)", self.pulse, "Duration of one pulse."),
                ("PRF (Hz)", self.prf, "Pulse repetition frequency."),
                ("PRI (ms)", self.pri_read, "Pulse repetition interval = 1 / PRF."),
                ("Duty cycle", self.duty_read, "Duty cycle = PRF x pulse duration."),
            ]),
            ("Sonication", [
                ("Duration (s)", self.duration, "Total sonication time."),
                ("Pulses", self.pulses_read, "Number of pulses delivered."),
            ]),
            ("Circuit", [
                ("Margin (%)", self.margin, "The circuit threshold sits this far below the tightest FDA drive limit."),
                ("Threshold (V)", self.threshold_read, "Drive above which the safety circuit cuts the emission."),
            ]),
            ("Calibration", [
                ("Hydrophone", self.hydrophone, "Hydrophone ID, for the report only."),
                ("Calibrated on", self.cal_date, "Hydrophone calibration date, for the report only."),
            ]),
        ]
        row = 0
        for index, (title, rows) in enumerate(sections):
            if index:
                grid.setRowMinimumHeight(row, 6)
                row += 1
            medium = self.limits["medium"]
            tip = (f"Safety is computed in free-field {medium['name']} (rho = {medium['rho_kg_m3']} kg/m3, "
                   f"c = {medium['c_m_s']} m/s): no derating, no skull, no subject data.") if index == 0 else ""
            grid.addWidget(label(title, "section", tip=tip), row, 0, 1, 2)
            row += 1
            for text, widget, tip in rows:
                grid.addWidget(label(text, tip=tip), row, 0)
                widget.setToolTip(tip)
                self.field_tips[widget] = tip
                if isinstance(widget, QComboBox):
                    widget.setFixedWidth(150)
                elif not isinstance(widget, QLabel):
                    widget.setFixedWidth(120)
                grid.addWidget(widget, row, 1, Qt.AlignRight)
                row += 1
        grid.setColumnStretch(0, 1)
        return frame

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

    def build_readouts(self):
        row = QHBoxLayout()
        row.setSpacing(10)
        self.readouts = {}
        names = [("pressure", "Pressure", "MPa")] + \
            [(key, self.limits["limits"][key]["label"], self.limits["limits"][key]["unit"]) for key in safety.KEYS] + \
            [("drive", "Drive", "V")]
        for key, title, unit in names:
            frame = card()
            box = QVBoxLayout(frame)
            box.setContentsMargins(12, 10, 12, 10)
            box.setSpacing(5)
            box.addWidget(label(title, "section"))
            line = QHBoxLayout()
            line.setSpacing(4)
            value = label("-", bold=True, size=17)
            line.addWidget(value)
            line.addWidget(label(unit.replace("cm2", "cm²"), "muted"), 0, Qt.AlignBottom)
            line.addStretch(1)
            box.addLayout(line)
            gauge = Gauge()
            box.addWidget(gauge)
            foot = label("", "muted", size=8)
            foot.setWordWrap(True)
            foot.setMinimumHeight(2 * foot.fontMetrics().lineSpacing())
            foot.setAlignment(Qt.AlignLeft | Qt.AlignTop)
            box.addWidget(foot)
            self.readouts[key] = {"frame": frame, "value": value, "gauge": gauge, "foot": foot}
            row.addWidget(frame, 1)
        return row

    def build_signal(self):
        frame = card()
        box = QVBoxLayout(frame)
        box.setContentsMargins(14, 10, 14, 12)
        box.setSpacing(8)
        top = QHBoxLayout()
        top.setSpacing(0)
        top.addWidget(label("Waveforms", "section"))
        top.addSpacing(14)
        self.legend = label("", "muted")
        self.legend.setTextFormat(Qt.RichText)
        self.legend.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        top.addWidget(self.legend, 1)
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
        self.acquire_button = QPushButton("Acquire", clicked=self.acquire)
        top.addWidget(self.acquire_button)
        self.ratio.setVisible(False)
        self.acquire_button.setVisible(False)
        box.addLayout(top)
        pg.setConfigOptions(antialias=True)
        grid = QGridLayout()
        grid.setSpacing(6)
        self.plots = {}
        ticks = QFont("Segoe UI", 7)
        for index, view in enumerate(signals.VIEWS):
            plot = pg.PlotWidget()
            plot.showGrid(x=True, y=True, alpha=0.15)
            plot.setMouseEnabled(x=True, y=False)
            plot.setMenuEnabled(False)
            plot.setMinimumSize(160, 130)
            plot.getPlotItem().setContentsMargins(2, 2, 6, 2)
            for side in ("left", "bottom"):
                plot.getAxis(side).setStyle(tickFont=ticks, tickTextOffset=3)
            plot.getAxis("left").setWidth(34)
            for side in ("left", "bottom"):
                plot.getAxis(side).enableAutoSIPrefix(False)
            plot.setToolTip(f"{TIPS[view]}\nMouse wheel: zoom in time. Double click: enlarge / restore.")
            plot.scene().sigMouseClicked.connect(lambda event, name=view: self.toggle_plot(name) if event.double() else None)
            grid.addWidget(plot, index // PLOT_COLUMNS, index % PLOT_COLUMNS)
            self.plots[view] = plot
        box.addLayout(grid, 1)
        return frame

    def toggle_plot(self, view):
        self.focused = None if self.focused == view else view
        for name, plot in self.plots.items():
            plot.setVisible(self.focused in (None, name))

    def build_emission(self):
        frame = card()
        box = QVBoxLayout(frame)
        box.setContentsMargins(16, 14, 16, 16)
        box.setSpacing(10)
        box.addWidget(label("Emission", "section", tip="Simulated emission: no RF is sent to the amplifier."))
        self.ring = Ring()
        box.addWidget(self.ring, 0, Qt.AlignHCenter)
        buttons = QHBoxLayout()
        arm = QPushButton("Arm", clicked=self.arm)
        arm.setToolTip("3 s countdown, then emission for the set duration.\nRefused if an interlock is red.")
        stop = QPushButton("Stop", clicked=self.disarm)
        stop.setToolTip("Cuts the emission immediately.")
        stop.setProperty("role", "danger")
        for button in (arm, stop):
            button.setMinimumHeight(42)
            buttons.addWidget(button)
        box.addLayout(buttons)
        box.addSpacing(4)
        box.addWidget(label("Interlocks", "section", tip="All must be green to arm. Any red one cuts the emission."))
        lights = QGridLayout()
        lights.setVerticalSpacing(7)
        lights.setHorizontalSpacing(8)
        self.lights = {}
        names = [
            ("fda", "FDA limits", "MI, ISPPA and ISPTA within the FDA limits in water."),
            ("drive", "Drive", "Drive amplitude against the circuit threshold."),
            ("measured", "Measured", "Measured peak amplitude against the circuit threshold."),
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
        box.addSpacing(4)
        self.estop_button = QPushButton(clicked=self.toggle_estop)
        self.estop_button.setMinimumHeight(36)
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
        self.test_button.setMinimumHeight(34)
        self.test_button.setToolTip("Starts a 500 kHz, 1 V sine on AD3 wavegen 1 through WaveForms.")
        box.addWidget(self.test_button)
        return frame

    def build_session(self):
        frame = card()
        box = QVBoxLayout(frame)
        box.setContentsMargins(16, 14, 16, 16)
        box.setSpacing(8)
        box.addWidget(label("Session log", "section"))
        self.log_view = QPlainTextEdit(readOnly=True)
        self.log_view.setFont(QFont("Consolas", 8))
        box.addWidget(self.log_view, 1)
        files = QHBoxLayout()
        export = QPushButton("Export report", clicked=self.export_report)
        export.setToolTip("Saves the session as JSON in the reports folder.")
        folder = QPushButton("Open folder", clicked=self.open_reports)
        folder.setToolTip("Opens the reports folder.")
        folder.setProperty("role", "ghost")
        files.addWidget(export)
        files.addWidget(folder)
        box.addLayout(files)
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
        self.target.setFixedWidth(220)
        read = QPushButton("Read MBN results", clicked=self.read_mbn)
        self.mbn_status = label("MATLAB is not running. Display only, the safety check stays in water.")
        for widget in (self.mbn_start, stop, self.target, read):
            bar.addWidget(widget)
        bar.addWidget(self.mbn_status, 1)
        column.addLayout(bar)
        return page

    def protocol(self):
        return {
            "f0_mhz": self.f0.value(), "drive_v": self.drive.value(), "sensitivity_kpa_v": self.sens.value(),
            "prf_hz": self.prf.value(), "pulse_ms": self.pulse.value(), "duration_s": self.duration.value(),
            "margin_pct": self.margin.value(),
        }

    def on_input(self):
        self.refused = False
        if self.counting or self.firing:
            self.cutoff("Protocol changed during emission")
        self.recompute()

    def on_probe(self):
        self.f0.setValue(self.probe.currentData())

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
        prf = self.prf.value()
        self.pri_read.setText(f"{1000 / prf:.1f}" if prf > 0 else "-")
        self.duty_read.setText(f"{r['duty'] * 100:.1f} %")
        self.pulses_read.setText(str(r["pulses"]))
        self.threshold_read.setText(f"{r['v_threshold']:.2f}" if math.isfinite(r["v_threshold"]) else "-")
        self.paint_fields(r)
        self.paint_readouts(r)
        self.update_signal()
        self.paint_verdict(r)
        self.paint_lights(r)
        self.paint_emission()

    def paint_fields(self, r):
        p = self.protocol()
        issues = {}
        if p["f0_mhz"] <= 0:
            issues[self.f0] = "Must be positive."
        if p["sensitivity_kpa_v"] <= 0:
            issues[self.sens] = "Enter the hydrophone sensitivity measured in water."
        for box, key in ((self.prf, "prf_hz"), (self.pulse, "pulse_ms"), (self.duration, "duration_s")):
            if p[key] <= 0:
                issues[box] = "Must be positive."
        if not issues and r["duty"] > 1:
            issues[self.pulse] = issues[self.prf] = "The pulse is longer than the PRF period."
        if not r["errors"] and p["drive_v"] > r["v_threshold"]:
            issues[self.drive] = f"Above the circuit threshold {r['v_threshold']:.2f} V."
        for box in (self.f0, self.sens, self.drive, self.pulse, self.prf, self.duration, self.margin):
            issue = issues.get(box, "")
            box.setProperty("invalid", bool(issue))
            box.setToolTip(f"{self.field_tips[box]}\n\n⚠ {issue}" if issue else self.field_tips[box])
            repolish(box)

    def paint_readouts(self, r):
        c = self.colors
        calibrated = self.sens.value() > 0 and not r["errors"]
        for key in ("pressure",) + safety.KEYS:
            tile = self.readouts[key]
            if not calibrated:
                tile["value"].setText("-")
                tile["value"].setStyleSheet(f"color: {c['muted']}")
                tile["gauge"].set_value(0, c["ok"])
                tile["foot"].setText("needs calibration" if self.sens.value() <= 0 else "incomplete protocol")
                tile["frame"].setToolTip("")
                continue
            if key == "pressure":
                pmax = min(r["pmax_mpa"].values())
                ratio = r["pressure_mpa"] / pmax
                tile["value"].setText(f"{r['pressure_mpa']:.3f}")
                tile["foot"].setText(f"max {pmax:.3f}\u00a0MPa · {100 * ratio:.0f}\u00a0%")
                tile["frame"].setToolTip(f"Peak pressure in water = sensitivity x drive.\nMax allowed by the tightest limit "
                                         f"({self.limits['limits'][r['binding']]['label']}): {pmax:.3f} MPa.")
            else:
                lim = self.limits["limits"][key]
                ratio = r["ratio"][key]
                tile["value"].setText(fmt(r[key]))
                tile["foot"].setText(f"limit\u00a0{lim['max']:g} · {100 * ratio:.0f}\u00a0%")
                tile["frame"].setToolTip(f"{FORMULAS[key]}\nMax drive for this limit: {r['vmax'][key]:.2f} V.")
            tile["value"].setStyleSheet(f"color: {self.level(ratio)}")
            tile["gauge"].set_value(ratio, self.level(ratio))
        tile = self.readouts["drive"]
        drive = self.drive.value()
        tile["value"].setText(f"{drive:.2f}")
        if r["errors"]:
            tile["value"].setStyleSheet(f"color: {c['text']}")
            tile["gauge"].set_value(0, c["ok"])
            tile["foot"].setText("threshold -")
            tile["frame"].setToolTip("")
        else:
            ratio = drive / r["v_threshold"]
            tile["value"].setStyleSheet(f"color: {RED if ratio > 1 else self.level(ratio)}")
            tile["gauge"].set_value(ratio, RED if ratio > 1 else self.level(ratio))
            tile["foot"].setText(f"threshold {r['v_threshold']:.2f}\u00a0V · {100 * ratio:.0f}\u00a0%")
            tile["frame"].setToolTip(f"Circuit threshold = tightest drive limit ({self.limits['limits'][r['binding']]['label']}, "
                                     f"{r['v_limit']:.2f} V) minus the {self.margin.value():g} % margin.")

    def on_source(self):
        index = self.source.currentIndex()
        self.capture = None
        self.capture_note = ""
        self.acquire_button.setText(["", "Acquire", "Load CSV"][index])
        self.acquire_button.setVisible(index != 0)
        self.ratio.setVisible(index != 0)
        self.log("Signal source: " + self.source.currentText() + ".")
        self.recompute()

    def on_ratio(self):
        if self.capture is not None and self.capture["source"] != "demo":
            self.capture = None
            self.capture_note = "probe ratio changed, acquire again"
        self.recompute()

    def acquire(self):
        protocol = self.protocol()
        if not signals.valid(protocol):
            self.capture_note = "set f0, PRF and pulse first"
            self.render_plots()
            return
        try:
            if self.source.currentIndex() == 1:
                self.legend.setText("Acquiring from the AD3 scope...")
                QApplication.processEvents()
                self.capture = signals.Ad3Scope().capture(protocol, self.ratio.value())
            else:
                path, _ = QFileDialog.getOpenFileName(self, "Scope export", str(safety.ROOT), "CSV (*.csv *.txt)")
                if not path:
                    return
                self.capture = signals.load_csv(path, protocol, self.ratio.value())
            self.log(f"Signal captured from {self.source.currentText()}.")
        except (OSError, RuntimeError, ValueError) as err:
            self.capture = None
            self.capture_note = "capture failed, see the log"
            self.log(f"Capture failed: {err}")
        self.recompute()

    def update_signal(self):
        protocol = self.protocol()
        valid = signals.valid(protocol)
        if self.source.currentIndex() == 0:
            self.capture = signals.demo_capture(protocol) if valid and protocol["drive_v"] > 0 else None
            self.capture_note = "drive is 0 V" if valid else ""
        self.measured = signals.analyze(self.capture, protocol) if valid and self.capture else None
        self.render_plots()

    def render_plots(self, *_):
        c = self.colors
        protocol = self.protocol()
        valid = signals.valid(protocol)
        self.paint_legend(protocol, valid)
        for view, plot in self.plots.items():
            plot.clear()
            if not valid:
                self.title(plot, view)
                continue
            theory = signals.plot_spec(view, protocol, self.result, self.limits)
            measured = signals.plot_spec(view, protocol, self.result, self.limits, self.capture) if self.capture else None
            if view == "Spectrum":
                span = (-70, 5)
                ys, yp = 1, ""
            else:
                values = [np.asarray(y) for spec in (theory, measured) if spec for _, y in spec["curves"]]
                values += [np.asarray(spec["lines"]) for spec in (theory, measured) if spec and spec["lines"]]
                top = max([float(np.abs(v).max()) for v in values if v.size] + [0]) * 1.15 or 1
                low = min([float(v.min()) for v in values if v.size] + [0])
                ys, yp = pg.siScale(top)
                span = ((-0.03 * top if low >= 0 else -top) * ys, top * ys)
            xs, xp = pg.siScale(max(abs(value) for value in theory["xrange"]))
            if measured is not None:
                self.draw(plot, measured, pg.mkPen(ORANGE, width=1.3), ORANGE, xs, ys)
            self.draw(plot, theory, pg.mkPen(c["primary"], width=2), RED, xs, ys)
            self.title(plot, view, f"{xp}{theory['x'][1]} · {yp}{theory['y'][1]}")
            plot.setXRange(*(value * xs for value in theory["xrange"]), padding=0)
            plot.setYRange(*span, padding=0)
            note = theory["missing"] or (measured["missing"] if measured else "")
            if note:
                text = pg.TextItem(note, color=c["muted"], anchor=(0.5, 0.5))
                text.setPos(sum(theory["xrange"]) / 2 * xs, sum(span) / 2)
                plot.addItem(text)

    def paint_legend(self, protocol, valid):
        c = self.colors
        if not valid:
            self.legend.setText("Set f0, PRF and pulse to draw the waveforms.")
            self.legend.setToolTip("")
            return
        theory = f"<span style='color:{c['primary']}'>━━</span> Theory"
        if self.capture is None:
            measured = f"<span style='color:{ORANGE}'>━━</span> Measured: {self.capture_note or 'no capture yet'}"
            self.legend.setToolTip("")
        else:
            demo = " (demo)" if self.capture["source"] == "demo" else ""
            measured = f"<span style='color:{ORANGE}'>━━</span> Measured{demo}"
            summary = self.measured_summary()
            self.legend.setToolTip((f"<b>{summary}</b><br><br>" if summary else "") + self.measured_text(protocol))
        self.legend.setText(f"{theory}&nbsp;&nbsp;&nbsp;{measured}")

    @staticmethod
    def draw(plot, spec, pen, line_color, xs, ys):
        for x, y in spec["curves"]:
            plot.plot(np.asarray(x) * xs, np.asarray(y) * ys, pen=pen)
        for value in spec["lines"]:
            plot.addItem(pg.InfiniteLine(pos=value * ys, angle=0, movable=False,
                                         pen=pg.mkPen(line_color, width=1, style=Qt.DashLine)))

    def title(self, plot, text, note=""):
        note = f"<span style='color:{self.colors['muted']}'>&nbsp;&nbsp;{note}</span>" if note else ""
        plot.setTitle(f"<b>{text}</b>{note}", color=self.colors["text"], size="8.5pt")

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

    def paint_verdict(self, r):
        c = self.colors
        if r["errors"]:
            tone, text, tip = "warn", "!   Incomplete protocol: " + r["errors"][0], "\n".join(r["errors"])
        elif r["ok"]:
            tone = "ok"
            text = f"✓   Within FDA limits in water  ·  circuit threshold {r['v_threshold']:.2f} V"
            tip = "MI, ISPPA and ISPTA are all below their FDA limits at this drive."
        else:
            over = [self.limits["limits"][key]["label"] for key in safety.KEYS if r["ratio"][key] > 1]
            text = "✕   Over FDA limit: " + ", ".join(over) if over else "✕   Drive above the circuit threshold"
            tone, tip = "bad", "\n".join(r["failures"])
        self.verdict.setText(text)
        self.verdict.setToolTip(tip)
        self.verdict.setStyleSheet(f"background: {c[tone + '_bg']}; color: {c[tone + '_fg']}; border-radius: 8px; "
                                   f"padding-left: 16px; border: 1px solid {tint(c[tone + '_fg'], 0.3)}")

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
            demo = " (demo)" if self.capture["source"] == "demo" else ""
            self.paint_light("measured", "bad" if self.measured_over() else "ok", f"{self.measured['vpk']:.2f} V{demo}")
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
            match = abs(m["freq_mhz"] - self.f0.value()) <= 0.05
            self.paint_light("mbn", "ok" if match else "warn", "match" if match else f"{m['freq_mhz']:.2f} MHz")
            self.target_reads["target"].setText(str(m["target"]))
            self.target_reads["pose"].setText(str(m["pose"]))
            self.target_reads["freq"].setText(f"{m['freq_mhz']:.3f} MHz")
            self.target_reads["freq"].setStyleSheet("" if match else f"color: {AMBER}")
            self.target_reads["freq"].setToolTip("" if match else f"Differs from f0 = {self.f0.value():.3f} MHz.")

    def paint_emission(self, elapsed=0.0):
        c = self.colors
        tone = PHASE_TONES[self.phase]
        self.phase_label.setText(self.phase)
        self.phase_label.setStyleSheet(f"background: {c[tone + '_bg']}; color: {c[tone + '_fg']}; border-radius: 16px; "
                                       f"border: 1px solid {tint(c[tone + '_fg'], 0.3)}")
        self.estop_button.setText("Subject e-stop closed" if self.estop else "Subject e-stop open")
        self.estop_button.setToolTip("Simulated subject e-stop. Click to " + ("open it." if self.estop else "close it."))
        state = "ok" if self.estop else "bad"
        self.estop_button.setStyleSheet(f"background: {c[state + '_bg']}; color: {c[state + '_fg']}; "
                                        f"border: 1px solid {c[state + '_fg']}; font-weight: bold")
        self.test_button.setText("Stop test tir" if self.test_on else "Test tir  (AD3, 500 kHz)")
        self.test_button.setProperty("role", "danger" if self.test_on else "ghost")
        repolish(self.test_button)
        self.paint_ring(elapsed)

    def paint_ring(self, elapsed=0.0):
        c = self.colors
        total = self.duration.value()
        pulses = self.result["pulses"] if self.result else 0
        if self.phase == "ARMED":
            text, sub, fraction, color = str(max(1, math.ceil(3 - elapsed))), "arming", elapsed / 3, AMBER
        elif self.phase == "FIRING":
            done = min(int(elapsed * self.prf.value()) + 1, pulses)
            text, sub, fraction, color = f"{elapsed:.1f} s", f"of {total:g} s · pulse {done} / {pulses}", elapsed / max(total, 1e-9), GREEN
        elif self.phase == "DONE":
            text, sub, fraction, color = "Done", f"{total:g} s · {pulses} pulses", 1, c["primary"]
        elif self.phase == "CUT":
            text, sub, fraction, color = "Cut", self.note, self.cut_fraction, RED
        elif self.refused:
            text, sub, fraction, color = "Refused", self.note, 0, RED
        else:
            text, sub, fraction, color = "Ready", f"{total:g} s · {pulses} pulses", 0, c["primary"]
        self.ring.set_state(text, sub, fraction, color)
        self.ring.setToolTip(self.note if self.phase == "CUT" or self.refused else "Simulated emission: no RF is sent to the amplifier.")

    def arm_block(self):
        r = self.result
        if r["errors"]:
            return r["errors"][0]
        if not r["ok"]:
            return r["failures"][0]
        if self.measured_over():
            return f"Measured amplitude {self.measured['vpk']:.2f} V is above the circuit threshold {r['v_threshold']:.2f} V."
        if not self.estop:
            return "Subject e-stop is open."
        if self.fault_thermal.isChecked() or self.fault_over.isChecked():
            return "Amplifier reports a fault."
        return ""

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
        self.phase = "ARMED"
        self.outcome = ""
        self.log(f"Armed: {self.drive.value():.2f} V, threshold {self.result['v_threshold']:.2f} V, {self.duration.value():g} s.")
        self.paint_emission()

    def disarm(self):
        if self.counting or self.firing:
            self.cutoff("Stopped by the operator")
            return
        self.phase = "STANDBY"
        self.refused = False
        self.paint_emission()

    def cutoff(self, why):
        elapsed = time.monotonic() - self.t0
        self.cut_fraction = elapsed / max(self.duration.value(), 1e-9) if self.firing else 0
        self.counting = False
        self.firing = False
        self.phase = "CUT"
        self.note = why
        self.outcome = "Cut: " + why
        self.log("Emission cut: " + why)
        self.paint_emission()

    def on_tick(self):
        if not (self.counting or self.firing):
            return
        reason = self.arm_block()
        if reason:
            self.cutoff(reason)
            return
        elapsed = time.monotonic() - self.t0
        if self.counting:
            if elapsed < 3:
                self.paint_ring(elapsed)
                return
            self.counting = False
            self.firing = True
            self.t0 = time.monotonic()
            self.phase = "FIRING"
            self.log("Emission started (simulated).")
            self.paint_emission()
            return
        total = self.duration.value()
        if elapsed >= total:
            self.firing = False
            self.phase = "DONE"
            self.outcome = "Completed within limits"
            self.log(f"Emission completed: {total:g} s, {self.result['pulses']} pulses.")
            self.paint_emission()
        else:
            self.paint_ring(elapsed)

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
            "subject": self.subject.text(), "operator": self.operator.text(),
            "phase": self.phase, "outcome": self.outcome, "limits": self.limits, "protocol": self.protocol(),
            "calibration": {"hydrophone": self.hydrophone.text(), "date": self.cal_date.text(), "transducer": self.probe.currentText()},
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

    def toggle_theme(self):
        self.apply_theme("dark" if self.theme == "light" else "light")

    def apply_theme(self, name):
        self.theme = name
        c = self.colors = PALETTES[name]
        self.theme_button.setText("Dark" if name == "light" else "Light")
        self.setStyleSheet(f"""
            QMainWindow, QWidget#page {{ background: {c['page']}; }}
            QFrame#header {{ background: {c['card']}; border-bottom: 1px solid {c['border']}; }}
            QFrame#card {{ background: {c['card']}; border: 1px solid {c['border']}; border-radius: 10px; }}
            QLabel {{ color: {c['text']}; background: transparent; border: none; }}
            QLabel[role="muted"], QLabel[role="section"] {{ color: {c['muted']}; }}
            QLabel#mark {{ background: {c['primary']}; color: white; border-radius: 8px; }}
            QCheckBox {{ color: {c['text']}; }}
            QPushButton {{ background: {c['primary']}; color: white; border: none; padding: 7px 14px; border-radius: 6px;
                font-weight: bold; }}
            QPushButton:hover {{ background: {c['info_fg']}; }}
            QPushButton[role="ghost"] {{ background: {c['card']}; color: {c['text']}; border: 1px solid {c['border']}; }}
            QPushButton[role="ghost"]:hover {{ background: {c['hover']}; }}
            QPushButton[role="danger"] {{ background: {RED}; color: white; }}
            QPushButton[role="danger"]:hover {{ background: #b91c1c; }}
            QScrollArea {{ background: transparent; border: none; }}
            QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
            QScrollBar::handle:vertical {{ background: {tint(c['muted'], 0.45)}; border-radius: 4px; min-height: 30px; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
            QLineEdit, QDoubleSpinBox, QComboBox, QPlainTextEdit {{ background: {c['field']}; color: {c['text']};
                border: 1px solid {c['border']}; border-radius: 6px; padding: 4px 6px; }}
            QLineEdit:focus, QDoubleSpinBox:focus, QComboBox:focus {{ border: 1px solid {c['primary']}; }}
            QDoubleSpinBox[invalid="true"] {{ border: 1px solid {RED}; background: {c['bad_bg']}; }}
            QComboBox QAbstractItemView {{ background: {c['card']}; color: {c['text']}; border: 1px solid {c['border']}; }}
            QTabWidget::pane {{ border: none; }}
            QTabBar {{ background: {c['card']}; }}
            QTabBar::tab {{ background: {c['card']}; color: {c['muted']}; padding: 8px 18px; border: none;
                border-bottom: 2px solid transparent; }}
            QTabBar::tab:selected {{ color: {c['text']}; border-bottom: 2px solid {c['primary']}; font-weight: bold; }}
            QTabBar::tab:hover {{ color: {c['text']}; }}
            QToolTip {{ background: {c['card']}; color: {c['text']}; border: 1px solid {c['border']}; padding: 6px; }}
        """)
        self.ring.set_palette(c)
        for tile in self.readouts.values():
            tile["gauge"].track = QColor(c["track"])
        self.style_plots()
        self.recompute()

    def style_plots(self):
        c = self.colors
        for plot in self.plots.values():
            plot.setBackground(c["card"])
            for side in ("left", "bottom"):
                plot.getAxis(side).setPen(c["border"])
                plot.getAxis(side).setTextPen(c["muted"])

    def closeEvent(self, event):
        self.clock.stop()
        self.mbn_clock.stop()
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

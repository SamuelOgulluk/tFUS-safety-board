"""Monitoring tab of the STM32 safety board: link, state, faults, inputs, MCP3208 channels, and plots.

Structure of this file:
1. Plot definitions and small formatting helpers (`watts`, `lamp`).
2. `BoardPanel` — read-only telemetry monitor organized into:
   - UI card and plot grid builders
   - Serial/simulator link lifecycle and operator commands (STOP, ESTOP, CLEAR, PA_POWER)
   - Incoming frame handlers, CSV recording, and history controls
   - Live painting of state, faults, MCP3208 channels, power estimates, and time-series plots
"""

import csv
import math
import time
from datetime import datetime

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QButtonGroup, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)
import numpy as np
import pyqtgraph as pg

import board
import safety
from firmware_flash import FirmwareFlashDialog
from widgets import AMBER, RED, FlowLayout, Gauge, PlotGrid, Reflow, card, font, label, pair, repolish, tint

WINDOWS = {"10 s": 10, "1 min": 60, "5 min": 300}
KEEP = 3000
COLUMNS = ["rms0", "rms1", "mean0", "mean1", "peak0", "peak1", *(f"ch{i}" for i in range(8)), "adc_age", "mon_age"]
COL = {name: index for index, name in enumerate(COLUMNS)}
BLUE, ORANGE, PURPLE, TEAL, PINK, LIME = "#2563eb", "#ea580c", "#7c3aed", "#0d9488", "#db2777", "#65a30d"
PLOTS = {
    "power": ("RF power, upper bound", "Power (W)",
              "Firmware upper bound from the internal ADC (PA0/PA1, 200 k pairs/s), sampled at each telemetry frame.\n"
              "Dashed: instantaneous ceilings of the active configuration (0 when not configured).",
              [("rms0", "Forward J1", BLUE, None), ("rms1", "Reflected J2", ORANGE, None),
               ("peak0", "Ceiling J1", BLUE, Qt.DashLine), ("peak1", "Ceiling J2", ORANGE, Qt.DashLine)]),
    "mean": ("Average power", "Power (W)",
             "Dose history kept by the firmware, 1 ms bins.\nAfter a reset it starts at the 100 W worst case and "
             "decays over 10 s.", [("mean0", "Short window", PURPLE, None), ("mean1", "10 s", TEAL, None)]),
    "rms": ("RMS detectors, MCP3208 CH0-CH1", "Pin voltage (V)",
            "Detector outputs read by the external MCP3208 (3.000 V reference, 12 bits).",
            [("ch0", "CH0 J1", BLUE, None), ("ch1", "CH1 J2", ORANGE, None)]),
    "thresholds": ("Comparator thresholds, CH2-CH5", "Pin voltage (V)",
                   "Threshold DAC outputs read back by the MCP3208.\nWhile configured, the firmware faults (DAC) "
                   "beyond the readback tolerance.",
                   [("ch2", "J1 high", BLUE, None), ("ch3", "J1 low", BLUE, Qt.DashLine),
                    ("ch4", "J2 high", ORANGE, None), ("ch5", "J2 low", ORANGE, Qt.DashLine)]),
    "rails": ("Supply rails, CH6-CH7", "Rail voltage (V)",
              "Rails through 1:2 dividers, shown at their real value.\nDotted: firmware window (RAIL fault while "
              "configured).", [("ch6", "5 V", PINK, None), ("ch7", "3.3 V", LIME, None)]),
    "ages": ("Data age at telemetry", "Age (ms)",
             "Age of the latest internal ADC block and MCP3208 frame.\nFirmware faults (ADC_STALE) above 1.5 ms "
             "and 30 ms (configured).", [("adc_age", "Internal ADC", BLUE, None), ("mon_age", "MCP3208", PURPLE, None)]),
}


def watts(value):
    """Format a power reading in mW (< 1 W) or W, or `'n/a'` if missing/non-finite."""
    if value is None or not math.isfinite(value):
        return "n/a"
    return f"{value * 1000:.1f} mW" if value < 1 else f"{value:.2f} W"


def lamp():
    """Create a 10x10 px circular status indicator QLabel."""
    widget = QLabel()
    widget.setFixedSize(10, 10)
    return widget


# =============================================================================
# 2. STM32 safety board monitoring panel
# =============================================================================

class BoardPanel(QWidget):
    """Monitor: never configures nor starts the board. STOP and CLEAR are the operator commands; the amplifier mains
    (PA_POWER) are closed automatically after connecting and opened on disconnecting."""

    def __init__(self, scene, log):
        """Build the monitoring cards and telemetry plots, scan serial ports, and start the 10 Hz clock."""
        super().__init__()
        self.setObjectName("page")
        self.scene = scene
        self.log = log
        self.colors = None
        self.link = None
        self.last = None
        self.rails_info = None
        self.detect_info = None
        self.cond_info = None
        self.times = []
        self.rows = []
        self.arrivals = []
        self.tr_events = []
        self.seen = 0
        self.extremes = [[math.inf, -math.inf] for _ in range(8)]
        self.window = 60
        self.pending = {}
        self.mains_wanted = False
        self.mains_tries = 0
        self.mains_last = 0.0
        self.stop_check = None
        self.paused = False
        self.record = None
        self.writer = None
        self.trigger_sink = None
        self.status_sink = None
        row = QHBoxLayout(self)
        row.setContentsMargins(10, 10, 10, 10)
        row.setSpacing(10)
        row.addWidget(self.side([
            self.build_link(), self.build_board(), self.build_inputs(),
            self.build_diagnostics(), self.build_faults(),
        ]))
        right = QVBoxLayout()
        right.setSpacing(10)
        right.addWidget(Reflow([self.build_channels(), self.build_power()], [3, 2]))
        right.addWidget(self.build_plots(), 1)
        row.addLayout(right, 1)
        self.scan()
        self.clock = QTimer(self, interval=100, timeout=self.on_tick)
        self.clock.start()

    # =========================================================================
    # 1. UI card and plot grid builders
    # =========================================================================

    @staticmethod
    def side(cards):
        """Wrap the left-hand status cards in a vertically scrollable sidebar."""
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
        scroll.setMaximumWidth(inner.minimumSizeHint().width() + 60)
        return scroll

    @staticmethod
    def box(frame, title, tip=""):
        """Create a padded vertical layout with a section title inside `frame`."""
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)
        layout.addWidget(label(title, "section", tip=tip))
        return layout

    @staticmethod
    def pairs(layout, names):
        """Name / value rows; returns the value labels by key."""
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(4)
        values = {}
        for index, (key, text, tip) in enumerate(names):
            grid.addWidget(label(text, "muted", tip=tip), index, 0)
            value = label("-", tip=tip)
            value.setFont(font(9, mono=True))
            value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            grid.addWidget(value, index, 1)
            values[key] = value
        grid.setColumnStretch(1, 1)
        layout.addLayout(grid)
        return values

    def build_link(self):
        """Build the serial/simulator connection card and link health counters."""
        frame = card("blue")
        layout = self.box(frame, "Safety board link", "USART2 through the ST-LINK virtual COM port, 115200 8N1.")
        row = QHBoxLayout()
        row.setSpacing(6)
        self.port = QComboBox()
        self.port.setMinimumWidth(150)
        self.port.setToolTip("Serial port of the Nucleo, or the simulated board.")
        row.addWidget(self.port, 1)
        scan = QPushButton("Scan", clicked=self.scan)
        scan.setProperty("role", "ghost")
        scan.setProperty("scale", "small")
        scan.setToolTip("List the serial ports again.")
        row.addWidget(scan)
        layout.addLayout(row)
        actions = QHBoxLayout()
        actions.setSpacing(6)
        self.connect_button = QPushButton("Connect", clicked=self.toggle_link)
        self.connect_button.setMinimumHeight(30)
        actions.addWidget(self.connect_button, 1)
        self.flash_button = QPushButton("Flash firmware...", clicked=self.open_flash_dialog)
        self.flash_button.setProperty("role", "ghost")
        self.flash_button.setMinimumHeight(30)
        self.flash_button.setToolTip(
            "Build and flash the STM32F401RE firmware directly onto the Nucleo board\n"
            "(ST-LINK USB Mass Storage, STM32CubeProgrammer, st-flash, or OpenOCD)."
        )
        actions.addWidget(self.flash_button)
        layout.addLayout(actions)
        self.link_note = label("Not connected.", "muted")
        self.link_note.setWordWrap(True)
        layout.addWidget(self.link_note)
        self.link_values = self.pairs(layout, [
            ("rate", "Telemetry", "Status frames per second (firmware sends 10 Hz)."),
            ("age", "Last frame", "Time since the last status frame."),
            ("frames", "Frames", "Valid frames received."),
            ("crc", "Rejected", "Bytes skipped for bad version, length or CRC."),
            ("lost", "Lost", "Frames missing in the board sequence numbers."),
            ("session", "Session", "Session id of the telemetry; ours is required for CLEAR."),
            ("tr", "MRI TR", "TR trigger edges received on the BNC input: count and last interval."),
            ("mains", "Amp. mains", "Mains contactor of the amplifier (PA_POWER): closed automatically after connecting, opened on disconnecting or on a fault. START is accepted 2 s after it closes."),
        ])
        return frame

    def build_board(self):
        """Build the MCU state badge, calibration profile summary, and 10 s dose history bar."""
        frame = card("indigo")
        layout = self.box(frame, "Board state")
        self.state_badge = label("OFFLINE", bold=True, size=12)
        self.state_badge.setAlignment(Qt.AlignCenter)
        self.state_badge.setMinimumHeight(36)
        layout.addWidget(self.state_badge)
        self.board_values = self.pairs(layout, [
            ("clock", "MCU clock", "time_us of the board, wraps every 71.6 min."),
            ("profile", "Profile", "Calibration profile compiled into the firmware."),
            ("kind", "Profile type", "Qualified, or synthetic bench profile (never for humans)."),
            ("usable", "Measurements", "Power estimates are valid only with a usable profile."),
            ("configured", "Configured", "A configuration is loaded (only the main console may send one)."),
            ("digest", "Config digest", "CRC32 of the active configuration."),
            ("adc_age", "Internal ADC age", "Age of the latest PA0/PA1 block; ADC_STALE above 1.5 ms."),
            ("mon_age", "MCP3208 age", "Age of the latest MCP3208 frame; ADC_STALE above 30 ms when configured."),
        ])
        history = QHBoxLayout()
        history.addWidget(label("Dose history", "muted", tip="The board needs 10 s of history before leaving BOOT."))
        self.history_gauge = Gauge()
        history.addWidget(self.history_gauge, 1)
        self.history_value = label("-")
        self.history_value.setFont(font(9, mono=True))
        history.addWidget(self.history_value)
        layout.addLayout(history)
        return frame

    def build_inputs(self):
        """Build the digital input lamps (ARMED, OV, GATE, RANGE) and range feedback rows."""
        frame = card("teal")
        layout = self.box(frame, "Inputs", "Logic inputs read by the MCU at each status frame.")
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(5)
        self.input_lamps = []
        for index, (name, tip) in enumerate(board.INPUTS):
            light = lamp()
            grid.addWidget(light, index // 2, (index % 2) * 2)
            grid.addWidget(label(name, tip=tip), index // 2, (index % 2) * 2 + 1)
            self.input_lamps.append(light)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)
        layout.addLayout(grid)
        self.range_values = self.pairs(layout, [
            ("j1", "Range J1", "Requested by the firmware / relay feedback."),
            ("j2", "Range J2", "Requested by the firmware / relay feedback."),
        ])
        return frame

    def build_diagnostics(self):
        """Build the MCU diagnostics card: 4 rails + VDDA (MSG_RAILS), V_DET_HI (MSG_DETECT), and CLEAR_N (MSG_CONDITIONS)."""
        frame = card("blue")
        layout = self.box(
            frame,
            "MCU diagnostics",
            "Independent MCU ADC1 rail measurements (1 Hz), RF activity threshold, and U74A CLEAR_N interlock conditions.",
        )
        self.diag_values = self.pairs(layout, [
            ("v12", "12 V rail", "MCU ADC1 IN15 (10k/47k divider); window 9.0-14.5 V."),
            ("v6v5", "6.5 V rail", "MCU ADC1 IN6 (10k/22k divider); window 6.0-7.0 V."),
            ("v5", "5 V rail (MCU)", "MCU ADC1 IN7 (1:2 divider); window 4.75-5.25 V."),
            ("v3v3", "3.3 V rail (MCU)", "MCU ADC1 IN9 (1:2 divider); window 3.0-3.55 V."),
            ("vdda", "Nucleo VDDA", "Computed from factory VREFINT calibration; window 3.0-3.6 V."),
            ("vdet", "RF detect thr.", "V_DET_HI and half-window (V_DET_HI - 1.25 V) on PC4."),
        ])
        layout.addWidget(label("CLEAR_N interlocks", "muted", bold=True, size=8,
                               tip="U74A 8-input AND gate + CLEAR_N + ARMED (green = OK, red = blocking)."))
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(4)
        self.cond_lamps = []
        cond_labels = (
            ("PWR5", "5 V rail OK (PA11)"),
            ("SUPPLY", "Analog supplies OK (PA12)"),
            ("WD", "Hardware watchdog OK (PB7)"),
            ("GAIN J1", "J1 range relay matches request"),
            ("GAIN J2", "J2 range relay matches request"),
            ("TRX", "TRX blanking path OK (PC12)"),
            ("OV", "No over-voltage trip active"),
            ("CONFIG", "CONFIG_VALID confirmed (PC11)"),
            ("CLEAR_N", "Arming latch clear line high (PD2)"),
            ("ARMED", "Physical arming latch active"),
        )
        for index, (short, tip) in enumerate(cond_labels):
            light = lamp()
            grid.addWidget(light, index // 2, (index % 2) * 2)
            grid.addWidget(label(short, tip=tip), index // 2, (index % 2) * 2 + 1)
            self.cond_lamps.append(light)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)
        layout.addLayout(grid)
        return frame

    def build_faults(self):
        """Build the 24-bit latched/historical fault lamps and Clear faults button."""
        frame = card("amber")
        layout = self.box(frame, "Faults", "Red: latched now. Amber: seen since connecting. Faults latch until CLEAR.")
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(4)
        self.fault_lamps = []
        for index, (name, tip) in enumerate(board.FAULTS):
            light = lamp()
            text = label(name, tip=f"Bit {index}: {tip}")
            grid.addWidget(light, index // 2, (index % 2) * 2)
            grid.addWidget(text, index // 2, (index % 2) * 2 + 1)
            self.fault_lamps.append((light, text))
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)
        layout.addLayout(grid)
        self.fault_note = label("", "muted")
        self.fault_note.setWordWrap(True)
        layout.addWidget(self.fault_note)
        self.clear_button = QPushButton("Clear faults", clicked=lambda: self.command(board.CLEAR))
        self.clear_button.setProperty("role", "ghost")
        self.clear_button.setToolTip("Accepted only in FAULT, rails good and no RF or gate; dose history is kept.")
        layout.addWidget(self.clear_button)
        return frame

    def build_channels(self):
        """Build the 8-channel MCP3208 live table (code, pin V, scaled V, min/max, verdict)."""
        frame = card("cyan")
        layout = self.box(frame, "MCP3208 monitor ADC", "External 12-bit ADC, 3.000 V reference, read by the MCU.")
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(3)
        for column, text in enumerate(("Ch", "Signal", "Code", "Pin", "Value", "Min", "Max", "")):
            head = label(text, "muted", bold=True, size=8)
            head.setAlignment(Qt.AlignLeft if column < 2 else Qt.AlignRight)
            grid.addWidget(head, 0, column)
        self.channel_cells = []
        mono = font(9, mono=True)
        for index, (ch, name, tip, scale, window) in enumerate(board.CHANNELS):
            cells = [label(ch, "muted", tip=tip), label(name, tip=tip)]
            for _ in range(5):
                cell = label("-")
                cell.setFont(mono)
                cell.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                cells.append(cell)
            cells.append(label("", "state"))
            for column, cell in enumerate(cells):
                grid.addWidget(cell, index + 1, column)
            self.channel_cells.append(cells)
        grid.setColumnStretch(1, 1)
        layout.addLayout(grid)
        layout.addStretch(1)
        return frame

    def build_power(self):
        """Build the firmware power estimate summary (RMS, mean, ceilings, reflected ratio)."""
        frame = card("slate")
        layout = self.box(frame, "Firmware power estimate", "Values computed on the board from its calibration profile.")
        self.power_values = self.pairs(layout, [
            ("rms0", "Forward J1", "RMS upper bound, internal ADC PA0."),
            ("rms1", "Reflected J2", "RMS upper bound, internal ADC PA1."),
            ("ratio", "Reflected / forward", "Mismatch indicator; only meaningful during RF."),
            ("mean0", "Mean, short window", "Average over the configured short window (100 ms by default)."),
            ("mean1", "Mean, 10 s", "Average over the last 10 s."),
            ("peak0", "Ceiling J1", "Instantaneous forward ceiling of the configuration."),
            ("peak1", "Ceiling J2", "Instantaneous reflected ceiling of the configuration."),
        ])
        layout.addStretch(1)
        return frame

    def build_plots(self):
        """Build the time-window controls, CSV recording toggle, and 6-panel telemetry PlotGrid."""
        frame = card()
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(14, 10, 14, 12)
        layout.setSpacing(8)
        top = FlowLayout(spacing=10, line=6, right=1)
        top.addWidget(label("Telemetry", "section", tip="One point per status frame, newest on the right."))
        segments = []
        self.window_group = QButtonGroup(self)
        for index, name in enumerate(WINDOWS):
            button = QPushButton(name)
            button.setCheckable(True)
            button.setChecked(WINDOWS[name] == self.window)
            button.setProperty("role", "seg")
            button.setProperty("pos", "first" if index == 0 else "last" if index == len(WINDOWS) - 1 else "middle")
            self.window_group.addButton(button, index)
            segments.append(button)
        top.addWidget(pair(*segments, spacing=0))
        self.window_group.idClicked.connect(self.on_window)
        self.pause_button = QPushButton("Pause", clicked=self.toggle_pause)
        self.pause_button.setCheckable(True)
        self.pause_button.setToolTip("Freeze the plots; frames keep being recorded.")
        self.record_button = QPushButton("Record CSV", clicked=self.toggle_record)
        self.record_button.setCheckable(True)
        self.record_button.setToolTip("Write every status frame to reports/board_*.csv.")
        clear = QPushButton("Clear", clicked=self.clear_history)
        clear.setToolTip("Forget the plotted history and min / max.")
        for button in (self.pause_button, self.record_button, clear):
            button.setProperty("role", "ghost")
            button.setProperty("scale", "small")
        top.addWidget(pair(self.pause_button, self.record_button, clear))
        layout.addLayout(top)
        self.plots = {}
        self.curves = {}
        self.bands = []
        ticks = font(8)
        for key, (title, unit, tip, series) in PLOTS.items():
            plot = pg.PlotWidget()
            plot.setMouseEnabled(x=False, y=False)
            plot.setMenuEnabled(False)
            plot.hideButtons()
            plot.setMinimumSize(160, 110)
            plot.getPlotItem().setContentsMargins(4, 4, 10, 4)
            for side in ("left", "bottom"):
                plot.getAxis(side).setStyle(tickFont=ticks, tickTextOffset=4)
                plot.getAxis(side).enableAutoSIPrefix(False)
            plot.getAxis("left").setWidth(52)
            plot.setToolTip(tip)
            for name, text, color, style in series:
                pen = pg.mkPen(color, width=1.6, style=style or Qt.SolidLine)
                self.curves[name] = plot.plot([], [], pen=pen)
            if key == "rails":
                for low, high in [w for *_, w in board.CHANNELS if w]:
                    for value in (low, high):
                        line = pg.InfiniteLine(value, angle=0, pen=pg.mkPen(RED, width=1, style=Qt.DotLine))
                        plot.addItem(line, ignoreBounds=True)
            self.plots[key] = plot
        layout.addWidget(PlotGrid(list(self.plots.values())), 1)
        return frame

    def apply_theme(self, colors):
        """Apply theme palette to all 6 telemetry plots and force an immediate repaint."""
        self.colors = c = colors
        self.history_gauge.track = pg.mkColor(c["track"])
        for key, plot in self.plots.items():
            title, unit, _, series = PLOTS[key]
            plot.setBackground(c["plot"])
            plot.setStyleSheet(f"border: 1px solid {c['border']}; border-radius: 6px;")
            plot.showGrid(x=True, y=True, alpha=c["grid"])
            keys = "&nbsp;&nbsp;".join(f"<span style='color:{color}; font-size:8pt'>{'- -' if style else '—'} {text}</span>"
                                       for _, text, color, style in series)
            plot.setTitle(f"<b>{title}</b><br>{keys}", color=c["text"], size="10pt")
            plot.getPlotItem().titleLabel.setMinimumWidth(0)
            style = {"color": c["text"], "font-size": "9pt"}
            plot.setLabel("bottom", "Time (s)", **style)
            plot.setLabel("left", unit, **style)
            for side in ("left", "bottom"):
                plot.getAxis(side).setPen(pg.mkPen(c["text"], width=1))
                plot.getAxis(side).setTextPen(c["text"])
        self.paint()
        self.draw(force=True)

    # =========================================================================
    # 2. Serial/simulator link lifecycle and board commands
    # =========================================================================

    def scan(self):
        """Refresh the serial port dropdown (keeping the current selection if still present)."""
        current = self.port.currentData()
        self.port.clear()
        for device, text in board.ports():
            self.port.addItem(f"{device}  {text.replace(f'({device})', '').strip()}", device)
        self.port.addItem("Simulated board", board.SIMULATOR)
        index = self.port.findData(current)
        self.port.setCurrentIndex(max(index, 0))

    def toggle_link(self):
        """Connect to the selected port or close the active connection."""
        if self.link is None:
            self.open_link(self.port.currentData())
        else:
            self.close_link("Disconnected.")

    def open_link(self, port):
        """Start a BoardLink worker thread for `port` and wire its Qt signals."""
        self.reset_stats()
        self.mains_wanted = True
        self.mains_tries = 0
        self.link = board.BoardLink(port)
        self.link.status.connect(self.on_status)
        self.link.reply.connect(self.on_reply)
        self.link.tr.connect(self.on_tr)
        self.link.rails.connect(self.on_rails)
        self.link.detect.connect(self.on_detect)
        self.link.conditions.connect(self.on_conditions)
        self.link.failed.connect(self.on_failed)
        self.link.scene = self.scene()
        self.link.start()
        self.port.setEnabled(False)
        self.link_note.setText(f"Listening on {self.port.currentText().strip()}..." if port != board.SIMULATOR
                               else "Simulated board: follows the console's simulated shots.")
        self.log(f"Safety board: connecting to {port}.")
        self.paint()

    def close_link(self, why):
        """Request amplifier mains open, stop the worker thread, and restore UI state."""
        link, self.link = self.link, None
        if link is not None:
            if self.last is not None and self.last["inputs"] & board.I_PA_REQ:
                try:   # best effort: the firmware also opens the mains when the link is lost while a shot is configured
                    link.send(board.PA_POWER, b"\x00")
                    self.log("Safety board: amplifier mains opened (PA_POWER 0).")
                except Exception:
                    pass
            self.mains_wanted = False
            link.requestInterruption()
            link.wait(1000)
            self.log(f"Safety board: {why}")
        self.port.setEnabled(True)
        self.link_note.setText(why)
        self.last = None
        self.rails_info = None
        self.detect_info = None
        self.cond_info = None
        self.paint()

    def open_flash_dialog(self):
        """Open the modal STM32F401RE firmware build & flash dialog."""
        dialog = FirmwareFlashDialog(self, self.colors, self.log, parent=self)
        dialog.exec()

    def reset_stats(self):
        """Clear arrival rate, TR buffer, seen faults, diagnostics, and last status snapshot."""
        self.arrivals = []
        self.tr_events = []
        self.seen = 0
        self.last = None
        self.rails_info = None
        self.detect_info = None
        self.cond_info = None

    def command(self, kind):
        """Send one operator command (`CLEAR`, etc.) to the connected safety board."""
        if self.link is None:
            self.link_note.setText("Connect the board first.")
            return
        if not self.link.send(kind):
            self.link_note.setText(f"{board.COMMANDS[kind]} not sent: port not open.")
            return
        self.log(f"Safety board: {board.COMMANDS[kind]} sent.")

    def emergency(self):
        """Immediate firmware STOP: works on any firmware, Out and CONFIG_VALID low so CLEAR_N falls."""
        return self.urge(board.STOP)

    def latch(self):
        """ESTOP: latches the STOP fault, the board stays in FAULT until CLEAR."""
        return self.urge(board.ESTOP)

    def urge(self, kind):
        """Send an urgent idempotent stop command and arm retries until acknowledged."""
        if self.link is None:
            self.link_note.setText(f"{board.COMMANDS[kind]}: board not connected, nothing sent.")
            return False
        self.stop_check = None
        self.pending[kind] = [time.monotonic(), 1]
        self.link.send(kind)
        return True

    def watch_stop(self):
        """STOP and ESTOP are idempotent, so they are resent every tick until answered."""
        for kind, entry in list(self.pending.items()):
            if entry[1] < 5:
                entry[1] += 1
                if self.link is not None:
                    self.link.send(kind)
                continue
            del self.pending[kind]
            name = board.COMMANDS[kind]
            self.link_note.setText(f"{name} NOT acknowledged by the board.")
            self.log(f"EMERGENCY {name} NOT ACKNOWLEDGED after 5 tries: use the physical stop and check the link.")

    def check_stop(self, status):
        """Confirm from the first post-stop telemetry frame that GATE_OUT is low and state is safe."""
        if self.stop_check is None or status["received"] <= self.stop_check[0]:
            return
        latched = self.stop_check[1]
        self.stop_check = None
        state = board.state_name(status["state"])
        stopped = not status["configured"] and state in ("BOOT", "SAFE", "FAULT") and not status["inputs"] & 16
        if stopped and (not latched or (state == "FAULT" and status["faults"] & board.F_STOP)):
            extra = ", STOP fault latched" if latched else ""
            self.log(f"Safety board telemetry confirms the stop: {state}, not configured, GATE_OUT low{extra}.")
        else:
            self.log(f"WARNING: telemetry after the emergency stop shows {state}, configured={status['configured']}, "
                     f"faults=0x{status['faults']:05x}, inputs=0x{status['inputs']:02x}.")

    def on_stop_reply(self, reply):
        """Log latency and confirmation status when the board acknowledges STOP or ESTOP."""
        kind = reply["command"]
        delay = (time.monotonic() - self.pending.pop(kind)[0]) * 1000
        state = board.state_name(reply["state"])
        if kind == board.STOP:
            text = f"Emergency stop: STOP acknowledged in {delay:.0f} ms, state {state}."
            self.link_note.setText(text)
            self.log(f"{text} Out and CONFIG_VALID are low: CLEAR_N clears ARMED, the gate is blanked.")
            if board.ESTOP not in self.pending:
                self.stop_check = (time.monotonic(), False)
            return
        self.stop_check = (time.monotonic(), reply["ok"])
        if reply["ok"]:
            text = f"Emergency stop latched in {delay:.0f} ms: FAULT until Clear faults."
            self.log(f"{text} The external watchdog is no longer serviced while the fault lasts.")
        else:
            text = "ESTOP refused: this firmware does not latch the stop, reflash the board."
            self.log(f"Emergency stop: {text} The STOP itself was applied.")
        self.link_note.setText(text)

    def arm_block(self):
        """Arming refused while a connected, live board reports FAULT."""
        s = self.last
        if self.link is None or s is None or time.monotonic() - s["received"] > 0.5 or s["state"] != 6:
            return ""
        return f"Safety board in FAULT ({', '.join(board.fault_names(s['faults']))}): Clear faults in its tab first."

    def trigger_ready(self):
        """Empty if the board can deliver MRI TR edges; otherwise why Start with trigger is refused."""
        if self.link is None:
            return "Safety board not connected: open the Safety board tab, connect the Nucleo, then try again."
        s = self.last
        if s is None or time.monotonic() - s["received"] > 0.5:
            return "No live telemetry from the safety board: wait for frames, or reconnect the Nucleo."
        return ""

    # =========================================================================
    # 3. Incoming telemetry handlers, CSV recording, and history controls
    # =========================================================================

    def last_tr_index(self):
        """Return the index of the latest MRI TR edge received, or -1 if none yet."""
        return self.tr_events[-1]["index"] if self.tr_events else -1

    def on_tr(self, tr):
        """Buffer an incoming MRI TR trigger edge and forward it to `trigger_sink`."""
        self.tr_events.append(tr)
        del self.tr_events[:-1000]
        if self.trigger_sink is not None:
            self.trigger_sink(tr)

    def on_rails(self, info):
        """Store the latest MCU-measured rail telemetry (MSG_RAILS, 1 Hz)."""
        self.rails_info = info

    def on_detect(self, info):
        """Store the latest RF detection threshold readout (MSG_DETECT, 1 Hz)."""
        self.detect_info = info

    def on_conditions(self, info):
        """Store the latest hardware CLEAR_N interlock mask (MSG_CONDITIONS)."""
        self.cond_info = info

    def on_reply(self, reply):
        """Handle ACK/ERROR replies from the safety board."""
        name = board.COMMANDS.get(reply["command"], str(reply["command"]))
        if reply["command"] == board.HEARTBEAT:
            return
        if reply["command"] == board.CLEAR and reply["ok"]:   # the operator cleared a fault: the mains close again
            self.mains_wanted = True
            self.mains_tries = 0
        if reply["command"] in (board.STOP, board.ESTOP):
            if reply["command"] in self.pending:
                self.on_stop_reply(reply)
            return
        verdict = "accepted" if reply["ok"] else "refused"
        state = board.state_name(reply["state"])
        text = f"{name} {verdict}, state {state}, faults 0x{reply['faults']:05x}."
        if name == "SESSION" and not reply["ok"]:
            text += " Monitoring works, CLEAR will be refused."
        self.link_note.setText(text)
        self.log("Safety board: " + text)

    def on_failed(self, message):
        """Close the link cleanly and surface the serial error message."""
        self.close_link(f"Link lost: {message}")
        self.link_note.setText(f"Link lost: {message}")

    def on_status(self, status):
        """Ingest one 10 Hz telemetry frame, update min/max and plot buffers, and log CSV rows."""
        previous = self.last
        self.last = status
        self.arrivals.append(status["received"])
        self.seen |= status["faults"]
        if previous is None:
            self.log(f"Safety board: telemetry received, state {board.state_name(status['state'])}.")
        else:
            self.watch_changes(previous, status)
        self.check_stop(status)
        self.manage_mains(status)
        if self.status_sink is not None:
            self.status_sink(status)
        valid = status["profile_usable"] != 0
        nan = math.nan
        values = [*(status["rms_w"] if valid else (nan, nan)), *(status["mean_w"] if valid else (nan, nan)),
                  *status["peak_w"], *(board.channel_value(i, code) for i, code in enumerate(status["codes"])),
                  status["adc_age_us"] / 1000, status["monitor_age_us"] / 1000]
        for index in range(8):
            value = values[COL[f"ch{index}"]]
            low, high = self.extremes[index]
            self.extremes[index] = [min(low, value), max(high, value)]
        self.times.append(status["received"])
        self.rows.append(values)
        if len(self.times) > KEEP:
            del self.times[:len(self.times) - KEEP]
            del self.rows[:len(self.rows) - KEEP]
        if self.writer is not None:
            self.writer.writerow([f"{time.time():.3f}", status["time_us"], board.state_name(status["state"]),
                                  f"0x{status['faults']:05x}", status["inputs"], status["ranges"],
                                  status["profile_usable"], int(status["configured"]), status["history_ms"],
                                  *status["codes"], *(f"{v:.6g}" for v in values)])

    def manage_mains(self, status):
        """Closes the amplifier mains (PA_POWER 1) once per connection and after each CLEAR, only on a healthy board."""
        link = self.link
        if link is None or status["sid"] != link.session:
            return
        if status["inputs"] & board.I_PA_REQ:
            self.mains_wanted = False
            self.mains_tries = 0
            return
        if not self.mains_wanted or status["faults"] or board.state_name(status["state"]) not in ("BOOT", "SAFE"):
            return
        now = time.monotonic()
        if now - self.mains_last < 1.0:
            return
        if self.mains_tries >= 5:
            self.mains_wanted = False
            self.log("Safety board: PA_POWER refused 5 times, the amplifier mains stay open.")
            return
        self.mains_last = now
        self.mains_tries += 1
        if self.mains_tries == 1:
            self.log("Safety board: closing the amplifier mains (PA_POWER 1); START is accepted 2 s later.")
        link.send(board.PA_POWER, b"\x01")

    def watch_changes(self, old, new):
        """Log state transitions, newly raised/cleared faults, mains drops, and MCU resets."""
        if old["inputs"] & board.I_PA_REQ and not new["inputs"] & board.I_PA_REQ and self.link is not None:
            self.log("Safety board: amplifier mains opened by the board (fault, stop or link loss); Clear faults closes them again.")
        if old["state"] != new["state"]:
            self.log(f"Safety board: {board.state_name(old['state'])} -> {board.state_name(new['state'])}.")
        raised = new["faults"] & ~old["faults"]
        if raised:
            self.log("Safety board fault: " + ", ".join(board.fault_names(raised)) + ".")
        if old["faults"] and not new["faults"]:
            self.log("Safety board: faults cleared.")
        if ((new["time_us"] - old["time_us"]) & 0xFFFFFFFF) > 60_000_000:
            self.log("Safety board: MCU clock jumped, the board probably reset.")

    def on_window(self, index):
        """Switch the telemetry plot x-axis window (10 s, 1 min, or 5 min)."""
        self.window = list(WINDOWS.values())[index]
        self.draw(force=True)

    def toggle_pause(self):
        """Freeze or resume telemetry plot redraws while continuing background capture."""
        self.paused = self.pause_button.isChecked()
        self.pause_button.setText("Resume" if self.paused else "Pause")
        self.draw(force=True)

    def toggle_record(self):
        """Start or stop writing incoming telemetry frames to a timestamped CSV in reports/."""
        if self.record is None:
            folder = safety.ROOT / "reports"
            folder.mkdir(exist_ok=True)
            path = folder / f"board_{datetime.now():%Y%m%d_%H%M%S}.csv"
            self.record = open(path, "w", newline="", encoding="utf-8")
            self.writer = csv.writer(self.record)
            self.writer.writerow(["pc_time_s", "mcu_time_us", "state", "faults", "inputs", "ranges", "profile_usable",
                                  "configured", "history_ms", *(f"code_ch{i}" for i in range(8)),
                                  "rms_j1_w", "rms_j2_w", "mean_short_w", "mean_10s_w", "ceiling_j1_w",
                                  "ceiling_j2_w", *(f"{c[1].replace(' ', '_').lower()}_v" for c in board.CHANNELS),
                                  "adc_age_ms", "mcp_age_ms"])
            self.log(f"Safety board: recording to {path}")
        else:
            self.stop_record()
        self.record_button.setChecked(self.record is not None)
        self.record_button.setText("Stop recording" if self.record else "Record CSV")

    def stop_record(self):
        """Flush and close any open telemetry CSV file."""
        if self.record is not None:
            self.log(f"Safety board: recording saved to {self.record.name}")
            self.record.close()
        self.record = None
        self.writer = None

    def clear_history(self):
        """Reset plotted telemetry buffers, historical fault lamps, and channel min/max bounds."""
        self.times = []
        self.rows = []
        self.seen = self.last["faults"] if self.last else 0
        self.extremes = [[math.inf, -math.inf] for _ in range(8)]
        self.draw(force=True)
        self.paint()

    # =========================================================================
    # 4. Live UI painting and plot updates
    # =========================================================================

    def on_tick(self):
        """10 Hz UI update: retry pending stops, send UI-thread heartbeat if configured, and refresh widgets."""
        self.watch_stop()
        if self.link is not None:
            self.link.scene = self.scene()
            # Keep the firmware host lease alive strictly from the main UI thread when configured.
            if (
                self.last is not None
                and self.last["configured"]
                and self.last["sid"] == self.link.session
            ):
                self.link.send(board.HEARTBEAT)
        if self.isVisible() and self.colors:
            self.paint()
            self.draw()

    def draw(self, force=False):
        """Slice buffered telemetry to the active window and update all 6 plot curves."""
        if not self.colors or (self.paused and not force) or not self.isVisible():
            return
        now = time.monotonic() if not self.paused or not self.times else self.times[-1]
        if self.times:
            x = np.asarray(self.times) - now
            keep = x >= -self.window - 1
            x = x[keep]
            data = np.asarray(self.rows)[keep]
        else:
            x = np.zeros(0)
            data = np.zeros((0, len(COLUMNS)))
        for name, curve in self.curves.items():
            curve.setData(x, data[:, COL[name]] if len(x) else [], connect="finite")
        for plot in self.plots.values():
            plot.setXRange(-self.window, 0, padding=0.01)

    def paint(self):
        """Refresh connection badge, link metrics, board state, faults, channels, and power."""
        if not self.colors:
            return
        c = self.colors
        tones = {"ok": c["ok"], "bad": RED, "warn": AMBER, "idle": c["track"]}
        status = self.last
        now = time.monotonic()
        self.arrivals = [t for t in self.arrivals if now - t < 2]
        live = status is not None and now - status["received"] < 0.5
        self.connect_button.setText("Disconnect" if self.link else "Connect")
        self.connect_button.setProperty("role", "ghost" if self.link else "")
        repolish(self.connect_button)
        self.clear_button.setEnabled(self.link is not None)
        if self.link is None:
            name, tone = "OFFLINE", "info"
        elif status is None:
            name, tone = "WAITING", "warn"
        elif not live:
            name, tone = "NO TELEMETRY", "bad"
        else:
            name = board.state_name(status["state"])
            tone = board.STATE_TONES.get(name, "warn")
        self.state_badge.setText(name)
        self.state_badge.setToolTip(board.STATE_TIPS.get(name, ""))
        self.state_badge.setStyleSheet(f"background: {c[tone + '_bg']}; color: {c[tone + '_fg']}; border-radius: 8px; "
                                       f"border: 1px solid {tint(c[tone + '_fg'], 0.4)}")
        link = self.link
        self.link_values["rate"].setText(f"{len(self.arrivals) / 2:.1f} Hz" if link else "-")
        self.link_values["age"].setText(f"{(now - status['received']) * 1000:.0f} ms" if status else "-")
        self.link_values["frames"].setText(str(link.frames) if link else "-")
        self.link_values["crc"].setText(str(link.decoder.errors) if link else "-")
        self.link_values["lost"].setText(str(link.lost) if link else "-")
        mine = link is not None and status is not None and status["sid"] == link.session
        self.link_values["session"].setText(f"0x{status['sid']:08x}{' (ours)' if mine else ''}" if status else "-")
        last = self.tr_events[-1] if self.tr_events else None
        self.link_values["tr"].setText("-" if not link else "none" if last is None else
                                       f"{last['index']} ({last['interval_us'] / 1000:.1f} ms)" if last["interval_us"] else f"{last['index']}")
        inputs = status["inputs"] if status else 0
        self.link_values["mains"].setText("-" if not link or status is None else "closed" if inputs & board.I_PA_READY else
                                          "closing..." if inputs & board.I_PA_REQ else "open")
        for key in ("rate", "age"):
            self.link_values[key].setStyleSheet(f"color: {RED}; font-weight: bold" if link and not live else "")
        self.paint_board(status, tones)
        self.paint_diagnostics(tones)
        self.paint_faults(status, tones)
        self.paint_channels(status, tones)
        self.paint_power(status)

    def paint_board(self, s, tones):
        """Update MCU clock, profile metadata, data ages, dose gauge, inputs, and ranges."""
        v = self.board_values
        if s is None:
            for value in v.values():
                value.setText("-")
            self.history_value.setText("-")
            self.history_gauge.set_value(0, tones["idle"])
            for light in self.input_lamps:
                light.setStyleSheet(f"background: {tones['idle']}; border-radius: 5px")
            for value in self.range_values.values():
                value.setText("-")
            return
        flags = s["profile_flags"]
        v["clock"].setText(f"{s['time_us'] / 1e6:.3f} s")
        v["profile"].setText(f"0x{s['profile_id']:08x}")
        kind = "qualified" if flags & 1 else "bench, synthetic" if flags & 2 else "none"
        v["kind"].setText(kind)
        v["kind"].setStyleSheet(f"color: {tones['ok'] if flags & 1 else AMBER}; font-weight: bold")
        v["usable"].setText("valid" if s["profile_usable"] else "profile rejected")
        v["usable"].setStyleSheet("" if s["profile_usable"] else f"color: {RED}; font-weight: bold")
        v["configured"].setText("yes" if s["configured"] else "no")
        v["digest"].setText(f"0x{s['config_digest']:08x}" if s["config_digest"] else "-")
        for key, field, limit in (("adc_age", "adc_age_us", 1500), ("mon_age", "monitor_age_us", 30000)):
            age = s[field]
            v[key].setText(f"{age} µs")
            v[key].setStyleSheet(f"color: {RED}; font-weight: bold" if age > limit else "")
        ratio = s["history_ms"] / board.HISTORY_MS
        self.history_value.setText(f"{s['history_ms'] / 1000:.1f} / 10 s")
        self.history_gauge.set_value(ratio, tones["ok"] if ratio >= 1 else AMBER)
        for bit, light in enumerate(self.input_lamps):
            on = s["inputs"] >> bit & 1
            color = tones["idle"]
            if on:
                color = RED if board.INPUTS[bit][0] == "OV" else tones["ok"]
            light.setStyleSheet(f"background: {color}; border-radius: 5px")
        for index, key in enumerate(("j1", "j2")):
            wanted = s["ranges"] >> index & 1
            actual = s["inputs"] >> (5 + index) & 1
            text = f"{'sensitive' if wanted else 'normal'} / {'sensitive' if actual else 'normal'}"
            self.range_values[key].setText(text)
            self.range_values[key].setStyleSheet(f"color: {AMBER}; font-weight: bold" if wanted != actual else "")

    def paint_diagnostics(self, tones):
        """Refresh MCU rail voltages (MSG_RAILS), V_DET_HI threshold (MSG_DETECT), and CLEAR_N lamps."""
        v = self.diag_values
        rails = self.rails_info
        if rails is None:
            for key in ("v12", "v6v5", "v5", "v3v3", "vdda"):
                v[key].setText("-")
                v[key].setStyleSheet("")
        else:
            bad = rails["bad_mask"]
            mapping = (
                ("v12", "v12_mv", 0, None),
                ("v6v5", "v6v5_mv", 1, None),
                ("v5", "v5_mv", 2, 5),
                ("v3v3", "v3v3_mv", 3, 6),
                ("vdda", "nucleo_vdda_mv", 4, None),
            )
            for key, field, fault_bit, xcheck_bit in mapping:
                v[key].setText(f"{rails[field] / 1000:.3f} V")
                if bad >> fault_bit & 1:
                    v[key].setStyleSheet(f"color: {RED}; font-weight: bold")
                elif xcheck_bit is not None and (bad >> xcheck_bit & 1):
                    v[key].setStyleSheet(f"color: {AMBER}; font-weight: bold")
                else:
                    v[key].setStyleSheet("")

        det = self.detect_info
        if det is None:
            v["vdet"].setText("-")
        else:
            v["vdet"].setText(f"{det['v_det_hi_mv']} mV (±{det['half_window_mv']} mV)")

        cond = self.cond_info
        for bit, light in enumerate(self.cond_lamps):
            if cond is None:
                color = tones["idle"]
            elif cond["ok_mask"] >> bit & 1:
                color = tones["ok"]
            else:
                color = RED if bit < 8 else AMBER
            light.setStyleSheet(f"background: {color}; border-radius: 5px")

    def paint_faults(self, s, tones):
        """Color each of the 24 fault lamps (red = latched, amber = seen earlier, grey = clean)."""
        active = s["faults"] if s else 0
        for bit, (light, text) in enumerate(self.fault_lamps):
            color = RED if active >> bit & 1 else AMBER if self.seen >> bit & 1 else tones["idle"]
            light.setStyleSheet(f"background: {color}; border-radius: 5px")
            text.setStyleSheet(f"color: {RED}; font-weight: bold" if active >> bit & 1 else "")
        if s is None:
            self.fault_note.setText("")
        elif active:
            self.fault_note.setText(f"Latched: 0x{active:06x} ({', '.join(board.fault_names(active))}).")
        else:
            seen = board.fault_names(self.seen)
            self.fault_note.setText("No fault latched." + (f" Seen earlier: {', '.join(seen)}." if seen else ""))

    def paint_channels(self, s, tones):
        """Refresh the 8 MCP3208 channel rows with raw codes, voltages, extremes, and rail verdicts."""
        for index, cells in enumerate(self.channel_cells):
            window = board.CHANNELS[index][4]
            if s is None:
                for cell in cells[2:]:
                    cell.setText("-" if cell is not cells[7] else "")
                continue
            code = s["codes"][index]
            value = board.channel_value(index, code)
            low, high = self.extremes[index]
            cells[2].setText(str(code))
            cells[3].setText(f"{board.volts(code):.4f} V")
            cells[4].setText(f"{value:.4f} V")
            cells[5].setText(f"{low:.3f}" if math.isfinite(low) else "-")
            cells[6].setText(f"{high:.3f}" if math.isfinite(high) else "-")
            if code >= 4090:
                verdict, color = "saturated", RED
            elif window and not window[0] <= value <= window[1]:
                verdict, color = "out of window", RED
            elif window:
                verdict, color = "ok", tones["ok"]
            else:
                verdict, color = "", tones["idle"]
            cells[7].setText(verdict)
            cells[7].setStyleSheet(f"color: {color}; font-weight: bold")

    def paint_power(self, s):
        """Update forward/reflected RMS, short/10 s means, ceilings, and mismatch ratio."""
        v = self.power_values
        if s is None:
            for value in v.values():
                value.setText("-")
            return
        valid = s["profile_usable"] != 0
        for index in range(2):
            v[f"rms{index}"].setText(watts(s["rms_w"][index]) if valid else "n/a")
            v[f"mean{index}"].setText(watts(s["mean_w"][index]) if valid else "n/a")
            v[f"peak{index}"].setText(watts(s["peak_w"][index]) if s["configured"] else "not configured")
        forward, reflected = s["rms_w"]
        rf = s["inputs"] & 4 and valid and forward > 0.1
        v["ratio"].setText(f"{100 * reflected / forward:.1f} %" if rf else "-")

    def shutdown(self):
        """Stop the 10 Hz timer, disconnect the board cleanly, and close any CSV recording."""
        self.clock.stop()
        self.close_link("Console closed.")
        self.stop_record()

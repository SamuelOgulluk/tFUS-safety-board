"""Calibration tab: guided bench calibrations of the safety board, recorded in safety/calibrations.json.

Structure of this file:
1. `CalibrationPanel` — read-only bench calibration workflow organized into:
   - Layout construction (step list + scrollable procedure/form/result pane)
   - Live telemetry averaging and value capture
   - Step selection and point-table editing
   - Evaluation, persistence, and firmware profile candidate export
"""

import collections
import statistics

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDoubleSpinBox, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLabel,
    QListWidget, QListWidgetItem, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

import board
import calibration as cal
from widgets import card, font, label

MARK = {"pass": "✓", "fail": "✗", "todo": "○"}
HELD = 10   # telemetry frames averaged by a capture (1 s)


class CalibrationPanel(QWidget):
    """Never configures nor starts the board: it reads telemetry, takes captures and keeps the records."""

    def __init__(self, store, get_status, get_profile_id, log):
        """Initialize the calibration UI, 4 Hz live-readings timer, and select the first step."""
        super().__init__()
        self.setObjectName("page")
        self.store = store
        self.get_status = get_status
        self.get_profile_id = get_profile_id
        self.log = log
        self.live = collections.deque(maxlen=HELD)
        self.step = cal.STEPS[0]
        self.edits = {}
        self.points = []
        self.pending = None
        self.loading = False
        row = QHBoxLayout(self)
        row.setContentsMargins(10, 10, 10, 10)
        row.setSpacing(10)
        row.addWidget(self.build_list())
        row.addWidget(self.build_work(), 1)
        self.clock = QTimer(self, interval=250, timeout=self.paint_live)
        self.clock.start()
        self.refresh_list()
        self.steps.setCurrentRow(0)

    # =========================================================================
    # 1. Layout construction
    # =========================================================================

    def build_list(self):
        """Build the left sidebar showing step statuses and the firmware profile export button."""
        frame = card("indigo")
        frame.setFixedWidth(300)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)
        layout.addWidget(label("Calibrations", "section", tip="Bench procedures; each saved step is written to the calibration file."))
        self.file_note = label("", "muted")
        self.file_note.setWordWrap(True)
        layout.addWidget(self.file_note)
        self.steps = QListWidget()
        self.steps.setMinimumHeight(260)
        self.steps.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.steps.setTextElideMode(Qt.ElideRight)
        for spec in cal.STEPS:
            self.steps.addItem(QListWidgetItem(spec["title"]))
        self.steps.currentRowChanged.connect(self.select)
        layout.addWidget(self.steps, 1)
        export = QPushButton("Export firmware profile candidate", clicked=self.export)
        export.setProperty("role", "ghost")
        export.setToolTip("Writes the saved RMS and fast comparator fits into an unqualified profile file for the firmware build.\nThe firmware rejects it for human use.")
        layout.addWidget(export)
        return frame

    def build_work(self):
        """Build the scrollable right workspace with guide, live telemetry, inputs, table, and result."""
        inner = QWidget()
        inner.setObjectName("page")
        column = QVBoxLayout(inner)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(10)
        head = card("blue")
        hl = QVBoxLayout(head)
        hl.setContentsMargins(16, 12, 16, 12)
        self.title = label("", bold=True, size=13)
        self.goal = label("", "muted")
        self.goal.setWordWrap(True)
        self.badge = label("", bold=True)
        hl.addWidget(self.title)
        hl.addWidget(self.goal)
        hl.addWidget(self.badge)
        column.addWidget(head)

        self.guide_card = card("teal")
        gl = QVBoxLayout(self.guide_card)
        gl.setContentsMargins(16, 12, 16, 12)
        gl.addWidget(label("Procedure", "section"))
        self.guide = label("")
        self.guide.setWordWrap(True)
        self.guide.setTextFormat(Qt.RichText)
        gl.addWidget(self.guide)
        self.rf_note = label("RF is involved: dummy load only, at the power the procedure states, never the transducer.", "muted")
        self.rf_note.setWordWrap(True)
        gl.addWidget(self.rf_note)
        column.addWidget(self.guide_card)

        live = card("cyan")
        ll = QVBoxLayout(live)
        ll.setContentsMargins(16, 12, 16, 12)
        ll.addWidget(label("Live readings", "section", tip="From the telemetry of the connected board (or the simulator). A capture averages the last second."))
        self.live_label = label("")
        self.live_label.setFont(font(9, mono=True))
        ll.addWidget(self.live_label)
        column.addWidget(live)

        self.form_card = card("amber")
        self.form = QGridLayout(self.form_card)
        self.form.setContentsMargins(16, 12, 16, 12)
        self.form.setHorizontalSpacing(10)
        self.form.setVerticalSpacing(6)
        column.addWidget(self.form_card)

        self.table = QTableWidget(0, 0)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setMinimumHeight(150)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        column.addWidget(self.table)
        self.point_buttons = QWidget()
        pb = QHBoxLayout(self.point_buttons)
        pb.setContentsMargins(0, 0, 0, 0)
        for text, slot in (("Add point", self.add_point), ("Remove selected", self.remove_point)):
            button = QPushButton(text, clicked=slot)
            button.setProperty("role", "ghost")
            pb.addWidget(button)
        pb.addStretch(1)
        column.addWidget(self.point_buttons)

        res = card("indigo")
        rl = QVBoxLayout(res)
        rl.setContentsMargins(16, 12, 16, 12)
        rl.addWidget(label("Result", "section"))
        self.result = label("Not computed.")
        self.result.setWordWrap(True)
        rl.addWidget(self.result)
        self.note = QPlainTextEdit()
        self.note.setPlaceholderText("Note (instrument, serial numbers, conditions)")
        self.note.setFixedHeight(54)
        rl.addWidget(self.note)
        actions = QHBoxLayout()
        self.compute_button = QPushButton("Compute", clicked=self.compute)
        self.save_button = QPushButton("Save step", clicked=self.save)
        self.save_button.setProperty("role", "go")
        self.clear_button = QPushButton("Clear record", clicked=self.clear)
        self.clear_button.setProperty("role", "ghost")
        for button in (self.compute_button, self.save_button, self.clear_button):
            actions.addWidget(button)
        actions.addStretch(1)
        rl.addLayout(actions)
        column.addWidget(res)
        column.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidget(inner)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        return scroll

    # =========================================================================
    # 2. Live telemetry averaging and capture
    # =========================================================================

    def feed(self, status):
        """Append one decoded telemetry frame from the board panel into the 1 s rolling buffer."""
        self.live.append(cal.live_values(status))
        self.last_state = board.state_name(status["state"])

    def mean(self, key):
        """Return `(mean, pstdev)` of live quantity `key` across recent frames, or `(None, 0)`."""
        values = [f[key] for f in self.live]
        if len(values) < 3:
            return None, 0.0
        return statistics.fmean(values), statistics.pstdev(values)

    def paint_live(self):
        """Refresh the monospace live telemetry readout including calibrated power if fitted."""
        if not self.live:
            self.live_label.setText("No telemetry: connect the board (or the simulator) in the Safety board tab.")
            return
        rows = []
        for key, text in cal.LIVE.items():
            value, spread = self.mean(key)
            if value is not None:
                rows.append(f"{text:<46}{value:>9.3f}  (sd {spread:.3f})")
        for channel in (1, 2):
            value, _ = self.mean(f"ch{channel - 1}_mv")
            power = self.store.calibrated_power(channel, value) if value is not None else None
            if power is not None:
                rows.append(f"{'Calibrated power J%d (saved RMS fit), W' % channel:<46}{power:>9.3f}")
        self.live_label.setText("\n".join(rows))

    def channel(self):
        """Return the selected coupler channel (1 or 2) in the current step form."""
        edit = self.edits.get("channel")
        return int(edit.currentData()) if edit is not None else 1

    def capture(self, key, name):
        """Copy the 1 s averaged live telemetry value `name` into form field `key`."""
        if name == "channel_rms":
            name = f"ch{self.channel() - 1}_mv"
        elif name == "channel_thr":
            name = f"thr{self.channel()}_v"
        value, spread = self.mean(name)
        if value is None:
            QMessageBox.information(self, "Capture", "No telemetry yet: connect the board first.")
            return
        self.edits[key].setValue(value)
        self.log(f"Calibration: captured {name} = {value:.4g} (sd {spread:.2g}).")

    # =========================================================================
    # 3. Step selection and point-table editing
    # =========================================================================

    def refresh_list(self):
        """Update pass/fail/todo glyphs and the file summary note in the left sidebar."""
        for index, spec in enumerate(cal.STEPS):
            self.steps.item(index).setText(f"{MARK[self.store.status(spec['id'])]}  {spec['title']}")
        done, total = self.store.counts()
        text = f"{done} of {total} steps passed.\n{self.store.path.name}"
        if self.store.data.get("updated"):
            text += f"\nLast saved {self.store.data['updated'][:16].replace('T', ' ')}."
        if self.store.error:
            text += f"\n{self.store.error}"
        self.file_note.setText(text)

    def select(self, index):
        """Rebuild the input form, point table, and saved record view for `cal.STEPS[index]`."""
        if index < 0:
            return
        self.step = cal.STEPS[index]
        spec = self.step
        self.loading = True
        self.title.setText(spec["title"])
        self.goal.setText(spec["goal"])
        self.guide.setText("<ol style='margin-left:-20px'>" + "".join(f"<li>{line}</li>" for line in spec["guide"]) + "</ol>")
        self.rf_note.setVisible(spec["needs_rf"])
        while self.form.count():
            item = self.form.takeAt(0)
            if item.widget():
                item.widget().setParent(None)
                item.widget().deleteLater()
        self.edits = {}
        for row, f in enumerate(spec["fields"]):
            self.form.addWidget(label(f["text"], "muted", tip=f["tip"]), row, 0)
            if f["choices"]:
                box = QComboBox()
                for choice in f["choices"]:
                    box.addItem(str(choice), choice)
                box.currentIndexChanged.connect(self.dirty)
            else:
                box = QDoubleSpinBox()
                box.setDecimals(4)
                box.setRange(f["min"], f["max"])
                box.setValue(f["default"])
                box.setButtonSymbols(QDoubleSpinBox.NoButtons)
                box.setGroupSeparatorShown(False)
                box.valueChanged.connect(self.dirty)
            self.edits[f["key"]] = box
            self.form.addWidget(box, row, 1)
            self.form.addWidget(label(f["unit"], "muted"), row, 2)
            if f["live"]:
                button = QPushButton("Capture", clicked=lambda _=False, k=f["key"], n=f["live"]: self.capture(k, n))
                button.setProperty("role", "ghost")
                button.setProperty("scale", "small")
                self.form.addWidget(button, row, 3)
        self.form.setColumnStretch(1, 1)
        points = spec.get("points")
        self.table.setVisible(bool(points))
        self.point_buttons.setVisible(bool(points))
        if points:
            self.table.setColumnCount(len(points))
            self.table.setHorizontalHeaderLabels(points)
        record = self.store.record(spec["id"])
        self.points = [dict(p) for p in record["points"]] if record and points else []
        if record and not points:
            for key, value in record["values"].items():
                if key in self.edits:
                    self.edits[key].setValue(value)
        self.note.setPlainText(record["note"] if record else "")
        self.loading = False
        self.paint_table()
        self.show_record(record)
        self.pending = None

    def show_record(self, record):
        """Display the saved pass/fail badge and summary text for the active step."""
        if not record:
            self.badge.setText("Not done")
            self.result.setText("Not computed.")
            return
        self.badge.setText(f"{'Passed' if record['verdict'] == 'pass' else 'Failed'} on {record['date'][:16].replace('T', ' ')}")
        self.result.setText("Saved record:\n" + "\n".join(record["summary"]))

    def dirty(self, *_):
        """Mark the active step as uncomputed after any field or point edit."""
        if self.loading:
            return
        self.pending = None
        self.result.setText("Inputs changed: press Compute.")

    def current_point(self):
        """Read one point dictionary from the current form fields."""
        point = {}
        for key in self.step["points"]:
            edit = self.edits[key]
            point[key] = float(edit.currentData()) if isinstance(edit, QComboBox) else edit.value()
        return point

    def add_point(self):
        """Append the current form values to the multi-point table."""
        self.points.append(self.current_point())
        self.paint_table()
        self.dirty()

    def remove_point(self):
        """Delete all currently selected rows from the multi-point table."""
        rows = sorted({i.row() for i in self.table.selectedIndexes()}, reverse=True)
        for r in rows:
            del self.points[r]
        self.paint_table()
        self.dirty()

    def paint_table(self):
        """Render `self.points` into the QTableWidget."""
        keys = self.step.get("points") or ()
        self.table.setRowCount(len(self.points))
        for r, point in enumerate(self.points):
            for c, key in enumerate(keys):
                self.table.setItem(r, c, QTableWidgetItem(f"{point[key]:.5g}"))

    # =========================================================================
    # 4. Evaluation, persistence, and firmware profile export
    # =========================================================================

    def values(self):
        """Collect scalar form inputs into a dict (empty for multi-point steps)."""
        if self.step.get("points"):
            return {}
        return {k: (float(e.currentData()) if isinstance(e, QComboBox) else e.value()) for k, e in self.edits.items()}

    def compute(self):
        """Evaluate the current step and display the PASS/FAIL verdict and summary lines."""
        try:
            ok, lines, result = self.step["eval"](self.values(), self.points)
        except (ZeroDivisionError, KeyError, ValueError) as err:
            ok, lines, result = False, [f"Cannot compute: {err}"], {}
        self.pending = (ok, lines, result)
        self.result.setText(("PASS\n" if ok else "FAIL\n") + "\n".join(lines))
        return self.pending

    def save(self):
        """Save the evaluated step record to `calibrations.json` (asking confirmation on FAIL)."""
        if self.pending is None:
            self.compute()
        ok, lines, result = self.pending
        if not ok and QMessageBox.question(self, "Save step", "The result is a fail. Record it anyway?") != QMessageBox.Yes:
            return
        profile = self.get_profile_id()
        try:
            self.store.save_step(self.step["id"], self.values(), self.points if self.step.get("points") else [], ok,
                                 lines, result, profile, self.note.toPlainText().strip())
        except OSError as err:
            QMessageBox.warning(self, "Save step", f"The calibration file could not be written: {err}")
            return
        self.log(f"Calibration '{self.step['title']}' saved ({'pass' if ok else 'fail'}).")
        self.refresh_list()
        self.show_record(self.store.record(self.step["id"]))

    def clear(self):
        """Clear the saved record of the active step after operator confirmation."""
        if not self.store.record(self.step["id"]):
            return
        if QMessageBox.question(self, "Clear record", f"Remove the saved record of '{self.step['title']}'?") != QMessageBox.Yes:
            return
        self.store.clear_step(self.step["id"])
        self.log(f"Calibration '{self.step['title']}' cleared.")
        self.refresh_list()
        self.select(self.steps.currentRow())

    def export(self):
        """Export an unqualified firmware profile candidate JSON from the saved RMS and fast fits."""
        try:
            path = self.store.export_profile()
        except (ValueError, OSError, KeyError) as err:
            QMessageBox.warning(self, "Export", str(err))
            return
        self.log(f"Calibration: profile candidate written to {path.name}.")
        QMessageBox.information(self, "Export", f"Profile candidate written:\n{path}\n\nIt is unqualified; the firmware rejects it for human use.")

    def apply_theme(self, c):
        """Apply list, table, and header styles matching the active palette."""
        self.setStyleSheet(
            f"QListWidget, QTableWidget {{ background: {c['field']}; color: {c['text']}; border: 1px solid {c['border']}; border-radius: 6px; }}"
            f"QListWidget::item {{ padding: 6px; }} QListWidget::item:selected {{ background: {c['primary']}; color: white; }}"
            f"QHeaderView::section {{ background: {c['hover']}; color: {c['text']}; border: none; padding: 4px; }}")

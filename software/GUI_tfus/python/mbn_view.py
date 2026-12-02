"""Neuronavigation (MBN) tab: embeds MATLAB precalc_GUI and reads its target pose summaries."""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QWindow
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QPushButton, QSizePolicy, QVBoxLayout, QWidget

import mbn
from widgets import label


class MbnPanel(QWidget):
    """Hosts the embedded MATLAB MBN window and displays read-only simulation summaries."""

    def __init__(self, log_callback, on_read_callback=None):
        """Initialize the MBN tab, MATLAB bridge, and 1 Hz bridge polling timer."""
        super().__init__()
        self.setObjectName("page")
        self.log = log_callback
        self.on_read = on_read_callback
        self.bridge = mbn.MbnBridge()
        self.result = self.blank_result()
        self.info = None
        self.embedded_window = None
        self.embedded_container = None

        self._build_ui()

        # Periodically check MATLAB bridge status and embed the window once it appears.
        self.clock = QTimer(self, interval=1000, timeout=self.poll)
        self.clock.start()

    @staticmethod
    def blank_result():
        """Return an empty MBN reading used before any folder is loaded."""
        return {"ready": False, "folder": "", "target": "", "pose": 0, "freq_mhz": 0, "intensity": 0}

    def _build_ui(self):
        """Build the embedded window host container and bottom MATLAB control bar."""
        column = QVBoxLayout(self)
        column.setContentsMargins(14, 12, 14, 12)

        # Container where the native MATLAB window will be attached on Windows.
        self.host = QWidget()
        self.host.setObjectName("page")
        host_layout = QVBoxLayout(self.host)
        host_layout.setContentsMargins(0, 0, 0, 0)
        self.placeholder = label(
            "precalc_GUI runs in MATLAB. Click Start MBN: its window is embedded here.",
            "muted",
        )
        self.placeholder.setAlignment(Qt.AlignCenter)
        host_layout.addWidget(self.placeholder)
        column.addWidget(self.host, 1)

        # Bottom control bar for starting/stopping MATLAB and reading target summaries.
        bar = QHBoxLayout()
        self.start_button = QPushButton("Start MBN (MATLAB)", clicked=self.start)
        stop_button = QPushButton("Stop MATLAB", clicked=self.stop)
        stop_button.setProperty("role", "ghost")
        self.target = QComboBox()
        self.target.setFixedWidth(180)
        read_button = QPushButton("Read MBN results", clicked=self.read_results)
        self.status_label = label("MATLAB is not running. Display only, the safety check stays in water.")
        self.status_label.setWordWrap(True)
        self.status_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        for widget in (self.start_button, stop_button, self.target, read_button):
            bar.addWidget(widget)
        bar.addWidget(self.status_label, 1)
        column.addLayout(bar)

    # -----------------------------------------------------------------------
    # MATLAB process lifecycle and window embedding
    # -----------------------------------------------------------------------

    def start(self):
        """Launch MATLAB precalc_GUI through the bridge script."""
        self.status_label.setText(self.bridge.start())

    def stop(self):
        """Stop the MATLAB bridge process and restore the placeholder label."""
        self.bridge.stop()
        self.detach()
        self.status_label.setText("MATLAB stopped.")

    def attach(self):
        """Embed the top-level MATLAB bridge window inside this tab (Windows only)."""
        hwnd = mbn.find_window()
        if not hwnd:
            return
        self.embedded_window = QWindow.fromWinId(hwnd)
        self.embedded_container = QWidget.createWindowContainer(self.embedded_window, self.host)
        self.host.layout().addWidget(self.embedded_container)
        self.placeholder.hide()
        self.log("MBN window embedded.")

    def detach(self):
        """Release any embedded MATLAB window container."""
        if self.embedded_container is not None:
            self.embedded_container.setParent(None)
            self.embedded_container.deleteLater()
        self.embedded_container = None
        self.embedded_window = None
        self.placeholder.show()

    def poll(self):
        """Poll bridge health, attach window if ready, and refresh target dropdown items."""
        if not self.bridge.running():
            if self.embedded_container is not None:
                self.detach()
                self.status_label.setText("MATLAB closed.")
            return
        if self.embedded_container is None:
            self.attach()
        info = self.bridge.status()
        if info is None:
            return
        self.info = info
        labels = [str(name) for name in info["labels"]]
        current = [self.target.itemText(index) for index in range(self.target.count())]
        if labels and labels != current:
            self.target.clear()
            self.target.addItems(labels)
        if info.get("ready"):
            self.status_label.setText(f"Results ready in {info['folder']} at {info['freq_mhz']:.3f} MHz.")
        elif info.get("alive"):
            self.status_label.setText("Waiting for results: " + ", ".join(info["missing"]))

    def read_results(self):
        """Read the selected target's pose and relative intensity (display only)."""
        info = self.info
        self.result = self.blank_result()
        if not info or not info.get("ready"):
            self.status_label.setText("No MBN results to read yet.")
        else:
            hits = [item for item in info["targets"] if item["name"] == self.target.currentText()]
            if not hits:
                self.status_label.setText(f"No map for {self.target.currentText()} in this folder.")
            else:
                target = hits[0]
                self.result = {
                    "ready": True,
                    "folder": info["folder"],
                    "target": target["name"],
                    "pose": target["pose"],
                    "freq_mhz": info["freq_mhz"],
                    "intensity": target["intensity"],
                }
                self.status_label.setText(
                    f"{target['name']}: pose {target['pose']} at {info['freq_mhz']:.3f} MHz, "
                    f"relative intensity {target['intensity']:.3g} (not a calibrated pressure)."
                )
                self.log("MBN read: " + self.status_label.text())
        if self.on_read is not None:
            self.on_read()

    def shutdown(self):
        """Stop polling, shut down MATLAB, and detach any embedded window."""
        self.clock.stop()
        self.bridge.stop()
        self.detach()

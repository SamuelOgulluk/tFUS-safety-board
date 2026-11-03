"""Test tone of the Analog Discovery 3 through the open WaveForms window (mirror of ad3_sine.m)."""

import subprocess
from pathlib import Path

EXE = Path(r"C:\Program Files\Digilent\WaveForms3\WaveForms.exe")
SCRIPTS = Path(__file__).resolve().parent.parent / "interface"


def _running():
    listed = subprocess.run(["tasklist", "/FI", "IMAGENAME eq WaveForms.exe", "/NH"], capture_output=True, text=True).stdout
    return "WaveForms.exe" in listed


def _launch(script):
    subprocess.Popen([str(EXE), "-app", "0", "-script", str(script)], creationflags=subprocess.DETACHED_PROCESS)


def sine(action):
    """Starts or stops the 500 kHz sine of Wavegen 1, returns (message, ok)."""
    if not EXE.is_file():
        return "WaveForms is not installed.", False
    if action == "stop":
        if not _running():
            return "Wavegen 1 is off.", True
        _launch(SCRIPTS / "waveforms_stop.js")
        return "Wavegen 1 stopped. The scope stays open.", True
    _launch(SCRIPTS / "waveforms_test.js")
    return "Sine 500 kHz, 1 V, wavegen 1. Look at the WaveForms scope.", True

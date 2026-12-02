"""Safety board protocol checks: py -B tests/test_board.py"""

import importlib.util
import random
import struct
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))
sys.dont_write_bytecode = True
from PySide6.QtCore import QCoreApplication, Qt
import board

FIRMWARE_CLIENT = ROOT.parent.parent / "firmware" / "stm32f401" / "tools" / "safety_client.py"


def sample_status(rng):
    return {
        "state": rng.randrange(7), "faults": rng.getrandbits(24), "profile_id": rng.getrandbits(32),
        "profile_flags": rng.randrange(4), "profile_usable": rng.randrange(2), "time_us": rng.getrandbits(32),
        "inputs": rng.getrandbits(7), "ranges": rng.randrange(4), "config_digest": rng.getrandbits(32),
        "rms_w": [rng.uniform(0, 100), rng.uniform(0, 10)], "mean_w": [rng.uniform(0, 50), rng.uniform(0, 5)],
        "peak_w": [rng.uniform(0, 100), rng.uniform(0, 30)], "codes": [rng.randrange(4096) for _ in range(8)],
        "adc_age_us": rng.randrange(2000), "monitor_age_us": rng.randrange(40000), "history_ms": rng.randrange(10001),
        "configured": bool(rng.randrange(2)),
    }


def same_floats(a, b):
    return all(struct.pack("<f", x) == struct.pack("<f", y) for x, y in zip(a, b))


def test_frames():
    rng = random.Random(1)
    frames = [(rng.choice([board.MSG_STATUS, board.ACK, board.STOP]), rng.getrandbits(32), rng.getrandbits(32),
               rng.randbytes(rng.randrange(129))) for _ in range(300)]
    stream = bytearray()
    for kind, seq, sid, payload in frames:
        stream += rng.randbytes(rng.randrange(6)).replace(b"\xa5", b"\x00") + board.encode(kind, seq, sid, payload)
    decoder = board.Decoder()
    got = []
    index = 0
    while index < len(stream):
        step = rng.randrange(1, 40)
        got += decoder.feed(bytes(stream[index:index + step]))
        index += step
    assert got == frames
    bad = bytearray(board.encode(board.ACK, 7, 9, b"\x01" * 20))
    bad[-1] ^= 0xFF
    decoder = board.Decoder()
    assert decoder.feed(bytes(bad) + board.encode(board.ACK, 8, 9, b"\x02" * 20)) == [(board.ACK, 8, 9, b"\x02" * 20)]
    assert decoder.errors >= 1
    try:
        board.encode(board.CONFIG, 1, 1, bytes(129))
        raise AssertionError("oversize payload accepted")
    except ValueError:
        pass


def test_status_layout():
    rng = random.Random(2)
    for _ in range(500):
        s = sample_status(rng)
        payload = board.pack_status(s)
        assert len(payload) == 96
        d = board.decode_status(payload)
        for key in ("state", "faults", "profile_id", "profile_flags", "profile_usable", "time_us", "inputs", "ranges",
                    "config_digest", "adc_age_us", "monitor_age_us", "history_ms", "configured"):
            assert d[key] == s[key], key
        assert list(d["codes"]) == s["codes"]
        for key in ("rms_w", "mean_w", "peak_w"):
            assert same_floats(d[key], s[key]), key
        assert struct.unpack_from("<I", payload, 24)[0] == s["time_us"]
        assert struct.unpack_from("<f", payload, 56)[0] == d["peak_w"][0]
        assert struct.unpack_from("<H", payload, 78)[0] == s["codes"][7]
        assert struct.unpack_from("<I", payload, 88)[0] == s["history_ms"]


def test_firmware_client():
    """Same bytes and same decoded values as the firmware's own Python client, which is read, never modified."""
    if not FIRMWARE_CLIENT.exists():
        print("skip: firmware client not found")
        return
    spec = importlib.util.spec_from_file_location("safety_client", FIRMWARE_CLIENT)
    client = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(client)
    rng = random.Random(3)
    assert (client.STATUS, client.STOP, client.CLEAR, client.ESTOP, client.PA_POWER,
            client.MSG_STATUS, client.ACK, client.ERROR, client.MSG_TR,
            client.MSG_RAILS, client.MSG_DETECT, client.MSG_CONDITIONS) == \
           (board.STATUS, board.STOP, board.CLEAR, board.ESTOP, board.PA_POWER,
            board.MSG_STATUS, board.ACK, board.ERROR, board.MSG_TR,
            board.MSG_RAILS, board.MSG_DETECT, board.MSG_CONDITIONS)
    header = (FIRMWARE_CLIENT.parents[1] / "include" / "safety_core.h").read_text()
    for bit, (name, _) in enumerate(board.FAULTS):
        assert f"F_{name}=1u<<{bit}" in header, (bit, name)
    assert board.F_STOP == 1 << 17
    limits = {"limits": {"mi": {"max": 1.9}, "isppa": {"max": 190, "unit": "W/cm2"}, "ispta": {"max": 720, "unit": "mW/cm2"}}}
    cfg_gui = board.config_from_gui({"f0_mhz": 0.65, "duration_s": 30}, limits, profile_id=123,
                                    forward_peak_w=10.0, reflected_peak_w=2.0, short_average_w=1.0, long_average_w=0.5)
    cfg_fw = client.config_from_gui({"f0_mhz": 0.65, "duration_s": 30}, limits, profile_id=123,
                                    forward_peak_w=10.0, reflected_peak_w=2.0, short_average_w=1.0, long_average_w=0.5)
    assert cfg_gui == cfg_fw and len(board.pack_config(cfg_gui)) == 48
    for _ in range(300):
        kind, seq, sid, payload = rng.randrange(256), rng.getrandbits(32), rng.getrandbits(32), rng.randbytes(rng.randrange(129))
        assert client.encode(kind, seq, sid, payload) == board.encode(kind, seq, sid, payload)
        assert client.Decoder().feed(board.encode(kind, seq, sid, payload)) == [(kind, seq, sid, payload)]
    for _ in range(300):
        s = sample_status(rng)
        payload = board.pack_status(s)
        theirs, mine = client.decode_status(payload), board.decode_status(payload)
        for key in ("state", "faults", "profile_id", "profile_flags", "profile_usable", "time_us", "inputs", "ranges",
                    "config_digest", "adc_age_us", "monitor_age_us", "history_ms", "configured"):
            assert theirs[key] == mine[key], key
        assert tuple(theirs["adc_monitor"]) == tuple(mine["codes"])
        assert tuple(theirs["adc_monitor_counts"]) == tuple(name for name in client.ADC_MONITOR_CHANNELS)
        assert same_floats(theirs["peak_limits_w"], mine["peak_w"])
        if s["profile_usable"]:
            assert same_floats(theirs["rms_upper_w"], mine["rms_w"]) and same_floats(theirs["mean_upper_w"], mine["mean_w"])
    print(f"firmware client: {FIRMWARE_CLIENT.name} gives identical frames and statuses")


def test_channels():
    assert board.volts(0) == 0 and board.volts(4096) == 3.0
    assert abs(board.channel_value(6, 3242) - 3242 * 3.0 / 4096 * 2) < 1e-12
    assert board.channel_value(7, 2253) == board.volts(2253) * 2
    assert len(board.CHANNELS) == 8 and len(board.FAULTS) == 24 and len(board.INPUTS) == 7
    assert board.fault_names(1 | 1 << 4 | 1 << 18 | 1 << 22 | 1 << 23) == ["HW_TRIP", "HOST_LOST", "DETECTOR", "RESET", "RF_STUCK"]
    assert board.state_name(6) == "FAULT"


class Link:
    scene = {}


def exchange(sim, kind, sid, seconds=0.3):
    sim.write(board.encode(kind, 1, sid))
    decoder = board.Decoder()
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        for frame in decoder.feed(sim.read(256)):
            if frame[0] in (board.ACK, board.ERROR) and board.decode_reply(frame[3])["command"] == kind:
                return board.decode_reply(frame[3])
    raise AssertionError(f"no reply to {kind}")


def test_simulator():
    link = Link()
    sim = board.SimBoard(link)
    assert exchange(sim, board.SESSION, 42)["ok"]
    assert not exchange(sim, board.CLEAR, 7)["ok"]
    assert not exchange(sim, board.CLEAR, 42)["ok"]
    decoder = board.Decoder()
    statuses = []
    end = time.monotonic() + 0.45
    while time.monotonic() < end:
        statuses += [board.decode_status(f[3]) for f in decoder.feed(sim.read(256)) if f[0] == board.MSG_STATUS]
    assert len(statuses) >= 3 and all(s["state"] == 0 for s in statuses)
    rails = [board.channel_value(6, statuses[-1]["codes"][6]), board.channel_value(7, statuses[-1]["codes"][7])]
    assert 4.75 <= rails[0] <= 5.25 and 3.1 <= rails[1] <= 3.5, rails
    sim.state = 1
    link.scene = {"phase": "ARMED", "drive_w": 25.0, "duty": 0.1}
    sim.step(time.monotonic())
    assert sim.state == 4 and sim.configured
    link.scene = {**link.scene, "phase": "FIRING"}
    sim.step(time.monotonic())
    assert sim.state == 5
    link.scene = {**link.scene, "phase": "CUT"}
    sim.step(time.monotonic())
    assert sim.state == 6 and sim.faults == 1 and not sim.configured
    assert exchange(sim, board.CLEAR, 42)["ok"] and sim.state == 1 and sim.faults == 0
    assert exchange(sim, board.STOP, 999)["ok"]
    for phase in ("STANDBY", "ARMED", "FIRING"):
        link.scene = {**link.scene, "phase": phase}
        sim.step(time.monotonic())
    assert sim.state == 5
    stop = exchange(sim, board.STOP, 12345)
    assert stop["ok"] and stop["state"] == 1 and not sim.configured
    sim.step(time.monotonic())
    sim.step(time.monotonic())
    assert sim.state == 1 and not sim.inputs & 16, "a stale FIRING phase must not restart the shot"
    link.scene = {**link.scene, "phase": "CUT"}
    sim.step(time.monotonic())
    assert sim.state == 1 and sim.faults == 0
    for phase in ("STANDBY", "FIRING"):
        link.scene = {**link.scene, "phase": phase}
        sim.step(time.monotonic())
    assert exchange(sim, board.STOP, 5)["ok"] and exchange(sim, board.ESTOP, 5)["ok"]
    assert sim.state == 6 and sim.faults == board.F_STOP and not sim.configured
    link.scene = {**link.scene, "phase": "ARMED"}
    sim.step(time.monotonic())
    assert sim.state == 6, "a latched emergency stop must survive a new arming attempt"
    link.scene = {**link.scene, "phase": "STANDBY"}
    sim.step(time.monotonic())
    assert exchange(sim, board.CLEAR, 42)["ok"] and sim.state == 1 and sim.faults == 0


def test_link():
    app = QCoreApplication.instance() or QCoreApplication([])
    link = board.BoardLink(board.SIMULATOR)
    statuses, replies, conds = [], [], []
    link.status.connect(statuses.append, Qt.DirectConnection)
    link.reply.connect(replies.append, Qt.DirectConnection)
    link.conditions.connect(conds.append, Qt.DirectConnection)
    link.start()
    time.sleep(0.6)
    link.requestInterruption()
    assert link.wait(1000)
    assert replies and replies[0]["command"] == board.SESSION and replies[0]["ok"]
    assert len(statuses) >= 5 and statuses[-1]["sid"] == link.session
    assert len(conds) >= 5 and conds[-1]["ok"]["pwr5_ok"]
    assert link.lost == 0 and link.decoder.errors == 0
    del app


def test_diagnostics_and_config_roundtrip():
    rails_raw = board.pack_rails(0b100001, 3310, 12050, 6520, 5010, 3300, 123)
    rails = board.decode_rails(rails_raw)
    assert rails["bad_mask"] == 0b100001 and rails["v12_mv"] == 12050 and rails["age_us"] == 123

    det_raw = board.pack_detect(1336, 86, 456)
    det = board.decode_detect(det_raw)
    assert det == {"v_det_hi_mv": 1336, "half_window_mv": 86, "age_us": 456}

    cond_raw = board.pack_conditions(0x3FF, 4, 789)
    cond = board.decode_conditions(cond_raw)
    assert cond["ok_mask"] == 0x3FF and cond["changes"] == 4 and cond["failed"] == []

    # Verify SimBoard accepts a valid 48-byte CONFIG and START with matching digest.
    sim = board.SimBoard(Link())
    assert exchange(sim, board.SESSION, 42)["ok"]
    sim.state = 1
    limits = {"limits": {"mi": {"max": 1.9}, "isppa": {"max": 190, "unit": "W/cm2"}, "ispta": {"max": 720, "unit": "mW/cm2"}}}
    cfg = board.config_from_gui(
        {"f0_mhz": 0.5, "duration_s": 1.0}, limits, profile_id=board.SimBoard.PROFILE_ID,
        forward_peak_w=10.0, reflected_peak_w=2.0, short_average_w=1.0, long_average_w=0.5,
    )
    payload = board.pack_config(cfg)
    sim.write(board.encode(board.CONFIG, 2, 42, payload))
    decoder = board.Decoder()
    reply = None
    for frame in decoder.feed(sim.read(512)):
        if frame[0] in (board.ACK, board.ERROR):
            reply = board.decode_reply(frame[3])
    assert reply and reply["ok"] and sim.state == 4
    sim.write(board.encode(board.START, 3, 42, struct.pack("<I", reply["digest"])))
    start_reply = None
    for frame in decoder.feed(sim.read(512)):
        if frame[0] in (board.ACK, board.ERROR):
            start_reply = board.decode_reply(frame[3])
    assert start_reply and start_reply["ok"] and sim.state == 5


if __name__ == "__main__":
    for test in (
        test_frames, test_status_layout, test_firmware_client, test_channels,
        test_simulator, test_link, test_diagnostics_and_config_roundtrip,
    ):
        test()
        print("ok", test.__name__)

"""Runs the full-board benches one after the other, with automatic retries when LTspice stalls.

    python hardware/tools/run_full_board_campaign_20261130.py [--freq 400] [--scen nominal,overpower]
Writes hardware/simulation/results/full_board_20261130/campaign_status.json (status of each bench) and keeps each .raw/.log.
"""
import json, os, subprocess, sys, time
sys.path.insert(0, 'hardware/tools')
import importlib.util
spec = importlib.util.spec_from_file_location('bench', 'hardware/tools/build_full_board_bench_20261130.py')
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

D = B.D
VARIANTS = [('reltol=0.003', 1.0), ('reltol=0.0025', 0.9), ('reltol=0.004 gmin=1e-11', 1.15), ('reltol=0.003 gmin=1e-10', 0.8), ('reltol=0.002', 1.0)]
STALL = 150     # seconds without growth of the raw file


def sim_time(raw):
    """Last simulated time written in a binary raw file (None if unreadable)."""
    try:
        with open(raw, 'rb') as fh:
            head = fh.read(200000)
            enc = 'utf-16le' if head[:2] == b'T\x00' else 'cp1252'
            mark = 'Binary:\n'.encode(enc)
            idx = head.find(mark)
            if idx < 0:
                return None
            txt = head[:idx].decode(enc)
            import re
            nv = int(re.search(r'No. Variables:\s*(\d+)', txt)[1])
            rec = 8 + 4 * (nv - 1)
            size = os.path.getsize(raw)
            n = (size - idx - len(mark)) // rec
            if n < 1:
                return 0.0
            fh.seek(idx + len(mark) + (n - 1) * rec)
            import struct
            return struct.unpack('<d', fh.read(8))[0]
    except Exception:
        return None


def run_once(net, t_end):
    """Runs the netlist under a fixed work name (LTspice sometimes refuses to open the log of a given file name),
    then moves the results back to the bench name."""
    B.RES.mkdir(parents=True, exist_ok=True)
    final = str(B.RES / os.path.splitext(os.path.basename(net))[0])
    base = os.path.join(os.path.dirname(net), 'w_run')
    import shutil
    subprocess.run(['taskkill', '/F', '/IM', 'LTspice.exe'], capture_output=True)
    time.sleep(3)
    for ext in ('.log', '.raw', '.db', '.op.raw'):
        for b0 in (base, final):
            try:
                os.remove(b0 + ext)
            except OSError:
                pass
    shutil.copyfile(net, base + '.net')
    try:
        return _run_work(base, final, t_end)
    finally:
        for ext in ('.log', '.raw', '.db', '.op.raw'):
            try:
                os.replace(base + ext, final + ext)
            except OSError:
                pass
        try:
            os.remove(base + '.net')
        except OSError:
            pass


def _run_work(base, final, t_end):
    net = base + '.net'
    pr = subprocess.Popen([B.LT, '-b', os.path.abspath(net)])
    t0 = time.time()
    while pr.poll() is None:
        time.sleep(10)
        wall = time.time() - t0
        st = sim_time(base + '.raw') or 0.0
        # a healthy run reaches the end in 5 to 25 minutes: abort when it crawls
        if (wall > 600 and st < 0.1 * t_end) or (wall > 1500 and st < 0.6 * t_end) or wall > 2700:
            subprocess.run(['taskkill', '/F', '/IM', 'LTspice.exe'], capture_output=True)
            time.sleep(2)
            return 'stall (%.1f%% in %d s)' % (100 * st / t_end, wall)
    try:
        log = open(base + '.log', 'rb').read().replace(b'\x00', b'').decode('cp1252', errors='replace')
    except OSError:
        return 'error'
    if 'Could not open input circuit' in log:
        return 'retry'
    return 'done' if 'Total elapsed time' in log else 'error'


if __name__ == '__main__':
    freqs = [float(x) * 1e3 for x in sys.argv[sys.argv.index('--freq') + 1].split(',')] if '--freq' in sys.argv else [400e3, 800e3, 1000e3, 200e3]
    scens = sys.argv[sys.argv.index('--scen') + 1].split(',') if '--scen' in sys.argv else list(B.SCEN)
    pl = (D / 'parts.lib').read_text()
    B.crit_parasitics()
    status_file = B.RES / 'campaign_status.json'
    status = json.loads(status_file.read_text()) if status_file.exists() else {}
    for f in freqs:
        for n in scens:
            name = 'bench_%s_%dk' % (n, f / 1e3)
            if status.get(name, {}).get('status') == 'done' and '--redo' not in sys.argv:
                continue
            tries = []
            for opts, ts in VARIANTS:
                B.BANCS.mkdir(parents=True, exist_ok=True)
                (B.BANCS / (name + '.net')).write_text(B.bench(n, f, opts=opts, tscale=ts))
                t0 = time.time()
                r = 'retry'
                for _ in range(3):
                    r = run_once(str(B.BANCS / (name + '.net')), B.T_END)
                    if r != 'retry':
                        break
                tries.append(dict(opts=opts, tscale=ts, result=r, seconds=round(time.time() - t0)))
                print(name, opts, ts, r, round(time.time() - t0), 's', flush=True)
                if r == 'done':
                    break
            status[name] = dict(status='done' if tries[-1]['result'] == 'done' else 'failed: ' + tries[-1]['result'], tries=tries)
            status_file.write_text(json.dumps(status, indent=1))
    print('campaign finished')

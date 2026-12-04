import subprocess, os, time

LT = __import__('os').path.expanduser('~/AppData/Local/Programs/ADI/LTspice/LTspice.exe')


def _log(base):
    try:
        b = open(base + '.log', 'rb').read()
    except OSError:
        return ''
    return b.replace(b'\x00', b'').decode('cp1252', errors='replace')


def run_ltspice(net, timeout=600, retries=4):
    """Runs LTspice in batch. Returns (status, seconds); status = done | hang | error."""
    base = os.path.splitext(net)[0]
    t_all = time.time()
    for attempt in range(retries):
        subprocess.run(['taskkill', '/F', '/IM', 'LTspice.exe'], capture_output=True)
        time.sleep(2 + attempt * 2)
        for ext in ('.log', '.raw', '.db', '.op.raw'):
            try:
                os.remove(base + ext)
            except OSError:
                pass
        t0 = time.time()
        pr = subprocess.Popen([LT, '-b', os.path.abspath(net)])
        while pr.poll() is None and time.time() - t0 < timeout:
            time.sleep(1)
        if pr.poll() is None:
            subprocess.run(['taskkill', '/F', '/IM', 'LTspice.exe'], capture_output=True)
            time.sleep(1.5)
            return 'hang', time.time() - t_all
        log = _log(base)
        if 'Could not open input circuit' in log:
            continue
        ok = 'Total elapsed time' in log and 'tolerance relaxed' not in log[-3000:]
        return ('done' if ok else 'error'), time.time() - t_all
    return 'error', time.time() - t_all

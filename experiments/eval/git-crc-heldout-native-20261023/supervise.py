#!/usr/bin/env python3
"""Wait for the benchmark child and retain its actual exit status."""
import gzip
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent

def main():
    argv = sys.argv[1:]
    started = time.monotonic_ns()
    child = subprocess.Popen([sys.executable, str(HERE / 'run.py'), *argv])
    code = child.wait()
    if '--out' in argv:
        raw = Path(argv[argv.index('--out') + 1]).absolute()
        if raw.exists():
            receipt = dict(pid=child.pid, returncode=code,
                           elapsed_ns=time.monotonic_ns() - started,
                           scope='actual child wait; no inferred exit from /proc')
            (raw / 'supervisor-exit.json.gz').write_bytes(
                gzip.compress(json.dumps(receipt).encode()))
            (raw / 'supervise.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    raise SystemExit(code)

if __name__ == '__main__':
    main()

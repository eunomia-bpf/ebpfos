#!/usr/bin/env python3
"""Own the actual runner wait and charge the initial report readback."""
import gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
argv=sys.argv[1:]
if '--help'in argv:raise SystemExit(subprocess.call([sys.executable,HERE/'run.py',*argv]))
start=time.monotonic_ns();q=subprocess.Popen([sys.executable,HERE/'run.py',*argv]);code=q.wait();raw=Path(argv[argv.index('--out')+1]).absolute();(raw/'supervisor-exit.json.gz').write_bytes(gzip.compress(json.dumps(dict(runner_pid=q.pid,returncode=code,elapsed_ns=time.monotonic_ns()-start)).encode()))
if code:raise SystemExit(code)
start=time.monotonic_ns()
for script in ['report.py','audit.py']:subprocess.run([sys.executable,HERE/script,raw],check=True)
(raw/'initial-readback-clock.json.gz').write_bytes(gzip.compress(json.dumps(dict(ns=time.monotonic_ns()-start,scope='initial report and independent readback;later analysis excluded')).encode()))
for script in ['report.py','audit.py','report.py']:subprocess.run([sys.executable,HERE/script,raw],check=True)

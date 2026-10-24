#!/usr/bin/env python3
"""Run fresh finite credential linking and matched mmap component measurements."""
import argparse, gzip, json, subprocess
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--work', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
w, r = a.work.resolve(), a.out.resolve()
w.mkdir(parents=True, exist_ok=True)
r.mkdir(parents=True, exist_ok=True)
here = Path(__file__).resolve().parent

def run(label, argv):
    argv = list(map(str, argv))
    q = subprocess.run(argv, capture_output=True, text=True)
    (r / (label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(
        dict(argv=argv, rc=q.returncode, stdout=q.stdout, stderr=q.stderr)).encode()))
    print(label, q.returncode, q.stdout[-1200:], q.stderr[-2200:], flush=True)
    q.check_returncode()

run('fresh-batch', ['python3', here.parent / 'last-sibling-exec-views-20261022/run.py',
                   '--work', w / 'batch', '--out', r / 'batch'])
run('matched-benefit', ['python3', here / 'benefit_run.py', '--work', w / 'benefit',
                       '--out', r / 'benefit', '--guest-work', w / 'benefit-guests'])

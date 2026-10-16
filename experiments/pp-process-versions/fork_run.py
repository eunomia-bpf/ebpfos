#!/usr/bin/env python3
"""Run fork inheritance on the retained PP image and prepared shared RT set."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import sys
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image-run', 'baseline-run']:
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def pack(name, data):
        (out/(name+'.gz')).write_bytes(gzip.compress(data))

    try:
        for name in ['fork_run.py', 'fork_report.py', 'field_report.py', 'integrated_report.py',
                     'three_policy_report.py', 'aligned_report.py', 'file_report.py']:
            pack(name, (HERE/name).read_bytes())
        for name in ['bzImage', 'vmlinux']:
            (work/name).write_bytes(gzip.decompress((a.image_run/(name+'.gz')).read_bytes()))
        for name in ['controller', 'manager.o', 'scheduler-load', 'image-link-allocated',
                     'field-relocate-allocated', 'entry-abi', 'entry-points-emitted', 'field.o']:
            (work/name).write_bytes(gzip.decompress((a.baseline_run/(name+'.gz')).read_bytes()))
            (work/name).chmod(0o755)
        # The entire native image is reused, including the ordinary caller.
        (out/'call-prefix-comparison.json.gz').write_bytes((a.baseline_run/'call-prefix-comparison.json.gz').read_bytes())
        command = [sys.executable, HERE/'integrated_run.py', '--work', work/'integration', '--out', out,
                   '--image', work/'bzImage', '--vmlinux', work/'vmlinux', '--baseline-image', work/'vmlinux',
                   '--manifest', a.baseline_run/'current-functions.json.gz', '--rt-controller', work/'controller',
                   '--rt-manager', work/'manager.o', '--scheduler-load', work/'scheduler-load', '--tools', work,
                   '--runtime', a.baseline_run, '--field-policy', work/'field.o', '--prepared', '--fork-views']
        subprocess.run(list(map(str, command)), check=True)
        pack('fork-inputs.json', json.dumps(vars(a), default=str, indent=2).encode())
    except BaseException:
        pack('fork-failure.log', traceback.format_exc().encode())
        raise


if __name__ == '__main__':
    main()

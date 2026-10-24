#!/usr/bin/env python3
"""Derive signed count contrasts from the completed 27-function KVM study."""
import argparse
import gzip
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-run', type=Path, default=ROOT / 'results/wk-witnessed-scale-cohort-20261022-01')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--raw-root', type=Path, default=Path('/var/tmp/ebpfos-wk-raw'))
    parser.add_argument('--report-dir', type=Path, default=HERE)
    args = parser.parse_args()
    source = args.source_run.resolve()
    state = json.loads(gzip.decompress((source / 'state.json.gz').read_bytes()))
    plan = json.loads(gzip.decompress((source / 'plan.json.gz').read_bytes()))
    if not state['complete']:
        raise ValueError('source measurement is incomplete')
    args.raw_root.mkdir(parents=True, exist_ok=True)
    backing = Path(tempfile.mkdtemp(prefix=args.out.name + '-', dir=args.raw_root.resolve()))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.symlink_to(backing, target_is_directory=True)
    saved = backing / 'source'
    saved.mkdir()
    for name in ['plan.json.gz', 'state.json.gz', 'report.csv.gz']:
        (saved / name).write_bytes((source / name).read_bytes())
    overrides_path = source / 'copy-overrides.json.gz'
    overrides = json.loads(gzip.decompress(overrides_path.read_bytes())) if overrides_path.exists() else {}
    for copy in [1, 2]:
        (saved / f'copy-{copy}').mkdir()
        for fixture in plan['functions']:
            name = fixture + '-cases.csv.gz'
            (saved / f'copy-{copy}' / name).write_bytes((source / overrides.get(str(copy), f'copy-{copy}') / name).read_bytes())
    protocol = dict(source_run=str(args.source_run.absolute()), raw_backing=str(backing),
                    new_KVM_boots=0, new_agent_credit_ns=0,
                    source_note='Saved timing contrasts; no additional function admission or measurement.')
    (backing / 'plan.json.gz').write_bytes(gzip.compress(json.dumps(protocol).encode()))
    command = [sys.executable, str(HERE / 'report.py'), str(args.out.absolute()), '--report-dir', str(args.report_dir)]
    subprocess.run(command, cwd=ROOT, check=True)
    subprocess.run([sys.executable, str(HERE / 'audit.py'), str(args.out.absolute()),
                    '--report', str(args.report_dir / 'results.csv')], cwd=ROOT, check=True)
    (backing / 'executed-run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))


if __name__ == '__main__':
    main()

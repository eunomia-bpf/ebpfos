#!/usr/bin/env python3
"""Derive held-out CRC scaling and CPU-cost differences from completed KVM data."""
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
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--source-run', type=Path,
                        default=ROOT / 'results/wk-git-crc-heldout-native-20261023-01')
    parser.add_argument('--report-dir', type=Path, default=HERE)
    parser.add_argument('--raw-root', type=Path, default=Path('/var/tmp/ebpfos-wk-raw'))
    args = parser.parse_args()
    source = args.source_run.absolute()
    assert json.loads(gzip.decompress((source / 'state.json.gz').read_bytes()))['complete']
    args.raw_root.mkdir(parents=True, exist_ok=True)
    raw = args.out.absolute()
    raw.parent.mkdir(parents=True, exist_ok=True)
    raw.symlink_to(Path(tempfile.mkdtemp(prefix=raw.name + '-', dir=args.raw_root)),
                   target_is_directory=True)
    inputs = raw / 'inputs'
    inputs.mkdir()
    names = ['plan.json.gz', 'state.json.gz', 'report.csv.gz',
             'pack-fixtures.json.gz', 'independent-controls.json.gz']
    for copy in [1, 2]:
        names += [f'heldout-{copy}/{name}.csv.gz' for name in ['jobs', 'batches']]
        names.append(f'heldout-{copy}-command.json.gz')
    for name in names:
        destination = inputs / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((source / name).read_bytes())
    plan = dict(source_run=str(source), snapshots=names,
                intervals=[[1, 8], [8, 16], [1, 16]],
                new_KVM_boots=0, new_agent_decisions=0, new_savings_credit_ns=0,
                scope='same retained held-out input; original/native-original and '
                      'selected/native-candidate matched separately; sequential caller '
                      'populations and paired block labels are descriptive; '
                      'whole-job differences include provider/process/test-API costs; '
                      'no isolated function price or agent payback inference')
    (raw / 'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()))
    for name in ['run.py', 'report.py', 'audit.py']:
        (raw / (name + '.gz')).write_bytes(gzip.compress((HERE / name).read_bytes()))
    for name in ['report.py', 'audit.py']:
        extra = ['--report-dir', args.report_dir] if name == 'report.py' else [
            '--report', args.report_dir / 'results.csv']
        command = list(map(str, [sys.executable, HERE / name, raw, *extra]))
        result = subprocess.run(command, cwd=ROOT, capture_output=True)
        (raw / (name + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        result.check_returncode()
    (raw / 'state.json.gz').write_bytes(gzip.compress(json.dumps(dict(
        complete=True, new_KVM_boots=0, new_agent_decisions=0,
        new_savings_credit_ns=0)).encode()))

if __name__ == '__main__':
    main()

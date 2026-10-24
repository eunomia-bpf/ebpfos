#!/usr/bin/env python3
"""Render the WK evaluation from existing KVM-backed tables; no new execution."""
import argparse
import gzip
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCES = [
    ('witnessed-joint-populations', 'witnessed-joint-populations-20261022'),
    ('openssl-live-agent', 'openssl-live-agent-20261022'),
    ('openssl-small-live', 'openssl-small-live-20261022'),
    ('openssl-small-reuse', 'openssl-small-reuse-20261022'),
    ('openssl-mid-reuse', 'openssl-mid-reuse-20261022'),
    ('openssl-threshold-reuse', 'openssl-threshold-reuse-20261022'),
    ('openssl-live-density', 'openssl-live-density-20261022'),
    ('git-crc-live-agent', 'git-crc-live-agent-20261022'),
    ('git-crc-live-source', 'git-crc-live-source-20261022'),
    ('git-crc-live-heldout', 'git-crc-live-heldout-20261022'),
    ('openssl-sequential-scale', 'openssl-sequential-scale-20261022'),
    ('git-crc-matched-cpu', 'git-crc-matched-cpu-20261022'),
    ('openssl-native-controls', 'openssl-native-controls-20261022'),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--runs-root', type=Path)
    parser.add_argument('--report-dir', type=Path, default=HERE)
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    raw = Path(tempfile.mkdtemp(prefix=args.out.name + '-', dir='/var/tmp'))
    args.out.absolute().symlink_to(raw, target_is_directory=True)
    (raw / 'inputs').mkdir()
    manifest = []
    for stage, folder in SOURCES:
        source = args.runs_root / stage if args.runs_root else HERE.parent / folder
        table = source / ('report.csv.gz' if args.runs_root else 'results.csv')
        data = table.read_bytes()
        if table.suffix != '.gz':
            data = gzip.compress(data)
        (raw / 'inputs' / (stage + '.csv.gz')).write_bytes(data)
        manifest.append(dict(stage=stage, source=str(source), table=str(table),
                             analysis=str(HERE.parent / folder / 'analysis.md')))
    (raw / 'sources.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode()))
    for name in ['run.py', 'report.py', 'audit.py']:
        (raw / (name + '.gz')).write_bytes(gzip.compress((HERE / name).read_bytes()))
    for name, extra in [('report.py', ['--report-dir', args.report_dir]),
                        ('audit.py', ['--report', args.report_dir / 'results.csv'])]:
        result = subprocess.run(list(map(str, [sys.executable, HERE / name, args.out.absolute(), *extra])),
                                cwd=ROOT, capture_output=True)
        (raw / (name + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        result.check_returncode()
    (raw / 'state.json.gz').write_bytes(gzip.compress(json.dumps(dict(
        complete=True, new_KVM_attempts=0, new_agent_decisions=0,
        new_savings_credit_ns=0, source_tables=len(SOURCES))).encode()))


if __name__ == '__main__':
    main()

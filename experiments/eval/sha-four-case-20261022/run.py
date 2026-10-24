#!/usr/bin/env python3
"""Reconcile the four completed live SHA trials without summing nested history."""
import argparse
import csv
import gzip
import json
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def record(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def packed(path, value):
    path.write_bytes(gzip.compress(json.dumps(value).encode()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--large-run', type=Path, default=ROOT / 'results/wk-openssl-live-agent-20261022-01')
    parser.add_argument('--small-run', type=Path, default=ROOT / 'results/wk-openssl-small-live-20261022-02')
    parser.add_argument('--reuse-run', type=Path, default=ROOT / 'results/wk-openssl-small-reuse-20261022-02')
    parser.add_argument('--mid-run', type=Path, default=ROOT / 'results/wk-openssl-mid-reuse-20261022-01')
    parser.add_argument('--raw-root', type=Path, default=Path('/var/tmp/ebpfos-wk-raw'))
    parser.add_argument('--report-dir', type=Path, default=HERE)
    args = parser.parse_args()
    started = time.monotonic_ns()
    out = args.out.absolute()
    out.parent.mkdir(parents=True, exist_ok=True)
    args.raw_root.mkdir(parents=True, exist_ok=True)
    out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name + '-', dir=args.raw_root)), target_is_directory=True)
    inputs = out / 'inputs'
    inputs.mkdir()
    sources = []
    for label, source in [('large', args.large_run), ('small', args.small_run), ('reuse', args.reuse_run), ('mid', args.mid_run)]:
        source = source.absolute()
        state = record(source / 'state.json.gz')
        assert state['complete'] and record(source / 'supervisor-exit.json.gz')['returncode'] == 0
        assert record(source / 'independent-controls.json.gz')['postprocessing_charged']
        dest = inputs / label
        dest.mkdir()
        names = ['state.json.gz', 'plan.json.gz', 'preparation.json.gz', 'supervisor-exit.json.gz',
                 'independent-controls.json.gz', 'report.csv.gz', 'fixtures.json.gz']
        for copy in [1, 2]:
            names += [f'costs-{copy}.json.gz']
            names += [f'copy-{copy}-{mode}-elapsed.json.gz' for mode in ['control', 'agent', 'native']]
            names += [f'copy-{copy}-agent/decision.csv.gz', f'copy-{copy}-agent/decision-cost.csv.gz']
        for name in names:
            (dest / name.replace('/', '__')).write_bytes((source / name).read_bytes())
        original_plan = record(source / 'plan.json.gz')
        prior = original_plan.get('prior_attempt') if label == 'small' else original_plan.get('setup_run') if label in ['reuse', 'mid'] else None
        if prior:
            prior = Path(prior)
            setup = dest / 'setup'
            setup.mkdir()
            for name in ['state.json.gz', 'supervisor-exit.json.gz']:
                (setup / name).write_bytes((prior / name).read_bytes())
            counts = dict(checked_digests=0, production_jobs=0)
            for path in prior.glob('copy-*/jobs.csv.gz'):
                for row in csv.DictReader(gzip.open(path, 'rt')):
                    counts['checked_digests'] += 1
                    counts['production_jobs'] += row['stage'] == 'production'
            packed(setup / 'counts.json.gz', counts)
        sources.append(dict(case=label, path=str(source), setup=str(prior) if prior else None))
    packed(out / 'plan.json.gz', dict(source_runs=sources, new_KVM_boots=0, new_agent_decisions=0,
           scope='distinct retained-input/horizon cases; per-copy native comparisons; no pooled call price; standalone balances are not additive series profit; observer intervals only, later reporting/authoring and gaps excluded'))
    for name in ['run.py', 'report.py', 'audit.py']:
        (out / (name + '.gz')).write_bytes(gzip.compress((HERE / name).read_bytes()))
    with tarfile.open(out / 'inputs.tar.gz', 'w:gz') as archive:
        archive.add(inputs, arcname='inputs')
    packed(out / 'state.json.gz', dict(complete=True, new_KVM_boots=0, new_agent_decisions=0))
    packed(out / 'clock.json.gz', dict(ns=time.monotonic_ns() - started, scope='unpriced new report orchestration; not added to source observations'))
    for script, extra in [('report.py', ['--report-dir', args.report_dir]), ('audit.py', ['--report', args.report_dir / 'results.csv'])]:
        subprocess.run(list(map(str, [sys.executable, HERE / script, out, *extra])), cwd=ROOT, check=True)


if __name__ == '__main__':
    main()

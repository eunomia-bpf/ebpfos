#!/usr/bin/env python3
"""Read the completed live SHA trial under deployment and evaluation boundaries."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def record(path):
    return json.loads(gzip.decompress(path.read_bytes()))



def finalize_source(source, out):
    """A direct runner's first report precedes its completed supervisor receipt."""
    receipt = record(source / 'supervisor-exit.json.gz')
    assert receipt['returncode'] == 0
    if record(source / 'independent-controls.json.gz').get('postprocessing_charged'):
        return False
    destination = out / 'source-final-readback'
    commands = [
        [sys.executable, HERE.parent / 'openssl-live-agent-20261022/report.py', source,
         '--report-dir', destination],
        [sys.executable, HERE.parent / 'openssl-live-agent-20261022/audit.py', source,
         '--report', destination / 'results.csv'],
    ]
    for index, command in enumerate(commands):
        result = subprocess.run(list(map(str, command)), cwd=ROOT, capture_output=True)
        (out / f'source-final-readback-{index}.log.gz').write_bytes(gzip.compress(result.stdout + result.stderr))
        result.check_returncode()
    assert record(source / 'independent-controls.json.gz')['postprocessing_charged']
    for name in ['analysis.md', 'results.csv']:
        path = destination / name
        path.with_name(name + '.gz').write_bytes(gzip.compress(path.read_bytes()))
        path.unlink()
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--source-run', type=Path, default=ROOT / 'results/wk-openssl-live-agent-20261022-01')
    parser.add_argument('--raw-root', type=Path, default=Path('/var/tmp/ebpfos-wk-raw'))
    parser.add_argument('--report-dir', type=Path, default=HERE)
    args = parser.parse_args()
    out = args.out.absolute()
    out.parent.mkdir(parents=True, exist_ok=True)
    args.raw_root.mkdir(parents=True, exist_ok=True)
    out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name + '-', dir=args.raw_root)), target_is_directory=True)
    source = args.source_run.absolute()
    assert record(source / 'supervisor-exit.json.gz')['returncode'] == 0
    assert record(source / 'state.json.gz')['complete']
    finalized = finalize_source(source, out)
    names = ['plan.json.gz', 'preparation.json.gz', 'supervisor-exit.json.gz',
             'state.json.gz', 'independent-controls.json.gz', 'report.csv.gz',
             'costs-1.json.gz', 'costs-2.json.gz']
    for copy in [1, 2]:
        for mode in ['control', 'agent', 'native']:
            names.append(f'copy-{copy}-{mode}-elapsed.json.gz')
            names.append(f'copy-{copy}-{mode}/control.rc.gz')
        names.append(f'copy-{copy}-agent/decision.csv.gz')
    for name in names:
        saved = out / 'inputs' / name
        saved.parent.mkdir(parents=True, exist_ok=True)
        saved.write_bytes((source / name).read_bytes())
    plan = dict(source_run=str(source), input_names=names, source_readback_finalized=finalized, selected_before_derivation_ns=time.time_ns(),
                scope='retrospective accounting of six sequential observed guest intervals; '
                      'two4096-job selected futures receive workload credit; control/native production '
                      'runs remain charged diagnostics; one shared preparation for the two-future '
                      'reference; completed supervisor clock covers the entire evaluation; '
                      'partial recorded history charged once; deployment without diagnostic guests '
                      'was not rerun; local standalone comparisons remain unchanged',
                new_KVM_boots=0, new_agent_decisions=0, new_savings_credit_ns=0)
    (out / 'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()))
    for name in ['run.py', 'report.py', 'audit.py']:
        (out / (name + '.gz')).write_bytes(gzip.compress((HERE / name).read_bytes()))
    with tarfile.open(out / 'inputs.tar.gz', 'w:gz') as archive:
        archive.add(out / 'inputs', arcname='inputs')
    subprocess.run([sys.executable, HERE / 'report.py', out, '--report-dir', args.report_dir], cwd=ROOT, check=True)
    subprocess.run([sys.executable, HERE / 'audit.py', out, '--report', args.report_dir / 'results.csv'], cwd=ROOT, check=True)


if __name__ == '__main__':
    main()

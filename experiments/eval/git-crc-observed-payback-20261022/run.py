#!/usr/bin/env python3
"""Snapshot completed CRC episodes and derive observed-prefix cost recovery."""
import argparse, gzip, json, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--short-run', type=Path, default=ROOT/'results/wk-git-crc-large-eight-20261022-01')
    parser.add_argument('--long-run', type=Path, default=ROOT/'results/wk-git-crc-long-reuse-20261022-01')
    parser.add_argument('--raw-root', type=Path, default=Path('/var/tmp/ebpfos-wk-raw'))
    parser.add_argument('--report-dir', type=Path, default=HERE)
    args = parser.parse_args()
    out = args.out.absolute()
    if out.exists():
        raise FileExistsError(out)
    args.raw_root.mkdir(parents=True, exist_ok=True)
    backing = Path(tempfile.mkdtemp(prefix=out.name+'-', dir=args.raw_root))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.symlink_to(backing, target_is_directory=True)
    sources = []
    for cohort, source, child, horizon in [
        ('8192', args.short_run.absolute(), 'resident', 8192),
        ('16384', args.long_run.absolute(), '', 16384),
    ]:
        destination = out/cohort
        destination.mkdir()
        state = json.loads(gzip.decompress((source/'state.json.gz').read_bytes()))
        assert state['complete']
        files = {'state.json.gz': source/'state.json.gz',
                 'report.csv.gz': source/'report.csv.gz',
                 'source-plan.json.gz': source/child/'plan.json.gz'}
        for copy in [1, 2]:
            for name in ['costs.json.gz', 'decision.csv.gz']:
                files[f'copy-{copy}/{name}'] = source/child/f'uniform-large-{copy}'/name
            for stage in ['calibration', 'future']:
                files[f'copy-{copy}/{stage}.csv.gz'] = source/child/f'uniform-large-{stage}-{copy}/batches.csv.gz'
        for name, origin in files.items():
            target = destination/name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(origin.read_bytes())
        sources.append(dict(cohort=cohort, source_run=str(source), child=child,
                            future_jobs=horizon, snapshots=list(files)))
    plan = dict(sources=sources, raw_backing=str(backing), new_KVM_boots=0,
                method='Chronological observed eight-job pair prefixes; entire measured rollout overhead charged at every prefix; no overhead proration or unexecuted extrapolation.',
                scope='Retrospective reuse on the retained 16MiB pack and compiled CRC objects; no new selection, input, execution, or agent credit.')
    (out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()))
    for script in ['report.py', 'audit.py']:
        command = [sys.executable, str(HERE/script), str(out)]
        command += ['--report-dir', str(args.report_dir)] if script == 'report.py' else ['--report', str(args.report_dir/'results.csv')]
        result = subprocess.run(command, cwd=ROOT, capture_output=True)
        (out/(script+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr))
        print(result.stdout.decode(), end='', flush=True)
        result.check_returncode()
    (out/'executed-run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))


if __name__ == '__main__':
    main()

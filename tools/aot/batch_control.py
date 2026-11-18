"""Re-run one retained census batch and report its load completeness.

A census batch is planned as one `image.tsv` of prepared objects. The loader
records one row per planned entry, so the count of rows is the count of
verdicts; a batch whose guest lost a load used to return fewer rows while its
receipt still said 0. This control re-runs a retained batch's own plan with the
current loader and states, per entry, whether it reached a verdict, so a loader
change is measured on the entries it touches in minutes rather than on the
whole census. Nothing is written into the census: the run goes to `--output`.
"""
import argparse
import json
import subprocess
import sys
import gzip
import time
from pathlib import Path

# A verifier rejection carries its whole diagnostic, which exceeds
# csv's 128 KiB default field. The export module raises that limit.
from tools.aot.export import csv_rows


def run(args):
    census, label, output = Path(args.census), args.batch, Path(args.output)
    batch = census/('batch-'+label if not label.startswith('batch-') else label)
    command = json.loads((batch/'command.json').read_text())
    plan = (batch/'image.tsv').read_text().splitlines()
    output.mkdir(parents=True, exist_ok=True)
    run_dir = Path(args.reuse_run) if args.reuse_run else output/'guest'
    if args.plan:
        plan = args.plan.read_text().splitlines()
    if args.objects:
        # One object at a time in a stated guest: the question is whether a
        # definition the 4,096 MiB guest could not verify fits in this one.
        names = [name if name.endswith('.o') else name+'.o' for name in args.objects]
        plan = [line for line in plan if line.split('\t')[0] in names]
        missing = sorted(set(names)-{line.split('\t')[0] for line in plan})
        if missing:
            raise SystemExit('not in this batch: '+', '.join(missing))
        label = 'probe-'+str(args.memory_mib or 4096)+'-w'+str(args.load_jobs or 0)
    if args.objects or args.plan:
        (output/'image.tsv').write_text('\n'.join(plan)+'\n')
        supplied = json.loads((batch/'files.json').read_text())
        needed = {'field-authority.tsv'} | {field for line in plan for field in (line.split('\t')[0], line.split('\t')[4])}
        supplied = {name: path for name, path in supplied.items() if name in needed}
        supplied['image.tsv'] = str((output/'image.tsv').resolve())
        (output/'files.json').write_text(json.dumps(supplied, indent=2)+'\n')
        command[command.index('--files')+1] = str(output/'files.json')
    if args.load_cpu_seconds is not None:
        if '--load-cpu-seconds' in command:
            command[command.index('--load-cpu-seconds')+1] = str(args.load_cpu_seconds)
        else:
            command.extend(['--load-cpu-seconds', str(args.load_cpu_seconds)])
    if args.memory_mib:
        command[command.index('--memory-mib')+1] = str(args.memory_mib)
    if args.load_jobs is not None:
        if '--load-jobs' in command:
            command[command.index('--load-jobs')+1] = str(args.load_jobs)
        else:
            command.extend(['--load-jobs', str(args.load_jobs)])
    started = time.monotonic()
    loader_rc = None
    if not args.reuse_run:
        # The guest writes its own `run` tree under --run; keep this control's
        # evidence apart from the census's.
        command[command.index('--run')+1] = str(run_dir)
        command[command.index('--output')+1] = str(output/'objects')
        loader_rc = subprocess.run(command, check=False, cwd=Path(__file__).resolve().parents[2]).returncode
        # A batch the loader returns nonzero for keeps its evidence in
        # `failed-load-<stamp>` beside the run folder (tools/aot/export.py),
        # so `guest/run` need not exist after a control that reproduced the
        # very loss it was run to measure (batch-008, 2026-11-18).
        landed = [run_dir] + sorted(run_dir.glob('failed-load-*'))
        run_dir = next((folder for folder in landed if (folder/'run/objects/loads.csv.gz').is_file()),
                       run_dir)
    loads = list(csv_rows(run_dir/'run/objects/loads.csv.gz'))
    planned = len(plan)
    summary = dict(batch=batch.name, planned=planned, load_rows=len(loads),
                   missing=max(0, planned-len(loads)))
    tiers = {}
    for row in loads:
        tiers[row['tier']] = tiers.get(row['tier'], 0)+1
    summary['tiers'] = tiers
    summary['loader_rc'] = loader_rc
    summary['seconds'] = time.monotonic()-started
    summary['memory_mib'] = int(command[command.index('--memory-mib')+1])
    summary['load_jobs'] = int(command[command.index('--load-jobs')+1]) if '--load-jobs' in command else 1
    summary['load_cpu_seconds'] = args.load_cpu_seconds
    kernel_log = gzip.decompress((run_dir/'run/kernel.log.gz').read_bytes()).decode(errors='replace')
    summary['oom_events'] = max(kernel_log.count('Out of memory:'), kernel_log.count('invoked oom-killer:'))
    if args.baseline:
        before = json.loads((args.baseline/'objects/verifications.json').read_text())
        after = json.loads((output/'objects/verifications.json').read_text())
        accepted = {(row['object'], row['program'], row['function']) for row in before if row['status']=='verified'}
        current = {(row['object'], row['program'], row['function']) for row in after if row['status']=='verified'}
        summary['baseline_verified'] = len(accepted)
        summary['lost_verified'] = sorted(accepted-current)
    (output/'completeness.json').write_text(json.dumps(summary, indent=2)+chr(10))
    print(json.dumps(summary), flush=True)
    return 0 if not (summary['missing'] or summary['oom_events'] or summary.get('lost_verified') or loader_rc) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--census', type=Path, required=True)
    parser.add_argument('--batch', required=True)
    parser.add_argument('--objects', nargs='+',
                        help='probe only these plan objects, in their own guest')
    parser.add_argument('--plan', type=Path, help='replay a retained short plan from this batch')
    parser.add_argument('--baseline', type=Path, help='previous control output whose verified entries must hold')
    parser.add_argument('--load-cpu-seconds', type=int, help='per-load verify-only CPU budget; 0 disables')
    parser.add_argument('--memory-mib', type=int,
                        help='guest RAM for the replay; the census used 4096')
    parser.add_argument('--load-jobs', type=int,
                        help='concurrent loads in the probe guest; the census ran one')
    parser.add_argument('--reuse-run', type=Path,
                        help='read an existing guest run instead of replaying the batch')
    parser.add_argument('--output', type=Path, required=True)
    sys.exit(run(parser.parse_args()))


if __name__ == '__main__':
    main()

"""Replay the entries a retained census rejected with one diagnostic.

A verifier repair is measured on the definitions it touches, in minutes: take
the entries whose retained `first_diagnostic` starts with the repaired
diagnostic, cut the batch's own `image.tsv` down to them, and load them in one
guest with the image the tree holds now. The census is read, never written.
Each entry's verdict comes from the same normal verifier the census used, so
the result is comparable with the retained row it replaces.

One guest per batch keeps the cohort's own grouping, and a batch that produced
no entry with the diagnostic is skipped rather than sent an empty plan.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

# A verifier rejection carries its whole diagnostic, which exceeds csv's 128
# KiB default field; the export module raises the limit.
from tools.aot.export import csv_rows
from tools.aot import batch_control


def retained(census, diagnostic, batches, objects):
    """Retained rows whose diagnostic starts with the repaired text, by batch."""
    entries = {}
    for row in csv.DictReader((Path(census) / 'entries.csv').open()):
        if batches and row['batch'] not in batches:
            continue
        if not (row['first_diagnostic'] or '').startswith(diagnostic):
            continue
        if objects and row['object'] not in objects:
            continue
        entries.setdefault(row['batch'], set()).add(row['object'])
    return entries


def run(args):
    census = Path(args.census)
    output = Path(args.output)
    chosen = retained(census, args.diagnostic, set(args.batches or ()),
                      set(args.objects or ()))
    if not chosen:
        raise SystemExit('no retained entry carries a diagnostic starting '
                         +repr(args.diagnostic))
    summaries = []
    for batch, objects in sorted(chosen.items()):
        folder = census / batch
        plan = [line for line in (folder / 'image.tsv').read_text().splitlines()
                if line.split('\t')[0] in objects]
        if not plan:
            continue
        here = output / batch
        here.mkdir(parents=True, exist_ok=True)
        plan_path = here / 'plan.tsv'
        plan_path.write_text('\n'.join(plan) + '\n')
        options = argparse.Namespace(
            census=census, batch=batch, objects=None, plan=plan_path,
            output=here, reuse_run=None, baseline=None,
            memory_mib=args.memory_mib, load_jobs=args.load_jobs,
            load_cpu_seconds=args.load_cpu_seconds)
        batch_control.run(options)
        summary = json.loads((here / 'completeness.json').read_text())
        summary['objects'] = len(objects)
        summaries.append(summary)
        print(json.dumps(summary), flush=True)
    (output / 'replay.json').write_text(json.dumps(summaries, indent=2) + '\n')
    lost = sum(len(row.get('lost_verified') or ()) for row in summaries)
    missing = sum(row['missing'] for row in summaries)
    return 0 if not (lost or missing) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--census', type=Path, required=True)
    parser.add_argument('--diagnostic', required=True,
                        help='retained first_diagnostic prefix that names the family')
    parser.add_argument('--batches', nargs='+', help='only these batch names')
    parser.add_argument('--objects', nargs='+',
                        help='only these object names: a single-object probe of '
                             'what the object needs, not a family measurement')
    parser.add_argument('--memory-mib', type=int, default=4096)
    parser.add_argument('--load-jobs', type=int, default=2)
    parser.add_argument('--load-cpu-seconds', type=int, default=60)
    parser.add_argument('--output', type=Path, required=True)
    sys.exit(run(parser.parse_args()))


if __name__ == '__main__':
    main()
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
import csv
import gzip
import json
import shutil
import subprocess
import sys
from pathlib import Path


def rows(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def run(args):
    census, label, output = Path(args.census), args.batch, Path(args.output)
    batch = census/('batch-'+label if not label.startswith('batch-') else label)
    command = json.loads((batch/'command.json').read_text())
    plan = (batch/'image.tsv').read_text().splitlines()
    output.mkdir(parents=True, exist_ok=True)
    run_dir = Path(args.reuse_run) if args.reuse_run else output/'guest'
    if not args.reuse_run:
        # The guest writes its own `run` tree under --run; keep this control's
        # evidence apart from the census's.
        command[command.index('--run')+1] = str(run_dir)
        command[command.index('--output')+1] = str(output/'objects')
        subprocess.run(command, check=False, cwd=Path(__file__).resolve().parents[2])
    loads = rows(run_dir/'run/objects/loads.csv.gz')
    planned = len(plan)
    summary = dict(batch=batch.name, planned=planned, load_rows=len(loads),
                   missing=max(0, planned-len(loads)))
    tiers = {}
    for row in loads:
        tiers[row['tier']] = tiers.get(row['tier'], 0)+1
    summary['tiers'] = tiers
    (output/'completeness.json').write_text(json.dumps(summary, indent=2)+chr(10))
    print(json.dumps(summary), flush=True)
    return 0 if not summary['missing'] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--census', type=Path, required=True)
    parser.add_argument('--batch', required=True)
    parser.add_argument('--reuse-run', type=Path,
                        help='read an existing guest run instead of replaying the batch')
    parser.add_argument('--output', type=Path, required=True)
    sys.exit(run(parser.parse_args()))


if __name__ == '__main__':
    main()
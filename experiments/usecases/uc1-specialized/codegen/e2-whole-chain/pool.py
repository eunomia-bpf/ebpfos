"""Pool independent cohorts of the same comparison.

Each cohort is one `measure.csv` written by measure.py. They compare the same
arms, so pooling them gives a ten-pair sample instead of five, and reporting
each cohort separately shows whether the first was representative.

usage: pool.py RUN... --metric elapsed_ns|cpu_s|instructions [--out DIR]
"""
import argparse
import csv
import json
from pathlib import Path
from statistics import median


def load(run):
    rows = list(csv.DictReader((run / 'measure.csv').open()))
    for row in rows:
        row['cpu_s'] = float(row['user_s']) + float(row['system_s'])
        row['elapsed_ns'] = float(row['elapsed_ns'])
        if row['instructions']:
            row['instructions'] = float(row['instructions'])
    return rows


def per(rows, arm, stage, metric):
    grouped = {}
    for row in rows:
        if row['arm'] == arm and row['stage'] == stage and row[metric] != '':
            grouped.setdefault(row['cycle'], []).append(float(row[metric]))
    return {cycle: median(values) for cycle, values in grouped.items()}


def ratios(rows, numerator, denominator, metric):
    left = per(rows, numerator, 'selected', metric)
    right = per(rows, denominator, 'selected', metric)
    return [left[cycle] / right[cycle] for cycle in sorted(left)
            if cycle in right and right[cycle]]


def describe(values):
    return dict(n=len(values), median=median(values), minimum=min(values),
                maximum=max(values), below_one=sum(v < 1 for v in values),
                ratios=[round(v, 4) for v in values])


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('runs', nargs='+', type=Path)
    parser.add_argument('--metric', default='elapsed_ns')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    report = dict(metric=args.metric, cohorts={}, pooled={})
    everything = []
    for index, run in enumerate(args.runs):
        rows = load(run)
        # Cycles restart at zero in every cohort; the pooled sample needs one
        # key per boot, so each cohort's keys are offset by its own width.
        width = max(int(row['cycle']) for row in rows) + 1
        for row in rows:
            row['cycle'] = str(int(row['cycle']) + index * width)
        everything += rows
        report['cohorts'][run.name] = {
            'specialized_over_stock': describe(
                ratios(rows, 'specialized', 'stock', args.metric)),
            'generic_over_stock': describe(
                ratios(rows, 'generic', 'stock', args.metric)),
        }
    report['pooled'] = {
        'specialized_over_stock': describe(
            ratios(everything, 'specialized', 'stock', args.metric)),
        'generic_over_stock': describe(
            ratios(everything, 'generic', 'stock', args.metric)),
    }
    text = json.dumps(report, indent=2)
    print(text)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / ('pool-%s.json' % args.metric)).write_text(text + '\n')


if __name__ == '__main__':
    main()

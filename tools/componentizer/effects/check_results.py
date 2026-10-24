#!/usr/bin/env python3
"""Compare shared effects control results with a retained reference run."""
import argparse
import csv
import json
from pathlib import Path


def controls(path):
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    return [row for row in rows if row.get('kind', 'host_control') == 'host_control']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    summary = []
    for suite in config['suites']:
        actual = controls(Path(config['raw']) / suite['actual'])
        reference = controls(Path(config['reference']) / suite['reference'])
        if not actual or actual != reference:
            raise ValueError('Effects control results changed: ' + suite['name'])
        summary.append(dict(suite=suite['name'], controls=len(actual),
                            identical_to_reference=len(actual), kvm_runs=0))
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / 'results.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=summary[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(summary)
    print(json.dumps(dict(controls=sum(row['controls'] for row in summary),
                          changed_results=0, kvm_runs=0)))


if __name__ == '__main__':
    main()

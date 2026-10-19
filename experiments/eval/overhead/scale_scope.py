#!/usr/bin/env python3
"""Freeze the witnessed-function scope; this does not run a compiler or guest."""
import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--ledger', type=Path, default=ROOT/'experiments/wk-whole-kernel/linked-coverage/functions.csv')
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    with a.ledger.open() as stream:
        rows = [r for r in csv.DictReader(stream) if r['observed_compiled_entry'] == 'True']
    if len({r['function'] for r in rows}) != len(rows):
        raise ValueError('duplicate original in witnessed-function ledger')
    a.out.mkdir(parents=True, exist_ok=True)
    with (a.out/'scale-scope.csv').open('w') as stream:
        fields = ['id', 'function', 'module', 'source', 'evidence_sources']
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows({k: r[k] for k in fields} for r in rows)
    print(f'{len(rows)} previously witnessed original functions; no new execution claim')


if __name__ == '__main__':
    main()

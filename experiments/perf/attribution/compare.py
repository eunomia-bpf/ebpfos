"""Attribute the compiled image's extra time to symbols, against Native.

Reads two ``run.py`` outputs (``--native`` and ``--aot``) of the same workload
and writes the paired table: each symbol's share of busy samples in both
images, the difference in percentage points, and the perfork cost each image
measured. It runs nothing: both halves are already measured.

usage: compare.py --native DIR --aot DIR --out DIR
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path


def load(folder):
    folder = Path(folder)
    counts = {row['symbol']: int(row['samples'])
              for row in csv.DictReader((folder/'rips.csv').open())}
    idle = {'native_safe_halt', 'default_idle', 'arch_cpu_idle', 'do_idle',
            'default_idle_call', 'acpi_safe_halt'}
    busy = Counter({name: n for name, n in counts.items() if name not in idle})
    total = sum(busy.values()) or 1
    elapsed = (folder/'elapsed.txt').read_text().strip()
    return dict(busy=busy, total=total, elapsed=elapsed, folder=str(folder))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--aot', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    native, aot = load(args.native), load(args.aot)
    names = set(native['busy']) | set(aot['busy'])
    rows = []
    for name in names:
        n = 100.0*native['busy'].get(name, 0)/native['total']
        a = 100.0*aot['busy'].get(name, 0)/aot['total']
        rows.append(dict(symbol=name, native_percent=round(n, 2), aot_percent=round(a, 2),
                         difference=round(a-n, 2),
                         native_samples=native['busy'].get(name, 0), aot_samples=aot['busy'].get(name, 0)))
    rows.sort(key=lambda row: -abs(row['difference']))
    with (args.out/'paired.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    # The compiled body's own symbols are the ones that do not exist in Native:
    # their combined share is the cost the replacement itself adds.
    jit = [row for row in rows if row['aot_samples'] and not row['native_samples']]
    summary = dict(native=dict(busy_samples=native['total'], elapsed=native['elapsed']),
                   aot=dict(busy_samples=aot['total'], elapsed=aot['elapsed']),
                   compiled_only_symbols=len(jit),
                   compiled_only_percent=round(sum(row['aot_percent'] for row in jit), 2),
                   native_only_percent=round(sum(row['native_percent'] for row in rows
                                                 if row['native_samples'] and not row['aot_samples']), 2),
                   top=[row for row in rows[:12]])
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps({key: summary[key] for key in
                      ('compiled_only_symbols', 'compiled_only_percent', 'native_only_percent')}))
    print(native['elapsed'])
    print(aot['elapsed'])


if __name__ == '__main__':
    raise SystemExit(main())

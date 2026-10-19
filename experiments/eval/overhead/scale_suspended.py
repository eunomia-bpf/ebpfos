#!/usr/bin/env python3
"""Expose matched real-call wall spans that include task suspension separately."""
import argparse
import collections
import csv
from pathlib import Path
import statistics

def write(path, values):
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, list(values[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(values)
    if path.stat().st_size > 1000000:
        raise ValueError('partition this extract before publication: '+str(path))


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--coverage', type=Path, required=True)
    parser.add_argument('--protocol', action='append', required=True, metavar='LABEL=DIRECTORY')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    pending = {r['function'] for r in csv.DictReader(args.coverage.open()) if r['input_matched'] == '0'}
    selected = []
    for specification in args.protocol:
        label, directory = specification.split('=', 1)
        for table in sorted(Path(directory).glob('scale-matched-classes-*.csv')):
            for row in csv.DictReader(table.open()):
                if row['function'] in pending and row['context_switched'] == '1':
                    selected.append(dict(protocol=label, source=str(table), **row))
    groups = collections.defaultdict(list)
    for row in selected:
        groups[row['protocol'], row['repeat'], row['function']].append(row)
    summaries = []
    for (protocol, repeat, name), rows in sorted(groups.items()):
        native = statistics.median(float(r['native_median_ns']) for r in rows)
        compiled = statistics.median(float(r['compiled_median_ns']) for r in rows)
        summaries.append(dict(protocol=protocol, repeat=repeat, function=name,
            matched_suspended_classes=len(rows), native_samples=sum(int(r['native_samples']) for r in rows),
            compiled_samples=sum(int(r['compiled_samples']) for r in rows),
            native_wall_span_ns=native, compiled_wall_span_ns=compiled,
            delta_ns=compiled-native, ratio=compiled/native if native else ''))
    args.out.mkdir(parents=True, exist_ok=True)
    if selected:
        for offset in range(0, len(selected), 2000):
            write(args.out/f'suspended-classes-{offset//2000:02d}.csv', selected[offset:offset+2000])
        write(args.out/'suspended-functions.csv', summaries)
    print(dict(functions=len({r['function'] for r in selected}), classes=len(selected), summaries=len(summaries)))


if __name__ == '__main__':
    main()

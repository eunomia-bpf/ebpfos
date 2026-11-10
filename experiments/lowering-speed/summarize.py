"""Join before/after run_sample.py timings into one CSV and print totals.

usage: python3 experiments/lowering-speed/summarize.py OUT.csv SET:BEFORE_DIR:AFTER_DIR...
Each SET names a sample (representative, random); the CSV has one row per
unit and stage with both CPU (user+system) and wall seconds.
"""
import csv
import statistics
import sys
from pathlib import Path


def read(folder):
    with open(Path(folder)/'times.tsv') as table:
        return {(row['name'], row['stage']): row for row in csv.DictReader(table, delimiter='\t')}


def main():
    output, *sets = sys.argv[1:]
    rows = []
    for spec in sets:
        label, before, after = spec.split(':')
        old, new = read(before), read(after)
        for key in sorted(old):
            rows.append(dict(sample=label, unit=key[0], stage=key[1],
                             before_cpu=old[key]['cpu'], after_cpu=new[key]['cpu'],
                             before_wall=old[key]['wall'], after_wall=new[key]['wall']))
        for stage in sorted({key[1] for key in old}):
            a = [float(old[key]['cpu']) for key in old if key[1] == stage]
            b = [float(new[key]['cpu']) for key in old if key[1] == stage]
            print(f'{label} {stage}: units={len(a)} cpu {sum(a):.1f}s -> {sum(b):.1f}s '
                  f'({sum(a)/sum(b):.2f}x), mean {sum(a)/len(a):.3f} -> {sum(b)/len(b):.3f} s, '
                  f'median {statistics.median(a):.3f} -> {statistics.median(b):.3f} s')
    with open(output, 'w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()

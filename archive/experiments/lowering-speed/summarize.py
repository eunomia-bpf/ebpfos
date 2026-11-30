"""Join run_sample.py timings of several compiler variants into one CSV.

usage: python3 archive/experiments/lowering-speed/summarize.py OUT.csv NAMES SET:DIR[:DIR...]...
NAMES is a comma-separated name per variant (the first is the baseline),
each SET names a sample (representative, random120, random1000) followed by
one run_sample.py output folder per variant. The CSV has one row per unit
and stage with each variant's CPU (user+system) and wall seconds; the
summary (printed, and OUT-summary.csv beside it) gives each stage's totals,
mean and median, with the speedup against the first variant.
"""
import csv
import statistics
import sys
from pathlib import Path


def read(folder):
    with open(Path(folder)/'times.tsv') as table:
        return {(row['name'], row['stage']): row for row in csv.DictReader(table, delimiter='\t')}


def main():
    output, names, *sets = sys.argv[1:]
    names = names.split(',')
    rows, summary = [], []
    for spec in sets:
        label, *folders = spec.split(':')
        runs = [read(folder) for folder in folders]
        for key in sorted(runs[0]):
            row = dict(sample=label, unit=key[0], stage=key[1])
            for name, run in zip(names, runs):
                row[name+'_cpu'] = run[key]['cpu']
                row[name+'_wall'] = run[key]['wall']
            rows.append(row)
        for stage in sorted({key[1] for key in runs[0]}):
            keys = [key for key in runs[0] if key[1] == stage]
            totals = []
            for name, run in zip(names, runs):
                cpu = [float(run[key]['cpu']) for key in keys]
                totals.append(sum(cpu))
                summary.append(dict(sample=label, stage=stage, variant=name, units=len(cpu),
                                    cpu=f'{sum(cpu):.1f}', mean=f'{sum(cpu)/len(cpu):.3f}',
                                    median=f'{statistics.median(cpu):.3f}',
                                    speedup=f'{totals[0]/sum(cpu):.2f}'))
                print(f'{label} {stage} {name}: units={len(cpu)} cpu={sum(cpu):.1f}s '
                      f'mean={sum(cpu)/len(cpu):.3f}s median={statistics.median(cpu):.3f}s '
                      f'speedup={totals[0]/sum(cpu):.2f}x')
    with open(output, 'w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    with open(Path(output).with_name(Path(output).stem+'-summary.csv'), 'w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summary[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(summary)


if __name__ == '__main__':
    main()

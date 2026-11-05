"""Extract E1 stock/support measurements from the existing workload runner."""
import csv
import gzip
import json
from pathlib import Path
import re
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
RAW = ROOT/'results/uc1-specialized/codegen/e1-support/main'


def write(name, rows):
    with (HERE/name).open('w') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    config = json.loads((HERE/'config.json').read_text())
    values = []
    for cycle in range(config['cycles']):
        for arm, label in [('stock', 'native'), ('support-native', 'support-native')]:
            folder = RAW/f'{cycle:02d}-{label}'
            def read(name):
                return gzip.decompress((folder/(name+'.gz')).read_bytes()).decode()
            for case in config['workloads']:
                name = case['name']
                measurements = []
                if 'elapsed_column' in case:
                    row = next(csv.reader(read(name+'.stdout').splitlines()))
                    measurements.append(('latency', int(row[3])/case['operations'], 'ns/op'))
                else:
                    row = next(csv.reader(read(name+'.metrics').splitlines()))
                    measurements.extend((metric, float(row[i]), 's') for i, metric in
                                        enumerate(('wall', 'user', 'system')))
                    if name.startswith('lmbench-'):
                        latency = float(re.search(r'([0-9.]+) microseconds',
                                                  read(name+'.lmbench'))[1])
                        measurements.append(('latency', latency, 'us/op'))
                for metric, value, unit in measurements:
                    values.append(dict(cycle=cycle, arm=arm, workload=name,
                                       metric=metric, value=value, unit=unit))
    write('results.csv', values)
    groups = sorted({(r['workload'], r['metric'], r['unit']) for r in values})
    summary, paired = [], []
    for workload, metric, unit in groups:
        selected = [r for r in values if r['workload'] == workload and r['metric'] == metric]
        for arm in ('stock', 'support-native'):
            sample = [r['value'] for r in selected if r['arm'] == arm]
            summary.append(dict(workload=workload, metric=metric, arm=arm,
                                n=len(sample), median=median(sample),
                                minimum=min(sample), maximum=max(sample), unit=unit))
        lookup = {(r['cycle'], r['arm']): r['value'] for r in selected}
        ratios = [lookup[(c, 'support-native')]/lookup[(c, 'stock')]
                  for c in range(config['cycles'])]
        paired.append(dict(workload=workload, metric=metric, n=len(ratios),
                           median_support_stock=median(ratios), minimum=min(ratios),
                           maximum=max(ratios), support_slower_pairs=sum(r > 1 for r in ratios),
                           support_faster_pairs=sum(r < 1 for r in ratios)))
    write('summary.csv', summary)
    write('paired.csv', paired)


if __name__ == '__main__':
    main()

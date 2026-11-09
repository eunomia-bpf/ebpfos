"""Extract E1 stock/support measurements from the existing workload runner."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import re
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
RAW = ROOT/'results/uc1-specialized/codegen/e1-support/main'


def write(directory, name, rows):
    with (directory/name).open('w') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,default=HERE/'config.json')
    parser.add_argument('--raw',type=Path,default=RAW)
    parser.add_argument('--out',type=Path,default=HERE)
    parser.add_argument('--prefix',default='',help='name extracts separately from retained control-arm tables')
    options=parser.parse_args();options.out.mkdir(parents=True,exist_ok=True)
    config=json.loads(options.config.read_text());config=config.get('performance',config)
    legacy=config.get('mode')=='stock-versus-support-native-control'
    baseline='stock' if legacy else 'native'
    candidate=next(iter(config.get('aot_images',{'aot':None})))
    arms=[(baseline,'native'),(candidate,candidate)]
    values = []
    for cycle in range(config['cycles']):
        for arm, label in arms:
            folder = options.raw/f'{cycle:02d}-{label}'
            def read(name):
                return gzip.decompress((folder/(name+'.gz')).read_bytes()).decode()
            for case in config['workloads']:
                name = case['name']
                measurements = []
                if 'elapsed_column' in case and 'timing_csv' not in case:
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
    write(options.out,options.prefix+'results.csv', values)
    groups = sorted({(r['workload'], r['metric'], r['unit']) for r in values})
    summary, paired = [], []
    for workload, metric, unit in groups:
        selected = [r for r in values if r['workload'] == workload and r['metric'] == metric]
        for arm,label in arms:
            sample = [r['value'] for r in selected if r['arm'] == arm]
            summary.append(dict(workload=workload, metric=metric, arm=arm,
                                n=len(sample), median=median(sample),
                                minimum=min(sample), maximum=max(sample), unit=unit))
        lookup = {(r['cycle'], r['arm']): r['value'] for r in selected}
        # Coarse elapsed/user/system clocks can legitimately return zero.
        # Keep those samples and paired ordering; a zero denominator gives no
        # ratio, rather than an invented value or a discarded experiment cell.
        cells = [(lookup[(c,candidate)],lookup[(c,baseline)])
                 for c in range(config['cycles'])]
        ratios = [candidate_value/baseline_value for candidate_value,baseline_value in cells
                  if baseline_value != 0]
        paired.append(dict(workload=workload, metric=metric, n=len(cells),
                           ratio_pairs=len(ratios), undefined_ratio_pairs=len(cells)-len(ratios),
                           **{('median_support_stock' if legacy else 'median_compiled_native'):median(ratios) if ratios else ''},
                           minimum=min(ratios) if ratios else '', maximum=max(ratios) if ratios else '',
                           candidate_slower_pairs=sum(a>b for a,b in cells),
                           candidate_faster_pairs=sum(a<b for a,b in cells)))
    if legacy:
        for row in paired:
            row['support_slower_pairs']=row.pop('candidate_slower_pairs')
            row['support_faster_pairs']=row.pop('candidate_faster_pairs')
    write(options.out,options.prefix+'summary.csv', summary)
    write(options.out,options.prefix+'paired.csv', paired)
    print(json.dumps(dict(raw=str(options.raw),baseline=baseline,candidate=candidate,
                          results=values,summary=summary,paired=paired)),flush=True)


if __name__ == '__main__':
    main()

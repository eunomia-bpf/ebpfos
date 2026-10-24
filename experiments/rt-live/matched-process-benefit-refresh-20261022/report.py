#!/usr/bin/env python3
"""Keep current matched performance and separately verified credential linking in one CSV."""
import argparse, csv, gzip, json, subprocess
from pathlib import Path

here = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument('--raw', type=Path, default=Path('results/rt-matched-process-benefit-refresh-20261022-01'))
p.add_argument('--work', type=Path, default=Path('/var/tmp/rt-matched-process-benefit-refresh-20261022-01/report'))
p.add_argument('--out', type=Path, default=here / 'results.csv')
a = p.parse_args()
r, w = a.raw, a.work
w.mkdir(parents=True, exist_ok=True)

def run(label, argv):
    argv = list(map(str, argv))
    q = subprocess.run(argv, capture_output=True, text=True)
    (r / (label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(
        dict(argv=argv, rc=q.returncode, stdout=q.stdout, stderr=q.stderr)).encode()))
    print(label, q.returncode, q.stdout.strip(), q.stderr.strip(), flush=True)
    q.check_returncode()

run('mmap-report', ['python3', here / 'benefit_report.py', '--raw', r / 'benefit', '--out', w / 'mmap.csv'])
run('batch-report', ['python3', here.parent / 'last-sibling-exec-views-20261022/report.py',
                     '--raw', r / 'batch', '--out', w / 'batch.csv'])
with (w / 'mmap.csv').open() as stream:
    rows = list(csv.DictReader(stream))
columns = list(rows[0])
for row in rows:
    row['detail'] += '; current_mmap_measurement_only; matching_L1_number7_native_and_compiled_guests'
with (w / 'batch.csv').open() as stream:
    batch = list(csv.DictReader(stream))
for row in batch:
    if row['check'].startswith('earlier_'):
        continue
    values = dict(kind='fresh finite credential batch', run='batch', metric=row['check'], value=row['value'],
                  detail=row['unit'] + '; evidence=' + row['evidence'] + '; matching_L1_number6_guests; no_cross_image_speed_comparison')
    rows.append({k: values.get(k, '') for k in columns})
for metric, value in [('all_current_KVM_boots', 9), ('all_current_native_comparisons', 168),
                      ('fresh_original_credential_roots_admitted', 7)]:
    values = dict(kind='combined summary', metric=metric, value=value,
                  detail='six mmap boots and three credential boots; separate images and native oracles')
    rows.append({k: values.get(k, '') for k in columns})
assert sum(int(v['value']) for v in batch if v['check'] == 'native_comparisons') == 15
assert sum(int(v['value']) for v in rows if v['kind'] == 'summary' and v['metric'] == 'native_stdout_comparisons') == 153
for run_name in ['priced-1', 'priced-2']:
    uniform = min((v for v in rows if v['kind'] == 'joint completion' and v['run'] == run_name
                   and v['arm'] == 'compiled' and v['cell'] in ['unchanged', 'eager']
                   and v['metric'] == 'median_ns'), key=lambda v: float(v['value']))['cell']
    row = next(v for v in rows if v['kind'] == 'mixed comparison' and v['run'] == run_name
               and v['metric'] == 'paired_ratio_median' and v['baseline'] == uniform)
    gain = dict(kind='current per-process benefit', run=run_name, arm='compiled', cell='per-process',
                baseline=uniform, metric='paired_completion_gain_percent', value=100*(1-float(row['value'])),
                low=100*(1-float(row['high'])), high=100*(1-float(row['low'])),
                detail='32 matched blocks; 95pct paired bootstrap interval; faster uniform compiled version; L1 number7 only')
    rows.append({k: gain.get(k, '') for k in columns})
    print(json.dumps(dict(run=run_name, faster_uniform=uniform, ratio=float(row['value']),
                          low=float(row['low']), high=float(row['high']))))
with a.out.open('w') as stream:
    writer = csv.DictWriter(stream, columns, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
assert a.out.stat().st_size < 1_000_000

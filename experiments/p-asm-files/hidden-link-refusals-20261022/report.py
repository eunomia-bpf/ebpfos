#!/usr/bin/env python3
"""Extract compact coverage and diagnostic evidence from the retained run."""
from pathlib import Path
import csv
import json
import sys

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/p-hidden-link-refusals-20261022'
OUT = Path(__file__).resolve().parent
summary = json.loads((RAW / 'measurement-summary.json').read_text())
metrics = summary['metrics']
rows = []
def add(kind, function='', before='', after='', detail='', evidence=''):
    rows.append(dict(kind=kind, function=function, before=before, after=after,
                     detail=detail, evidence=evidence))
for metric in ['closure_complete', 'named']:
    add('baseline_refresh', metric, metrics['retained'][metric], metrics['before'][metric],
        'Retained headline versus current-artifact paired baseline', 'before/verdicts.json')
    add('whole_image', metric, metrics['before'][metric], metrics['after'][metric],
        'Incremental source-data linkage batch', 'measurement-summary.json')
for name in summary['gains']:
    add('closure_gain', name, 0, 1)
for name in summary['losses']:
    add('closure_loss', name, 1, 0)
for arm in ['before', 'after']:
    for category, count in metrics[arm]['stops'].items():
        add('stop_count', category, after=count, detail=arm, evidence=arm+'/verdicts.json')
paired = {arm: {row['function']: row for row in json.loads((RAW / arm / 'verdicts.json').read_text())}
          for arm in ['before', 'after']}
for name in sorted(paired['before']):
    a, b = paired['before'][name], paired['after'][name]
    def verdict(row):
        return ('rc='+str(row['rc'])) if 'rc' in row else row.get('verification', '')
    add('paired_root', name, verdict(a), verdict(b),
        b.get('load_verifier_message') or b.get('verifier_message') or '', 'after/verdicts.json')
for row in json.loads((RAW / 'census.json').read_text()):
    add('masked_diagnostic', row['function'], row['old_message'], row['actual_message'],
        'structurally closed' if row['closed'] else 'closure remains unavailable', row['log'])
for row in json.loads((RAW / 'baseline-correction.json').read_text()):
    add('baseline_closure_removed', row['function'], 1, 0, row['detail'], 'before/verdicts.json')
for name in json.loads((RAW / 'baseline-gains.json').read_text()):
    add('baseline_closure_added', name, 0, 1, evidence='before/verdicts.json')
for row in json.loads((RAW / 'retained-closure-extraction-summary.json').read_text()):
    add('unchanged_function_ir', row['function'], 1, row['unchanged_instructions'],
        'C++ extractor preserves retained root instructions and internal direct callees',
        'retained-closure-extraction-summary.json')
for row in json.loads((RAW / 'graph-summary.json').read_text()):
    add('differential' if not row.get('load_only') else 'fixture_load', row['function'],
        after=row['cases'], detail=json.dumps(row, sort_keys=True), evidence='graph-'+row['mode'])
for row in json.loads((RAW / 'diagnostic-controls.json').read_text()):
    add('retained_log_control', row['function'], after=row['pass_'], detail=row['message'])
for row in json.loads((RAW / 'stream-control/summary.json').read_text()):
    add('merged_stream_control', row['arm'], after=row['return_code'], detail=row['last_line'],
        evidence='stream-control/'+row['arm']+'.log')
for name in ['before', 'late-preparation-after', 'cohort-after', 'retained-root-only-after', 'after']:
    count = len(list((RAW/name/'partial').glob('*.json')))
    add('fresh_kvm_loads', name, after=count, detail='Superseded overlapping attempt excluded')
add('compiler', after='LLVM 18.1.3')
add('coverage_image', after='Linux 7.1.8 #10', detail='Legacy MAX_SUBPROGS=2048; upstream-stock admission remains open')
add('execution_image', after='Linux 7.1.8 #6', detail='BPF execution; separate native oracle on canonical #10')
add('installed_compiler_control', after=json.loads((RAW/'installed-integration.json').read_text())['fixture_linked_bitcode_identical'],
    detail='Installed and frozen compilers produce identical linked fixture bitcode')
with (OUT/'comparison.csv').open('w') as stream:
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader(); writer.writerows(rows)
assert (OUT/'comparison.csv').stat().st_size <= 1_000_000
before, after = metrics['before'], metrics['after']
gain = after['closure_complete'] - before['closure_complete']
losses = len(summary['losses'])
text = (f"Fixed buffered linker diagnostics, exposing 141 masked duplicate-data refusals; the existing source-data linkage rule preserves 27 retained LLVM bodies and moves 12 closed roots beyond that refusal. Across 698 paired relinks, complete closures rise **{before['closure_complete']:,}→{after['closure_complete']:,} ({gain:+})**, with {losses} losses and {after['named']:,} admitted bodies; 15,341/20,965 image functions remain compiled. Baseline refresh separately corrects the retained 3,264 headline downward by 44. Separate native/eBPF KVM runs match 4,096 one-region memblock cases, including all 120 controlled bytes. Coverage uses Linux 7.1.8 #10 with its legacy subprogram limit; upstream-stock admission remains open. [CSV](comparison.csv); raw: `results/p-hidden-link-refusals-20261022/`.\n")
(OUT/'analysis.md').write_text(text)
print(len(rows), 'rows;', (OUT/'comparison.csv').stat().st_size, 'bytes')

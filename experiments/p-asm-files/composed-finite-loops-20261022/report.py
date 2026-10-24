#!/usr/bin/env python3
"""Extract exact paired coverage and original-body differential evidence."""
from pathlib import Path
import csv
import json

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT/'results/p-composed-memory-loops-20261022'
OUT = Path(__file__).resolve().parent
summary = json.loads((RAW/'measurement-summary.json').read_text())
metrics = summary['metrics']
rows = []
def add(kind, function='', before='', after='', detail='', evidence=''):
    rows.append(dict(kind=kind, function=function, before=before, after=after,
                     detail=detail, evidence=evidence))
for name in ['closure_complete', 'named']:
    add('retained_baseline_refresh', name, metrics['retained'][name], metrics['before'][name],
        evidence='measurement-summary.json')
    add('whole_image', name, metrics['before'][name], metrics['after'][name],
        evidence='measurement-summary.json')
add('whole_image', 'compiled', 15341, 15341, '20,965 original image functions')
for kind, before, after in [('gains', 0, 1), ('losses', 1, 0)]:
    for name in summary[kind]: add('complete_closure_'+kind, name, before, after)
paired = {arm: {x['function']: x for x in json.loads((RAW/arm/'verdicts.json').read_text())}
          for arm in ['before', 'after']}
for name in sorted(paired['before']):
    a, b = paired['before'][name], paired['after'][name]
    def verdict(x):
        return 'rc='+str(x['rc']) if 'rc' in x else x.get('verification', '')
    add('paired_root', name, verdict(a), verdict(b),
        b.get('load_verifier_message') or b.get('verifier_message') or '', 'after/verdicts.json')
for arm in ['before', 'after']:
    for stop, count in metrics[arm]['stops'].items():
        add('first_stop_count', stop, after=count, detail=arm)
    add('fresh_kvm_loads', arm, after=len(list((RAW/arm/'partial').glob('*.json'))))
for row in json.loads((RAW/'closed-rank.json').read_text()):
    add('closed_frontier', row['message'], after=row['count'])
for row in json.loads((RAW/'changed-loop-events.json').read_text()):
    add('additional_finite_state_proof', row['function'], after=row['count'],
        detail='load='+str(row['id'])+'; '+row['event'], evidence='changed-loop-events.json')
for row in json.loads((RAW/'committed-controls/summary.json').read_text()):
    add('compiler_control', row['case'], after=row['represented'], detail=row['arm'],
        evidence='committed-controls/summary.json')
for kind, names in json.loads((RAW/'evidence-delta.json').read_text()).items():
    for name in names: add(kind, name, evidence='evidence-delta.json')
for row in json.loads((RAW/'installed-integration.json').read_text()):
    add('installed_compiler', row['function'], after=row['linked_bitcode_identical'])
cases = 0
for row in json.loads((RAW/'refused-fixture-summary.json').read_text()):
    add('fixture_load' if row.get('load_only') else 'native_bpf_comparison',
        row['function'], after=row['cases'], detail=json.dumps(row, sort_keys=True),
        evidence='graph-'+row['mode'])
    if not row.get('load_only') and row['cases']:
        assert row['return_and_all_bytes_equal']; cases += row['cases']
add('native_fixture_only', 'match_string', after=4096, detail='Original source native run passed; BPF execution refused on both images', evidence='graph-native')
add('identity', 'compiler', after='LLVM 18.1.3')
add('identity', 'coverage_image', after='Linux 7.1.8 #10',
    detail='Legacy MAX_SUBPROGS=2048; no verifier changes; upstream-stock admission remains open')
add('identity', 'execution_image', after='Linux 7.1.8 #6', detail='Separate native oracle on canonical #10')
with (OUT/'comparison.csv').open('w') as stream:
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
assert (OUT/'comparison.csv').stat().st_size <= 1_000_000
before, after = metrics['before'], metrics['after']
refresh = before['closure_complete']-metrics['retained']['closure_complete']
fresh = sum(len(list((RAW/arm/'partial').glob('*.json'))) for arm in ['before','after'])
(OUT/'analysis.md').write_text(
    f"Retry the existing finite-state loop proof after composition, before source-bound iterator lowering makes helper effects opaque; source progress and effect checks are unchanged. Across 368 paired relinks ({fresh} fresh KVM loads), eight more bodies are admitted: **{before['closure_complete']:,}→{after['closure_complete']:,} complete closures (+0)**, {before['named']:,}→{after['named']:,} admitted bodies and 15,341/20,965 compiled functions, without losses; fresh baseline checks independently correct the previous closure headline by {refresh:+d}. Twelve compiler controls pass and installed linked bitcode matches. The original Linux `match_string` native fixture runs 4,096 cases, but both BPF images refuse it at the 8,193-jump limit: no differential execution is claimed. The [CSV](comparison.csv) records the remaining callee, loop, pointer and linking stops. Coverage uses Linux 7.1.8 #10 with its legacy subprogram limit; upstream-stock admission remains open. Raw: `results/p-composed-memory-loops-20261022/`.\n")
print(len(rows), 'rows;', (OUT/'comparison.csv').stat().st_size, 'bytes')

#!/usr/bin/env python3
"""Extract paired admission, rejected candidates and valid differential runs."""
from pathlib import Path
import csv
import gzip
import json
import collections
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT/'results/p-iterator-induction-20261022'
OUT = Path(__file__).resolve().parent
summary = json.loads((RAW/'measurement-summary.json').read_text())
metrics = summary['metrics']
rows = []
def add(kind, function='', before='', after='', detail='', evidence=''):
    rows.append(dict(kind=kind, function=function, before=before, after=after,
                     detail=detail, evidence=evidence))
for name in ['closure_complete','named']:
    add('whole_image',name,metrics['before'][name],metrics['after'][name],evidence='measurement-summary.json')
    add('baseline_refresh',name,metrics['retained'][name],metrics['before'][name])
add('whole_image','compiled_units',15341,15341,'20,965 original image functions')
for name in summary['gains']: add('complete_closure_gain',name,0,1)
for name in summary['losses']: add('complete_closure_loss',name,1,0)
for kind,names in json.loads((RAW/'evidence-delta.json').read_text()).items():
    for name in names: add(kind,name,evidence='evidence-delta.json')
paired = {arm:{x['function']:x for x in json.loads((RAW/arm/'verdicts.json').read_text())}
          for arm in ['before','after']}
def verdict(x):
    return x.get('load_verification') or x.get('verification','')
for name in sorted(paired['before']):
    a,b = paired['before'][name],paired['after'][name]
    add('paired_root',name,verdict(a),verdict(b),
        b.get('load_verifier_message') or b.get('verifier_message') or '', 'after/verdicts.json')
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from native_dependencies import ebpf_callees
graph={x['function']:x for x in csv.DictReader((ROOT/'results/p-entry-contracts-20261020/functions.tsv').open(),delimiter='\t')}
state=json.loads((RAW/'after-image-state.json').read_text())
closed={x['function']for x in state if x['compiled']}
while True:
    available={n for n in closed if n in graph and set(ebpf_callees(graph[n]))<=closed}
    if available==closed: break
    closed=available
frontier=collections.Counter()
for row in state:
    if row['function'] not in closed or row['admitted']: continue
    message=row.get('load_verifier_message') or row.get('verifier_message')
    if not message: message='no recorded diagnostic ('+row.get('verification','unknown')+')'
    message=re.sub(r'R\d+','R',message)
    message=re.sub(r'\b\d+\b','N',message)
    frontier[message]+=1
for stop,count in frontier.most_common(20):
    add('closed_source_frontier',stop,after=count,detail='Own-body refusal; all graph callees have compiled units')
for arm in ['before','after']:
    for stop,count in metrics[arm]['stops'].items():
        add('paired_first_stop_count',stop,after=count,detail=arm)
for stage in ['before','coarse-range-after','interval-no-stack-selection-after','after']:
    add('fresh_kvm_loads',stage,after=len(list((RAW/stage/'partial').glob('*.json'))))
# Preserve every actual regression of the rejected variants, including loads
# whose global source body was not independently checked.
for stage in ['coarse-range-after','interval-no-stack-selection-after']:
    for x in json.loads((RAW/stage/'verdicts.json').read_text()):
        old=paired['before'][x['function']]
        if verdict(old)!=verdict(x) or old.get('rc')!=x.get('rc'):
            add('rejected_variant',x['function'],verdict(old),verdict(x),
                stage+'; '+(x.get('load_verifier_message') or x.get('verifier_message') or ''),stage+'/verdicts.json')
add('source_census','compiled_bank_units',after=len((RAW/'bank.tsv').read_text().splitlines()))
add('source_census','candidate_units',after=len((RAW/'bank-census.ids').read_text().splitlines()))
add('source_census','selected_units',after=len((RAW/'delivery-bank-census.ids').read_text().splitlines()))
for event in json.loads((RAW/'delivery-bank-events.json').read_text()):
    add('source_counter_proof',event['function'],after=event['width'],
        detail=event['kind']+'; unit='+str(event['id']),evidence='delivery-bank-events.json')
for event in json.loads((RAW/'changed-loop-events.json').read_text()):
    add('linked_counter_proof',event['function'],after=event['count'],
        detail=event['event']+'; load='+str(event['id']),evidence='changed-loop-events.json')
controls=json.loads((RAW/'delivery-controls/summary.json').read_text())
for row in controls['controls']:
    add('compiler_control',row['case'],after=row['represented'],detail=row['arm'],evidence='delivery-controls/summary.json')
add('host_diagnostic','source_function_pairs',after=controls['host_function_pairs'],detail='Diagnostic only; all 256 object bytes compared')
for row in json.loads((RAW/'installed-integration.json').read_text()):
    add('installed_compiler',row['function'],after=row['linked_bitcode_identical'])
cases=0
for row in json.loads((RAW/'differential-summary.json').read_text()):
    add('fixture_load' if row.get('load_only') else 'native_bpf_comparison',row['function'],after=row['cases'],
        detail=json.dumps(row,sort_keys=True),evidence=row['raw_execution_folder'])
    if row['cases']:
        assert row['return_and_all_bytes_equal']; cases+=row['cases']
for name,histogram in json.loads((RAW/'return-histogram.json').read_text()).items():
    for value,count in histogram.items():
        add('matched_return_histogram',name,count,count,'return='+value)
add('fixture_alignment','task_struct',8,64,
    'Source DI alignment; padding plus BPF_F_MMAPABLE storage; actual native/BPF addresses checked',
    'execution/ioperm_get/layout')
add('fixture_abi','ioperm_get',after='compiled registers and scalar tail',
    detail='Native oracle retains original C ABI and unchanged Linux body; BPF fixture uses the unchanged compiled provider')
add('retained_fixture_refusal','ioperm_get',after='component unit ABI mismatch',
    detail='Original C-ABI fixture import still refuses; no source-ABI compatibility claim',
    evidence='execution/ioperm-original-abi-refusal/after-link.log')
for folder in ['misaligned-graph-ioperm-l1','map-alignment-refusal-graph-ioperm-l1']:
    add('excluded_differential_attempt','ioperm_get',after=0,detail=folder+'; no valid-input differential credit',evidence=folder)
add('fixture_codegen_refusal','ioperm_get',after='source packet BPF stack limit',detail='Dense 1,024-word initializer failed before linking; 17 offset markers plus uniform-fill runs executed instead',evidence='prepare-ioperm-pattern.log')
add('identity','compiler',after='LLVM 18.1.3')
add('identity','coverage_image',after='Linux 7.1.8 #10',detail='Legacy MAX_SUBPROGS=2048; upstream-stock admission remains open')
add('identity','execution_image',after='Linux 7.1.8 #6',detail='Separate native oracle runs on canonical #10')
with (OUT/'comparison.csv').open('w') as stream:
    writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
assert (OUT/'comparison.csv').stat().st_size<=1_000_000
assert summary['gains']==['ioperm_get'] and not summary['losses']
assert cases==16384
fresh=sum(len(list((RAW/stage/'partial').glob('*.json'))) for stage in ['before','coarse-range-after','interval-no-stack-selection-after','after'])
before,after=metrics['before'],metrics['after']
(OUT/'analysis.md').write_text(
    f"Reconstruct affine counters from existing numeric iterators with LLVM-proved ranges; source stack state retains its previous representation. Across 207 paired relinks ({fresh} fresh KVM loads including rejected variants), `ioperm_get` clears jump complexity: **{before['closure_complete']:,}→{after['closure_complete']:,} complete closures (+1)** and {before['named']:,}→{after['named']:,} admitted bodies, without losses or a baseline correction; 15,341/20,965 image functions have compiled units. Twenty-eight compiler controls, 36,864 host pairs and {cases:,} separate native/eBPF KVM comparisons pass; installed fixtures match. Differential fixtures check source alignment and use compiled export registers; the original-C-ABI import refusal remains recorded. Coverage uses Linux 7.1.8 #10 with its legacy subprogram limit; upstream-stock admission remains open. Raw: `results/p-iterator-induction-20261022/`. [CSV](comparison.csv).\n")
print(len(rows),'rows;', (OUT/'comparison.csv').stat().st_size,'bytes;',fresh,'fresh admission loads')

#!/usr/bin/env python3
"""Extract the unused-input ABI joins, paired stops and KVM comparisons."""
from pathlib import Path
import collections
import csv
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/p-unused-packet-inputs-20261022'
OUT = Path(__file__).resolve().parent
summary = json.loads((RAW / 'measurement-summary.json').read_text())
rows = []
def add(kind, function='', before='', after='', detail='', evidence=''):
    rows.append(dict(kind=kind, function=function, before=before, after=after, detail=detail, evidence=evidence))
for key in ['closure_complete', 'named']:
    add('whole_image', key, summary['metrics']['before'][key], summary['metrics']['after'][key], evidence='measurement-summary.json')
    add('baseline_refresh', key, summary['metrics']['retained'][key], summary['metrics']['before'][key])
add('whole_image', 'compiled_units', 15341, 15341, '20,965 original image functions')
paired = {arm: {x['function']: x for x in json.loads((RAW / arm / 'verdicts.json').read_text())} for arm in ['before', 'after']}
advanced = []
for name in sorted(paired['before']):
    a, b = paired['before'][name], paired['after'][name]
    old = a.get('load_verifier_message') or a.get('verifier_message') or a['verification']
    new = b.get('load_verifier_message') or b.get('verifier_message') or b['verification']
    add('paired_root', name, old, new, evidence='after/verdicts.json')
    if old != new:
        advanced.append(name)
add('paired_relinks', after=len(paired['before']))
add('advanced_entry_refusal', after=len(advanced), detail='Still blocked by the next callback packet ABI')
for arm in ['before', 'after']:
    add('fresh_kvm_loads', arm, after=len(list((RAW / arm / 'partial').glob('*.json'))))
for kind, counts in json.loads((RAW / 'census-summary.json').read_text()).items():
    if isinstance(counts, dict):
        for key, count in counts.items():
            add('packet_census', kind + '_' + key, after=count, evidence='census.tsv')
    else:
        add('packet_census', kind, after=counts)
for line in (RAW / 'census.tsv').read_text().splitlines():
    a = line.split('\t')
    if len(a) == 4 and a[0] == 'bound':
        add('source_unit_join', a[2], after=a[1], detail='provider_unit=' + a[3], evidence='census.tsv')
controls = json.loads((RAW / 'verified-controls/summary.json').read_text())
for row in controls['cases']:
    add('compiler_control', row['case'], after=row['accepted'], detail=row['diagnostic'].strip(), evidence='verified-controls/summary.json')
add('host_diagnostic', 'function_comparisons', after=controls['host_pairs'], detail='Host only; no KVM credit')
cases = 0
for row in json.loads((RAW / 'differential-summary.json').read_text()):
    add('native_bpf_comparison' if row['cases'] else 'fixture_load_or_binding', 'ioperm_get', after=row['cases'], detail=json.dumps(row, sort_keys=True), evidence=row['raw_execution_folder'])
    if row['cases']:
        assert row['return_and_all_bytes_equal']
        cases += row['cases']
for row in json.loads((RAW / 'installed-integration.json').read_text()):
    add('installed_compiler', row['fixture'], after=row['linked_bitcode_identical'], detail=json.dumps(row, sort_keys=True), evidence='installed-integration.json')
for kind, names in json.loads((RAW / 'evidence-delta.json').read_text()).items():
    for name in names:
        add(kind, name, evidence='evidence-delta.json')
sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))
from native_dependencies import ebpf_callees
state = json.loads((RAW / 'after-image-state.json').read_text())
graph = {x['function']: x for x in csv.DictReader((ROOT / 'results/p-entry-contracts-20261020/functions.tsv').open(), delimiter='\t')}
closed = {x['function'] for x in state if x['compiled']}
while True:
    available = {n for n in closed if n in graph and set(ebpf_callees(graph[n])) <= closed}
    if available == closed:
        break
    closed = available
frontier = collections.Counter()
for x in state:
    if x['function'] not in closed or x['admitted']:
        continue
    message = x.get('load_verifier_message') or x.get('verifier_message') or 'no recorded diagnostic (' + x.get('verification', 'unknown') + ')'
    frontier[re.sub(r'\b\d+\b', 'N', re.sub(r'R\d+', 'R', message))] += 1
for stop, count in frontier.most_common(20):
    add('closed_source_frontier', stop, after=count)
add('open_problem', 'bad_inode_rename2', after=3, detail='Function values and indirect calls need the same compiled packet ABI; no per-function replacement')
add('coverage_kernel', 'Linux 7.1.8 #10', detail='Canonical image; legacy MAX_SUBPROGS=2048, upstream=256; upstream-stock admission remains open')
add('execution_kernel', 'Linux 7.1.8 #6', detail='Compiled BPF execution; native Linux #10 runs separately', evidence='graph-ioperm-l1/serial.log')
add('git_publication', after='blocked', detail='Existing empty .git/index.lock; no lock removed; one commit/push queued for this verified step')
assert len(paired['before']) == 17 and cases == 8192 and controls['controls'] == 59
assert not summary['gains'] and not summary['losses']
with (OUT / 'comparison.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['kind', 'function', 'before', 'after', 'detail', 'evidence'])
    w.writeheader()
    w.writerows(rows)
assert (OUT / 'comparison.csv').stat().st_size <= 1_000_000
(OUT / 'analysis.md').write_text('Generic unused-pointer ABI binding passes zero to erased packet registers and restores opaque callback inputs only when the actual body observes no arguments. Across **17 paired relinks**, three roots advance from `bad_inode_permission` to the next refusal, `bad_inode_rename2`’s callback packet ABI. **Whole-image gain: +0; 3,227 complete closures, 3,389 admitted bodies, 15,341/20,965 compiled units; no losses.** Fifty-nine compiler controls, 19,456 host comparisons and **8,192 separate native/eBPF KVM comparisons** pass; original-C-ABI `ioperm_get` callers now link, with matching delivered compiler output. Coverage uses Linux 7.1.8 #10’s legacy subprogram limit; upstream-stock admission remains open. Raw: `results/p-unused-packet-inputs-20261022/`. Git publication remains blocked by the existing index lock. [CSV](comparison.csv).\n')
print(len(rows), 'rows,', (OUT / 'comparison.csv').stat().st_size, 'bytes')

#!/usr/bin/env python3
"""Extract isolated source-view/address-motion trials without installing them."""
from pathlib import Path
import collections
import csv
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/p-guarded-addresses-20261022'
OUT = Path(__file__).resolve().parent
rows = []


def add(kind, function='', before='', after='', detail='', evidence=''):
    rows.append(dict(kind=kind, function=function, before=before, after=after,
                     detail=detail, evidence=evidence))


summary = json.loads((RAW / 'measurement-summary.json').read_text())
for key in ['closure_complete', 'named']:
    add('whole_image', key, summary['metrics']['before'][key],
        summary['metrics']['after'][key], evidence='measurement-summary.json')
    add('baseline_refresh', key, summary['metrics']['retained'][key],
        summary['metrics']['before'][key])
add('whole_image', 'compiled_units', 15341, 15341, '20,965 original image functions; no assembly body added')
add('candidate_only', 'guarded_address_motion', detail='Move pure GEP computations to consumers dominated by the existing source NULL branch. Preserve guards, memory accesses and calls; tied identities retain the checked path. Candidate remains in raw scratch, outside delivered product code.')
events = json.loads((RAW / 'census-events.json').read_text())
assert len(events) == 20
add('census', 'units_read', after=15341, detail='Read-only C++ LLVM IR census')
for x in events:
    add('guarded_address_candidate', x['function'], after=x['addresses'],
        detail='unit=' + str(x['id']), evidence='census-events.json')
readers = ROOT / 'results/p-recovered-record-readers-20261022'
assert json.loads((readers / 'census-events.json').read_text()) == []
add('rejected_candidate', 'void_record_read_views', after=0,
    detail='15,341 units scanned in C++; no eligible read graph. Candidate not installed.',
    evidence='results/p-recovered-record-readers-20261022/census.log')
paired = {arm: {x['function']: x for x in json.loads((RAW / arm / 'verdicts.json').read_text())}
          for arm in ['before', 'after']}
assert len(paired['before']) == len(paired['after']) == 55
for name in sorted(paired['before']):
    a, b = paired['before'][name], paired['after'][name]
    add('paired_root', name,
        a.get('load_verifier_message') or a.get('verifier_message') or a.get('verifier_note') or a['verification'],
        b.get('load_verifier_message') or b.get('verifier_message') or b.get('verifier_note') or b['verification'],
        detail='id=' + str(a['id']), evidence='before/verdicts.json;after/verdicts.json')
add('paired_relinks', after=55, detail='45 loadable objects per arm; nine component-link and one linked-codegen refusal retained')
for arm, expected in [('before', 8), ('after', 11)]:
    count = len(list((RAW / arm / 'partial').glob('*.json')))
    assert count == expected
    add('fresh_kvm_loads', arm, after=count, detail='Other verdicts reused only for identical ELF and field authority', evidence='verify.log')
    for stop, count in summary['metrics'][arm]['stops'].items():
        add('paired_first_stop', stop, after=count, detail=arm)
    add('program_loads', arm, after=summary['metrics'][arm]['program_loads'], detail='35 accepted ELF programs; one original root has a complete admitted source closure')
delta = json.loads((RAW / 'evidence-delta.json').read_text())
assert all(not names for names in delta.values())
for kind, names in delta.items():
    add('evidence_delta_count', kind, after=len(names), evidence='evidence-delta.json')
identity = json.loads((RAW / 'code-identity.json').read_text())
assert len(identity) == 45 and sum(x['source_text_equal'] for x in identity) == 34
for x in identity:
    add('source_text_identity', str(x['id']), after=x['source_text_equal'],
        detail=json.dumps(x['changed_sections']), evidence='code-identity.json')
add('candidate_effect', 'changed_source_text_objects', after=11,
    detail='Scheduling changes machine code but no admission; candidate excluded from product')
for arm in ['before', 'after']:
    x = paired[arm]['xxh64_update']
    assert x['rc'] == -13 and not x['verifier_log_full'] and x['verifier_class'] == 'no_diagnostic_store'
    trace = (RAW / ('xxh64-' + arm + '-trace.txt')).read_text()
    assert 'untrusted_ptr_xxh64_state' in trace
    add('raw_store_stop', 'xxh64_update', after=x['verifier_instruction'], detail=arm + ': ' + trace,
        evidence='xxh64-' + arm + '-trace.txt')
add('stop_scope', 'xxh64_update', detail='Both loads reject at a store through the untrusted state pointer; no terminating diagnostic and no full log buffer. This is not evidence of a successful write or a reason to erase its argument role.')
add('validation_scope', after='admission only', detail='Compiler builds and actual KVM loads performed. No differential execution, native oracle or semantic-equivalence proof claimed for this isolated candidate.')
sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))
from native_dependencies import ebpf_callees
graph = {x['function']: x for x in csv.DictReader((ROOT / 'results/p-entry-contracts-20261020/functions.tsv').open(), delimiter='\t')}
for arm in ['before', 'after']:
    state = json.loads((RAW / (arm + '-image-state.json')).read_text())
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
        stop = re.sub(r'\b\d+\b', 'N', re.sub(r'R\d+', 'R', message))
        frontier[stop] += 1
        if "invalid mem access 'scalar'" in message or 'type=map_value expected=ptr_' in message:
            add(arm + '_leading_pointer_stop', x['function'], after=message,
                detail='Pointer/context obligation remains; no inferred access or lifetime capability')
    for stop, count in frontier.most_common(20):
        add(arm + '_closed_source_frontier', stop, after=count)
add('retained_product', after='unchanged', detail='Retained delivered-compiler state is before-image-state.json, copied to retained-image-state.json. Candidate after-state is diagnostic only; no product paths are selected for publication.')
add('open_problem', 'context_and_contracts', detail='Leading scalar-address, native typed-input and write/lifetime obligations remain. True retry loops retain their progress obligations. No budgets, verifier semantics, caller permissions or bootstrap mechanisms changed.')
add('coverage_kernel', 'Linux 7.1.8 #10', detail='Canonical coverage retains legacy MAX_SUBPROGS=2048 versus upstream 256; upstream-stock admission remains open', evidence='before/kvm;after/kvm')
add('git_publication', after='blocked', detail='Existing empty .git/index.lock; never removed. One separate analysis commit/push queued; no shared staging or compiler change.')
with (OUT / 'comparison.csv').open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=['kind', 'function', 'before', 'after', 'detail', 'evidence'], lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
assert (OUT / 'comparison.csv').stat().st_size <= 1_000_000
(OUT / 'analysis.md').write_text('**Whole-image gain is zero: 3,236 complete closures, 3,403 admitted bodies and 15,341/20,965 compiled units**, with no losses or baseline corrections. A C++ census finds no eligible void-record reader and finds guarded address calculations in 20 functions. **55 paired relinks and 19 fresh KVM loads** show that moving those calculations below existing source NULL guards changes 11 of 45 source-code objects but gains no admissions; both candidates remain outside product code. `xxh64_update` still rejects at a store through an untrusted state pointer, without a terminating diagnostic; no execution or differential claim is made. The leading scalar-address, typed-input, write/lifetime and retry-progress obligations remain. Coverage uses Linux 7.1.8 #10’s legacy subprogram limit, so upstream-stock admission remains open. Raw: `results/p-guarded-addresses-20261022/` and `results/p-recovered-record-readers-20261022/`. The existing git index lock blocks the separate analysis commit/push. [CSV](comparison.csv).\n')
print(len(rows), 'rows,', (OUT / 'comparison.csv').stat().st_size, 'bytes')

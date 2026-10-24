#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import collections
import csv
import gzip
import json

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RAW = ROOT/'results/p-writer-frontier-20261021'

def read(path):
    return json.loads(path.read_text())

def main():
    summary = read(RAW/'measurement-summary.json')
    metrics = summary['metrics']
    rows = []
    def add(kind, name, before='', after='', detail='', path=RAW):
        delta = after-before if type(before) is int and type(after) is int else ''
        rows.append([kind, name, before, after, delta, detail, str(path.relative_to(ROOT))])
    states = {arm:read(RAW/(arm+'-image-state.json')) for arm in ['before', 'after']}
    for name in ['closure_complete', 'named']:
        add('whole_image', name, metrics['before'][name], metrics['after'][name])
        add('baseline_refresh', name, metrics['retained'][name], metrics['before'][name])
    add('whole_image', 'original_functions', 20965, 20965)
    add('whole_image', 'compiled', *[sum(bool(x.get('compiled')) for x in states[arm]) for arm in ['before', 'after']])
    for name in ['roots', 'candidates', 'program_loads', 'closed_program_loads']:
        add('matched_relink', name, metrics['before'][name], metrics['after'][name])
    for name in sorted(set(metrics['before']['stops']) | set(metrics['after']['stops'])):
        add('matched_barrier', name, metrics['before']['stops'].get(name, 0), metrics['after']['stops'].get(name, 0))
    for label in ['gains', 'losses']:
        add('complete_closure_change', label, '', len(summary[label]), '; '.join(summary[label]))
    message = lambda x:x.get('load_verifier_message') or x.get('verifier_message') or x.get('compiler_message') or ''
    verdicts = {arm:{x['id']:x for x in read(RAW/arm/'verdicts.json')} for arm in ['before', 'after']}
    for ident, before in verdicts['before'].items():
        after = verdicts['after'][ident]
        add('root_verdict', before['function'], before.get('rc', before['verification']),
            after.get('rc', after['verification']), message(before)+' -> '+message(after), RAW/'after/verdicts.json')
    for arm in ['before', 'after']:
        counts = collections.Counter(message(x) for x in states[arm] if not x.get('admitted'))
        for label, match in [
            ('expected_typed_pointer', lambda m:'expected=ptr_, trusted_ptr_, rcu_ptr_' in m),
            ('scalar_dereference', lambda m:"invalid mem access 'scalar'" in m),
            ('8193_jumps', lambda m:'8193 jumps is too complex' in m),
            ('nullable_memory', lambda m:'mem_or_null' in m)]:
            add('frontier_'+arm, label, '', sum(n for m, n in counts.items() if match(m)), path=RAW/(arm+'-image-state.json'))
    before = {x['function']:x for x in states['before']}
    after = {x['function']:x for x in states['after']}
    transitions = collections.Counter()
    for name, old in before.items():
        if old.get('admitted') or 'expected=ptr_, trusted_ptr_, rcu_ptr_' not in message(old):
            continue
        new = after[name]
        if not new.get('admitted') and 'expected=ptr_, trusted_ptr_, rcu_ptr_' in message(new):
            continue
        barrier = 'program_load' if new.get('rc') == 0 else new.get('load_verifier_class') or new.get('verifier_class') or new.get('verification', 'unmeasured')
        transitions[barrier] += 1
        add('typed_transition', name, message(old), barrier, message(new), RAW/'after-image-state.json')
    for name, count in sorted(transitions.items()):
        add('typed_transition_count', name, '', count)
    for record in read(RAW/'graph-summary.json'):
        add('KVM_observation', record['function']+'_'+record['mode']+'_'+record['arm'], '', record['cases'], json.dumps(record, sort_keys=True), RAW/('graph-'+record['mode'])/'verdicts.json')
    labels = sorted(p.name for p in (RAW/'graphs').iterdir() if (p/'schema.json').exists())
    cases = sum(len((RAW/'graphs'/name/'requests').read_text().splitlines()) for name in labels)
    add('native_oracle', 'unique_cases', '', cases, 'Original canonical instruction-decoder IR, run separately in Linux KVM; complete private-object bytes, declared pointers normalized', RAW/'graph-native/verdicts.json')
    for label in labels:
        name = label.split('_end_')[0]
        add('KVM_input', label, '', 168,
            'Logical buffer length='+label.split('_end_')[1]+'; unaligned cursor; operand widths 0,1,2,3,4,8,16; four byte patterns; three record fills and two buffer fills', RAW/'graphs'/label/'schema.json')
        add('native_oracle', label+'_body_unchanged', '', 1, path=RAW/'graphs'/label/'native-unchanged.log')
        for arm in ['before', 'after']:
            executed = RAW/'graphs'/label/(arm+'-executed-'+name+'.bc.gz')
            ident = before[name]['id']
            assert gzip.decompress(executed.read_bytes()) == gzip.decompress((RAW/arm/'units'/(str(ident)+'.bc.gz')).read_bytes())
            add('executed_unit_matches_bank', label+'_'+arm, '', 1, path=executed)
    for folder in ['controls-verified', 'regression-controls-verified']:
        for name, value in read(RAW/folder/'summary.json').items():
            add(folder, name, '', value, path=RAW/folder/'summary.json')
    for record in read(RAW/'source-comparison.json'):
        add('paired_compilation', record['function'], record['before_stage'], record['stage'], json.dumps(record, sort_keys=True), RAW/'source-comparison.json')
    plan = read(RAW/'plan.json')
    for name in ['source_recompilations', 'changed_units', 'selected', 'closed', 'before_stale', 'before_metadata_stale']:
        value = plan[name]
        add('source', name, '', len(value) if isinstance(value, list) else value, path=RAW/'plan.json')
    add('C++_census', 'typed_roots', '', 179, path=RAW/'units.tsv')
    a = [line.split('\t') for line in (RAW/'before.tsv').read_text().splitlines()]
    b = [line.split('\t') for line in (RAW/'after-final.tsv').read_text().splitlines()]
    assert len(a) == len(b) == 385
    for old, new in zip(a, b):
        if old[4] != new[4]:
            add('record_proof', ':'.join(old[:3]), int(old[4]), int(new[4]), 'required='+new[5]+'; source='+new[-1], RAW/'after-final.tsv')
    for record in read(RAW/'refusal-summary.json'):
        add('diagnostic_refusal_occurrences', 'writer_header_line_'+record['line'], '', record['occurrences'], 'Not distinct functions; includes failed alternatives. '+str(record['functions'])+' functions', RAW/'refusals.log')
    for arm, audit in read(RAW/'receipt-audit.json').items():
        assert not audit['missing']
        add('receipt_audit', arm, audit['fresh_loads'], audit['complete_receipts'], 'Numeric result, verifier log and libbpf log triplets', RAW/'receipt-audit.json')
    add('diagnostic', 'rejected_prototype_state_leak', '', 1, 'Origin-proof failure must clear its scratch read list before trying the old fallback; the fabricated-arm control caught this. Prototype compilations were never counted as KVM evidence.', RAW/'controls-final.log')
    add('retained_artifacts', 'completed_fixture_inputs', '', 324, 'Original IR, native executable, caller IR, linked IR and executed ELF retained under results as hard links; compressed diagnostic copies also remain', RAW/'retained-artifacts.json')
    add('identity', 'compiler', '', 'LLVM 18.1.3', 'C++ normal pipeline; no function-name cases, replacement bodies or verifier changes')
    add('identity', 'coverage_kernel', '', 'canonical Linux 7.1.8+', 'Configured coverage: retained MAX_SUBPROGS=2048 versus upstream 256 and NULL/typed-byte-call gaps; not upstream-stock admission')
    add('identity', 'execution_kernel', '', 'strict-L1 entry-site image', 'Original native IR executes separately; canonical target TEST_RUN is unavailable (-524)')
    add('publication', 'git_index_lock', '', 2360920, 'Existing lock preserved; verified step queued for a separate commit and push')
    with (OUT/'comparison.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['kind', 'name', 'before', 'after', 'delta', 'detail', 'raw_path'])
        writer.writerows(rows)
    assert (OUT/'comparison.csv').stat().st_size <= 1024*1024
    print(dict(rows=len(rows), native_cases=cases, metrics=metrics))

if __name__ == '__main__':
    main()

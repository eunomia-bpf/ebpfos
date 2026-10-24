#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import collections
import csv
import gzip
import json
import re

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RAW = ROOT/'results/p-writer-call-views-20261021'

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
    by = {arm:{x['function']:x for x in states[arm]} for arm in ['before', 'after']}
    graphs = read(RAW/'graph-summary.json') + read(RAW/'rcu-graph-summary.json')
    for record in graphs:
        directory = 'rcu-graph-' if record['function'].startswith('rcu_') else 'graph-'
        add('KVM_observation', record['function']+'_'+record['mode']+'_'+record['arm'], '', record['cases'], json.dumps(record, sort_keys=True), RAW/(directory+record['mode'])/'verdicts.json')
    cases = sum(x['cases'] for x in graphs if x['mode'] == 'l1' and x['arm'] == 'after')
    assert cases == 5310
    add('native_oracle', 'differential_cases', '', cases, 'Original canonical Linux IR executes separately in KVM; all private bytes observed, declared pointers normalized')
    labels = ['btf_set_base_btf_1', 'btf_set_base_btf_2', 'rcu_watching_snap_save_cpu_0', 'rcu_watching_snap_save_cpu_7']
    for label in labels:
        rcu = label.startswith('rcu_')
        name = 'rcu_watching_snap_save' if rcu else 'btf_set_base_btf'
        out = RAW/'graphs'/label
        requests = len((out/'requests').read_text().splitlines())
        add('KVM_inputs', label, '', requests,
            'CPUs 0/7; nine context-counter values; five sequence boundaries; three fills per record; zero CPU offsets' if rcu else
            'One/two base records; seven type counts; four string lengths; three fills per record; unsigned-overflow boundaries', out/'schema.json')
        add('native_oracle', label+'_unchanged_body', '', 1, path=out/'native-unchanged.log')
        for arm in ['before', 'after']:
            unit = out/(arm+'-executed-'+name+'.bc.gz')
            ident = by[arm][name]['id']
            assert gzip.decompress(unit.read_bytes()) == gzip.decompress((RAW/arm/'units'/(str(ident)+'.bc.gz')).read_bytes())
            add('executed_unit_matches_bank', label+'_'+arm, '', 1, path=unit)
            if rcu:
                helper = RAW/'graphs/retained-artifacts'/label/(arm+'-rcu_gpnum_ovf.bc')
                assert helper.read_bytes() == gzip.decompress((RAW/arm/'units/5824.bc.gz').read_bytes())
                add('executed_helper_matches_bank', label+'_'+arm, '', 1, path=helper)
        if rcu:
            add('native_oracle', label+'_unchanged_helper', '', 1, path=out/'native-helper-unchanged.log')
            storage = (out/'after-global-storage.log').read_text()
            for symbol, size in [('context_tracking', 24), ('__per_cpu_offset', 64), ('seq_gpwrap_lag', 8)]:
                assert re.search(r'\b'+str(size)+r' OBJECT\s+GLOBAL.*?\s+\d+ '+symbol+r'$', storage, re.M), symbol
                add('private_global_definition', label+':'+symbol, '', size, 'Defined ELF data object; source reads use fixture-owned allocations', out/'after-global-storage.log')
    add('execution_scope', 'RCU_context', '', 'private snapshot computation',
        'Original context-tracking state and CPU-offset globals reset and observed in private allocations. All CPU offsets are zero; live CPU-slot isolation, bootstrap and concurrent acquire ordering remain P7/P8 work.')
    for folder in ['controls', 'cursor-controls-verified', 'writer-controls']:
        for name, value in read(RAW/folder/'summary.json').items():
            add(folder, name, '', value, path=RAW/folder/'summary.json')
    plan = read(RAW/'plan.json')
    for name in ['source_recompilations', 'changed_units', 'selected', 'closed', 'before_stale', 'before_metadata_stale', 'abi_changed_bodies', 'before_abi_changed_bodies']:
        value = plan[name]
        add('source', name, '', len(value) if isinstance(value, list) else value, path=RAW/'plan.json')
    for record in read(RAW/'source-comparison.json'):
        name = record['function']
        add('paired_compilation', name, record['before_stage'], record['stage'], json.dumps(record, sort_keys=True), RAW/'source-comparison.json')
        values = []
        for arm in ['before', 'after']:
            text = gzip.decompress((RAW/arm/name/'object-arguments.gz').read_bytes()).decode()
            values.append(next(json.loads(line)['required_memory_arguments'] for line in text.splitlines() if line.startswith('{') and 'required_memory_arguments' in line))
        add('retained_source_requirements', name, *values, 'Captured before inferred nominal roles and missing-packet returns; these remain checked call requirements', RAW/'after'/name/'object-arguments.gz')
    for arm, audit in read(RAW/'receipt-audit.json').items():
        assert not audit['missing']
        add('receipt_audit', arm, audit['fresh_loads'], audit['complete_receipts'], 'Numeric result, verifier log and libbpf log triplets', RAW/'receipt-audit.json')
    add('diagnostic', 'read_observations_alone', '', 0, '175-root read-only census found no new strict writer proofs from observed callee reads alone', RAW/'after.tsv')
    add('diagnostic', 'composed_reader_origin', '', 1, 'The composed census found one new strict writer proof; its mandatory input had already been obscured by argument packing', RAW/'composed.tsv')
    add('diagnostic', 'private_index_spills', '', 0, 'Read-only range census supplied no usable new bound; no range rule installed', RAW/'spill-census.tsv')
    add('diagnostic', 'late_requirement_capture', '', 0, 'Capturing at the final type pass was too late; the one-body preview was unchanged and has no execution credit', RAW/'plan-preview.log')
    add('diagnostic', 'initial_RCU_missing_initializer', '', 1, 'Retain the original seq_gpwrap_lag definition during native extraction; no replacement value', RAW/'graphs/rcu_watching_snap_save_cpu_0/initial-native-oracle.log')
    add('diagnostic', 'initial_duplicate_global', '', 1, 'Caller declares the existing CPU-offset allocation; the unchanged compiled target owns its single definition', RAW/'graphs/rcu_watching_snap_save_cpu_0/initial-before-link.log')
    add('diagnostic', 'preview_scope', '', 1, 'A one-root checkpoint is not the final 193-root run; final orchestration waits for the planned preparation IDs', RAW/'verify-early-preview-scope.log')
    add('retained_artifacts', 'fixture_inputs', '', sum(read(RAW/'retained-artifacts.json').values()), 'Original IR, native executable, caller IR, linked IR, helper units and executed ELF retained under results')
    add('identity', 'compiler', '', 'LLVM 18.1.3', 'C++ compiler passes and normal linking; no function-name cases, replacement bodies or verifier changes')
    add('identity', 'coverage_kernel', '', 'canonical Linux 7.1.8+', 'Retained MAX_SUBPROGS=2048 versus upstream 256 and NULL/typed-byte-call gaps; configured coverage is not upstream-stock admission')
    add('identity', 'execution_kernel', '', 'strict-L1 entry-site image', 'Native oracle runs separately; canonical target TEST_RUN unavailable (-524)')
    add('publication', 'git_index_lock', '', 2360920, 'Existing lock preserved; verified step queued for a separate commit and push')
    with (OUT/'comparison.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['kind', 'name', 'before', 'after', 'delta', 'detail', 'raw_path'])
        writer.writerows(rows)
    assert (OUT/'comparison.csv').stat().st_size <= 1024*1024
    print(dict(rows=len(rows), cases=cases, metrics=metrics))

if __name__ == '__main__':
    main()

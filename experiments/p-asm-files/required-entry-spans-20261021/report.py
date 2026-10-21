#!/usr/bin/env python3
"""Extract mandatory typed-input contracts, matched relinks and KVM verdicts."""
from collections import Counter
from pathlib import Path
import csv
import gzip
import json
import re

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RAW = ROOT / 'results/p-required-entry-spans-20261021'


def read(path):
    return json.loads(path.read_text())


def stop(row):
    return row.get('load_verifier_class') or row.get('verifier_class') or row.get('verification') or 'no_named_root_verdict'


def obligation(row):
    message = row.get('load_verifier_message') or row.get('verifier_message') or ''
    if 'expected=ptr_' in message:
        return 'caller_pointer_type'
    if 'trusted_ptr_or_null_' in message:
        return 'nullable_typed_pointer'
    if 'mem_or_null' in message:
        return 'nullable_memory_pointer'
    return stop(row)


def main():
    summary = read(RAW / 'measurement-summary.json')
    metrics = summary['metrics']
    plan = read(RAW / 'plan.json')
    rows = []

    def add(kind, name, before='', after='', detail='', path=RAW):
        delta = after - before if type(before) is int and type(after) is int else ''
        rows.append([kind, name, before, after, delta, detail, str(path.relative_to(ROOT))])

    for key in ['closure_complete', 'named']:
        add('whole_image', key, metrics['before'][key], metrics['after'][key],
            '20965 original functions; matched source and retained evidence; configured-image coverage')
        add('retained_headline', key, metrics['retained'][key], metrics['after'][key])
    for key in ['roots', 'candidates', 'program_loads', 'closed_program_loads']:
        add('matched_relink', key, metrics['before'][key], metrics['after'][key])
    states = {arm: read(RAW / (arm + '-image-state.json')) for arm in ['before', 'after']}
    for arm, state in states.items():
        add('whole_image', 'compiled_' + arm, '', sum(bool(x.get('compiled')) for x in state))
    counts = {arm: Counter(stop(x) for x in state if not x.get('admitted')) for arm, state in states.items()}
    for key in sorted(set(counts['before']) | set(counts['after'])):
        add('raw_whole_image_class', key, counts['before'][key], counts['after'][key],
            'Raw classification retained; caller type mismatches can classify as other')
    arms = {arm: {x['function']: x for x in read(RAW / arm / 'verdicts.json')} for arm in ['before', 'after']}
    transitions = Counter()
    for name, before in sorted(arms['before'].items()):
        after = arms['after'][name]
        transitions[obligation(before), obligation(after)] += 1
        add('root_transition', name, obligation(before), obligation(after),
            'before: ' + (before.get('load_verifier_message') or before.get('compiler_message') or '') +
            '; after: ' + (after.get('load_verifier_message') or after.get('compiler_message') or ''))
    for (before, after), count in sorted(transitions.items()):
        add('transition_count', before + ' -> ' + after, '', count)
    retained_delta = read(RAW / 'retained-delta.json')
    for key in ['gained', 'lost']:
        add('source_replay_closure_change', key, '', len(retained_delta[key]), '; '.join(retained_delta[key]))
    for key in ['gains', 'losses']:
        add('complete_closure_change', key, '', len(summary[key]), '; '.join(summary[key]))
    add('census', 'pointer_stop_roots', '', len(read(RAW / 'targets.json')),
        'Read-only C++ source access and effect census')
    add('census', 'applicable_source_roots', '', len(read(RAW / 'source-census-names.json')))
    add('source', 'paired_compilations', '', plan['source_recompilations'])
    add('source', 'changed_units', '', len(plan['changed_units']))
    add('source', 'affected_existing_profiles', '', len(plan['role_candidates']))
    add('census', 'compiled_bank_units', '', 15732, 'C++ typed-profile and closed-use scan', RAW / 'all-inferred-profiles.tsv')
    add('census', 'existing_required_object_profiles', '', 157, '150 units; 16 affected roots after closed-use and private-caller analysis', RAW / 'context-census.tsv')
    add('source', 'fresh_before_differs_from_retained', '', len(plan['before_stale']),
        'Both matched banks replace these units; retire affected old call receipts in both arms')
    add('source_graph', 'closed_related_roots', '', len(plan['closed']), 'All original M2 closure edges retained')
    add('receipt_retirement', 'unchanged_call_free_units', '', len(plan['unchanged_caller_units_without_emitted_calls']),
        '; '.join(plan['unchanged_caller_units_without_emitted_calls']), RAW / 'caller-calls.tsv')
    for x in read(RAW / 'source-comparison.json'):
        add('paired_source', x['function'], x['before_stage'], x['stage'],
            'Final bitcode identical: ' + str(x['paired_unit_identical']))
    controls = read(RAW / 'required-tests/summary.json')
    add('host_controls', 'required_inputs', '', controls['required'] + controls['excluded'],
        json.dumps(controls, sort_keys=True), RAW / 'required-tests')
    controls = json.loads((RAW / 'object-tests.log').read_text())
    add('host_controls', 'existing_object_contracts', '', controls['controls'], json.dumps(controls, sort_keys=True))
    controls = read(RAW / 'refinement-tests/summary.json')
    add('host_controls', 'writer_refinement', '', controls['controls'], json.dumps(controls, sort_keys=True))
    for arm in ['before', 'after']:
        add('fresh_kvm', arm, '', sum(not x.get('identical_reused') and not x.get('checkpoint_restored') and 'rc' in x
                                    for x in arms[arm].values()),
            'Canonical KVM BPF_PROG_LOAD; exact ELF and field-table receipts reused')
    serial = next((RAW / 'after/kvm').glob('*.serial.gz'))
    text = gzip.decompress(serial.read_bytes()).decode(errors='replace')
    add('kernel', 'canonical', '', re.search(r'Linux \(none\).*?GNU/Linux', text).group(0))
    for mode in ['native', 'l1']:
        text = (RAW / ('graph-' + mode) / 'serial.log').read_text(errors='replace')
        add('kernel', mode, '', re.search(r'Linux \(none\).*?GNU/Linux', text).group(0))
    add('compiler', 'LLVM', '', '18.1.3', 'C++ LLVM passes and MC; libbpf C API; frozen predecessor plus typed-entry requirement change')
    add('kernel_limitation', 'canonical', '', 'configured image; not upstream-stock admission',
        'BPF_MAX_SUBPROGS=2048 versus upstream 7.1.8=256; retained NULL/typed-byte-call gaps; canonical TEST_RUN=-524')
    for x in read(RAW / 'graph-summary.json'):
        add('differential', x['mode'] + '_' + x['arm'], '', x['cases'], json.dumps(x, sort_keys=True))
    add('differential', 'exact_final_unit', '', read(RAW / 'differential-final-unit.json')['exact_final_unit'],
        'Unmodified canonical source; separate native oracle; 123441 object bytes; declared pointer slots normalized')
    old_zstd = next(x for x in read(RAW / 'first-after/verdicts.json') if x['function'] == 'ZSTD_decompressBegin_usingDDict')
    add('regression_recovery', 'ZSTD_caller_program', int(old_zstd.get('rc') == 0),
        int(arms['after']['ZSTD_decompressBegin_usingDDict'].get('rc') == 0),
        'First attempt lost the existing private-caller treatment; final contracts, layout recovery and linkage are composed', RAW / 'first-after')
    add('fixture_diagnostic', 'dictionary_end_pointer', '', '129-byte backing allocation for lengths through 128',
        'Earlier 128-byte allocation left a one-past value outside the fixture normalizer; preserve raw mismatches', RAW / 'one-past-graph-l1')
    with (OUT / 'comparison.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['kind', 'name', 'before', 'after', 'delta', 'detail', 'raw'])
        writer.writerows(rows)
    assert (OUT / 'comparison.csv').stat().st_size < 1_000_000
    print(json.dumps(dict(rows=len(rows), metrics=metrics), indent=2))


if __name__ == '__main__':
    main()

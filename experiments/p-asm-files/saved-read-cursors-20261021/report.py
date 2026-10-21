#!/usr/bin/env python3
"""Extract matched compiler, whole-image and real KVM results."""
from collections import Counter
from pathlib import Path
import csv
import gzip
import json
import re

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RAW = ROOT / 'results/p-cursor-output-reads-20261021'
WORK = ROOT / '.build/p-cursor-output-reads-20261021'


def read(path):
    return json.loads(path.read_text())


def barrier(row):
    if row.get('rc') == 0:
        return 'program_load'
    message = row.get('load_verifier_message') or row.get('verifier_message') or ''
    if "invalid mem access 'scalar'" in message:
        return 'scalar_dereference'
    if 'expected=ptr_' in message:
        return 'caller_pointer_type'
    if 'trusted_ptr_or_null_' in message:
        return 'nullable_typed_pointer'
    if 'mem_or_null' in message:
        return 'nullable_memory_pointer'
    return row.get('load_verifier_class') or row.get('verifier_class') or row.get('verification') or 'unmeasured'


def main():
    summary = read(RAW / 'measurement-summary.json')
    metrics = summary['metrics']
    plan = read(RAW / 'plan.json')
    rows = []

    def add(kind, name, before='', after='', detail='', path=RAW):
        delta = after - before if type(before) is int and type(after) is int else ''
        rows.append([kind, name, before, after, delta, detail, str(path.relative_to(ROOT))])

    states = {arm: read(RAW / (arm + '-image-state.json')) for arm in ['before', 'after']}
    for key in ['closure_complete', 'named']:
        add('whole_image', key, metrics['before'][key], metrics['after'][key],
            '20965 original functions; retained bank with matched source replacements; configured-image coverage')
        add('retained_headline', key, metrics['retained'][key], metrics['after'][key])
    add('whole_image', 'compiled', sum(bool(x.get('compiled')) for x in states['before']),
        sum(bool(x.get('compiled')) for x in states['after']))
    for key in ['roots', 'candidates', 'program_loads', 'closed_program_loads']:
        add('matched_relink', key, metrics['before'][key], metrics['after'][key])
    for key in ['gains', 'losses']:
        add('complete_closure_change', key, '', len(summary[key]), '; '.join(summary[key]))
    for arm in ['before', 'after']:
        counts = Counter(barrier(x) for x in states[arm] if not x.get('admitted'))
        for key, value in sorted(counts.items()):
            add('whole_image_frontier', arm + '_' + key, '', value)
    verdicts = {arm: {x['function']: x for x in read(RAW / arm / 'verdicts.json')} for arm in ['before', 'after']}
    transitions = Counter()
    for name, before in sorted(verdicts['before'].items()):
        after = verdicts['after'][name]
        transitions[barrier(before), barrier(after)] += 1
        detail = '; '.join(arm + ': ' + (x.get('load_verifier_message') or x.get('verifier_message') or '')[:300]
                           for arm, x in [('before', before), ('after', after)])
        add('root_transition', name, barrier(before), barrier(after), detail)
    for (before, after), count in sorted(transitions.items()):
        add('transition_count', before + ' -> ' + after, '', count)
    for arm in ['before', 'after']:
        add('verdict_reuse', arm, '', sum(bool(x.get('identical_reused') or x.get('checkpoint_restored'))
                                        for x in verdicts[arm].values()),
            'Exact ELF and field table, or saved completed KVM receipt; full raw verdicts retained')
    add('census', 'scalar_dereference_roots', '', len(read(RAW / 'targets.json')),
        'Read-only C++ source graph census', RAW / 'census.tsv')
    add('census', 'source_functions_changed_by_preparation', '', len(read(RAW / 'changed-source-names.json')),
        'Matched C++ module instruction/profile census', RAW / 'source-changes.json')
    for key in ['source_recompilations', 'changed_units', 'closed', 'before_stale',
                'unchanged_caller_units_without_emitted_calls']:
        value = plan[key]
        add('source', key, '', len(value) if isinstance(value, list) else value)
    add('census', 'retained_bank_units', '', len((RAW / 'read-role-units.txt').read_text().splitlines()))
    profiles = list(csv.DictReader((RAW / 'read-roles.tsv').open(), delimiter='\t'))
    add('census', 'inferred_read_profiles', '', len(profiles), 'C++ scan; unchanged retained units outside this cohort are retained', RAW / 'read-roles.tsv')
    add('source', 'refreshed_inferred_read_role_functions', '', len(read(RAW / 'role-recompile-names.json')))
    for x in read(RAW / 'source-comparison.json'):
        add('paired_source', x['function'], x['before_stage'], x['stage'],
            'Final bitcode identical: ' + str(x['paired_unit_identical']))
    controls = read(RAW / 'verified-controls/summary.json')
    add('host_controls', 'saved_cursors_and_extents', '', controls['positive'] + controls['excluded'],
        'Source writes, atomics, ownership, partial/outside slots, escapes and explicit contracts excluded; emitted IR verified')
    controls = json.loads((RAW / 'role-address-controls.log').read_text())
    add('host_controls', 'address_ABI', '', controls['positive_cases'] + controls['excluded_cases'],
        'Idempotence, inferred read roles, nominal-role exclusions, extraction and source ABI checks')
    add('host_controls', 'returned_views', '', controls['returned_view_profiles'] + controls['excluded_returned_view_profiles'])
    controls = json.loads((RAW / 'final-extracted-controls.log').read_text())
    add('host_controls', 'read_graphs', '', controls['retained_profiles'] + controls['excluded_profiles'],
        'Real bodies rechecked; stale summaries and unknown calls excluded; instructions preserved')
    differential = read(RAW / 'parser-graph-summary.json')
    cases = 0
    ids = {x['function']: x['id'] for x in csv.DictReader((ROOT / 'results/p-entry-contracts-20261020/functions.tsv').open(), delimiter='\t')}
    for x in differential:
        add('differential', x['function'] + '_' + x['mode'] + '_' + x['arm'], '', x['cases'],
            json.dumps(x, sort_keys=True), RAW / ('parser-graph-' + x['mode']))
        if x['mode'] == 'l1' and x['arm'] == 'after':
            cases += x['cases']
            name = x['function']
            actual = WORK / 'graphs' / name / ('after-' + ids[name] + '.bc')
            exact = actual.read_bytes() == gzip.decompress((RAW / 'after/units' / (ids[name] + '.bc.gz')).read_bytes())
            assert exact, name
            add('differential', name + '_final_unit_equal', '', exact,
                'Unmodified canonical kernel IR recompiled natively in separate Linux KVM; return and all 72 object bytes; declared pointer slots normalized')
    for prefix, names in [('graph', ['memparse']), ('fse-graph', ['FSE_initDState', 'ZSTD_initFseState'])]:
        for mode in ['canonical', 'l1']:
            failures = read(RAW / (prefix + '-' + mode) / 'verdicts.json')
            for name in names:
                add('remaining_execution_stop', name + '_' + mode, failures[name + '-before'], failures[name + '-after'],
                    'Both arms fail admission; no eBPF execution credit. Returned/stored cursor bits still reach a direct scalar dereference.', RAW / (prefix + '-' + mode))
    initial = {x['function']: x for x in read(RAW / 'first-after/preparation.json')}
    final = {x['function']: x for x in read(RAW / 'after/preparation.json')}
    for name in ['acpi_match_device_ids', 'acpi_match_device', 'acpi_match_acpi_device']:
        add('ABI_repair', name, initial[name]['verification'], final[name]['verification'],
            'Closed read transport must compose with compiler-inferred read-only object roles')
    add('diagnostic', 'disk_full_preparation', '', 'recomputed',
        'Incomplete record retained; published build scratch reclaimed; final preparation and exact KVM receipts regenerated', RAW / 'prepare-final.log')
    for mode in ['native', 'canonical', 'l1']:
        text = (RAW / ('parser-graph-' + mode) / 'serial.log').read_text(errors='replace')
        add('kernel', mode, '', re.search(r'Linux \(none\).*?GNU/Linux', text).group(0))
    add('compiler', 'LLVM', '', '18.1.3', 'C++ LLVM passes; LLVM MC/BPF backend; libbpf C API; matched frozen compiler arms')
    add('kernel_limitation', 'canonical', '', 'configured-image coverage, not upstream-stock admission',
        'BPF_MAX_SUBPROGS=2048 versus upstream 7.1.8=256; retained NULL/typed-byte-call gaps; canonical TEST_RUN=-524')
    with (OUT / 'comparison.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['kind', 'name', 'before', 'after', 'delta', 'detail', 'raw'])
        writer.writerows(rows)
    assert (OUT / 'comparison.csv').stat().st_size < 1_000_000
    assert not summary['losses'], summary['losses']
    delta = metrics['after']['closure_complete'] - metrics['before']['closure_complete']
    (OUT / 'analysis.md').write_text(
        f"The C++ compiler now carries closed read cursors through unowned output slots and composes inferred extents/read-only roles with their address-word ABI. Across {plan['source_recompilations']} matched source compilations and {metrics['after']['roots']} relinked roots, whole-image complete closures rise **{metrics['before']['closure_complete']:,} → {metrics['after']['closure_complete']:,} (+{delta}; no losses)**; admitted named bodies reach **{metrics['after']['named']:,}**. ABI/read controls pass, and **{cases} strict-L1 KVM cases** match separately executed native kernel IR, comparing returns and all 72 object bytes with declared pointer slots normalized. Stored-cursor and context-dependent failures remain recorded. This is configured-image coverage, **not upstream-stock admission**. [CSV](comparison.csv); raw evidence: `results/p-cursor-output-reads-20261021/`.\n")
    print(json.dumps(dict(metrics=metrics, differential_cases=cases, csv_rows=len(rows)), indent=2))


if __name__ == '__main__':
    main()

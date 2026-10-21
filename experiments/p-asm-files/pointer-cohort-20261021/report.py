#!/usr/bin/env python3
"""Extract the matched pointer-refusal replay; perform no compilation or loads."""
from pathlib import Path
from collections import Counter
import csv
import json

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RAW = ROOT / 'results/p-prepared-pointer-cohort-20261021'
INITIAL = ROOT / 'results/p-pointer-cohort-refresh-20261021'
BASE = ROOT / 'results/p-writer-contract-stability-20261021'


def read(path):
    return json.loads(path.read_text())


def stop(row):
    return row.get('load_verifier_class') or row.get('verifier_class') or row.get('verification')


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
            '20965 original functions; matched receipts; configured-image coverage')
        add('retained_headline', key, metrics['retained'][key], metrics['after'][key],
            'Prior published state before this matched relink')
    for key in ['roots', 'candidates', 'program_loads', 'closed_program_loads']:
        add('matched_roots', key, metrics['before'][key], metrics['after'][key])
    for key in sorted(set(metrics['before']['stops']) | set(metrics['after']['stops'])):
        add('matched_stop', key, metrics['before']['stops'].get(key, 0),
            metrics['after']['stops'].get(key, 0), 'First load stop; distinct from named-body admission')
    arms = {a: {x['function']: x for x in read(RAW / a / 'verdicts.json')}
            for a in ['before', 'after']}
    states = {a: {x['function']: x for x in read(RAW / (a + '-image-state.json'))}
              for a in ['before', 'after']}
    for a, state in states.items():
        add('compiled_originals', a, '', sum(bool(x.get('compiled')) for x in state.values()))
    counts = {a: Counter(stop(x) for x in state.values() if not x.get('admitted'))
              for a, state in states.items()}
    for key in sorted(set(counts['before']) | set(counts['after']), key=str):
        add('whole_image_stop', str(key), counts['before'][key], counts['after'][key],
            'Unadmitted named bodies; retained failures plus matched replay')
    exits = Counter()
    for n, b in sorted(arms['before'].items()):
        a = arms['after'][n]
        detail = 'before: ' + (b.get('load_verifier_message') or b.get('verifier_message', ''))
        detail += '; after: ' + (a.get('load_verifier_message') or a.get('verifier_message', ''))
        add('matched_root', n, stop(b), stop(a), detail)
        if stop(b) == 'pointer_provenance' and stop(a) != 'pointer_provenance':
            exits[stop(a)] += 1
            add('pointer_exit', n, stop(b), stop(a), detail)
    for key, count in sorted(exits.items()):
        add('pointer_exit_count', key, '', count)
    for n in sorted(states['before']):
        b, a = states['before'][n], states['after'][n]
        if bool(b.get('admitted')) != bool(a.get('admitted')):
            add('named_body_change', n, bool(b.get('admitted')), bool(a.get('admitted')),
                'Old affected-call receipt retired; later failure retained')
    add('named_body_change_scope', 'acpi_gpe_set_masked_gpes', '', 'unresolved strncasecmp',
        'One body receipt retired after bitmap_parselist changed; no complete closure lost')
    initial = read(INITIAL / 'measurement-summary.json')
    add('preparation', 'source_units_compiled', 308, 309,
        'Replaying normal C++ whole-module preparation restores six-argument call lowering', RAW / 'compile-summary.json')
    add('preparation', 'ready_roots_stale_vs_current',
        initial['metrics']['after']['candidates'], metrics['after']['candidates'],
        '13 stale cursor-result/scalar-tail interface refusals cleared; no handwritten adapters')
    add('preparation', 'whole_module_input', '', '.build/p-pointer-cohort-refresh-20261021/current-prepared/linked.bc',
        'Existing prepared canonical source replayed with frozen C++ units --prepare before extraction', INITIAL / 'current-prepare-command.json')
    for x in read(RAW / 'source-comparison.json'):
        add('source_unit', x['function'], '', x['stage'],
            'Final bitcode identical to retained unit: ' + str(x['unit_identical']))
    add('source_cohort', 'recompiled', '', plan['source_recompilations'])
    add('source_graph', 'related_roots', '', plan['related'])
    add('source_graph', 'structurally_closed_related', '', len(plan['closed']),
        'All original M2 edges, including functions referenced by data, remain obligations')
    add('receipt_retirement', 'unchanged_call_free_units', '',
        len(plan['unchanged_caller_units_without_emitted_calls']),
        'Existing C++ ELF call reader; only unchanged units with no emitted external calls, no source indirect calls and no assembly are exempt', RAW / 'caller-calls.tsv')
    for n in plan['unchanged_caller_units_without_emitted_calls']:
        add('receipt_preserved', n, '', 'unchanged call-free definition',
            'An M2 data-address dependency alone does not change this body; closure edge retained')
    controls = read(RAW / 'cursor-tests/summary.json')
    add('host_controls', 'cursor_result_contracts', '',
        controls['offset_results'] + controls['excluded_results'], json.dumps(controls, sort_keys=True), RAW / 'cursor-tests')
    for folder, arm in [(INITIAL, 'before'), (INITIAL, 'after'), (RAW, 'after')]:
        add('fresh_kvm_loads', folder.name + '/' + arm, '',
            len(list((folder / arm / 'partial').glob('*.json'))),
            'Real canonical KVM load checks; identical ELF and field-authority receipts reused')
    add('compiler', 'implementation', '', 'existing frozen C++ pipeline',
        'No new lowering implementation; replay normal whole-module preparation, per-unit passes and compiled-unit linker')
    add('compiler', 'LLVM', '', '18.1.3', 'clang++ and llvm-config 18.1.3; custom bpf-codegen links libLLVM-18; --version is unsupported', RAW / 'compiler-version.txt')
    add('kernel', 'canonical', '', (RAW / 'kernel-version.txt').read_text().strip(),
        'Configured canonical image used for real KVM BPF_PROG_LOAD checks')
    add('kernel_limitation', 'subprogram_budget', '', '2048; upstream 7.1.8: 256',
        'Retained NULL/typed-byte-call gaps also remain; these counts do not establish upstream-stock admission')
    add('execution', 'differential_cases', '', 0,
        'No new admitted program or complete closure; this step makes no BPF execution or native differential claim')
    with (OUT / 'comparison.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['kind', 'name', 'before', 'after', 'delta', 'detail', 'raw'])
        writer.writerows(rows)
    assert (OUT / 'comparison.csv').stat().st_size < 1_000_000
    print(json.dumps(dict(rows=len(rows), metrics=metrics, pointer_exits=dict(exits)), indent=2))


if __name__ == '__main__':
    main()

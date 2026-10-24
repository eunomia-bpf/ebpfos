#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Extract the isolated post-link object-call experiment; promote no verdicts."""
from pathlib import Path
import collections
import csv
import json

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/p-inferred-call-context-20261021'
OUT = Path(__file__).resolve().parent


def read(name):
    return json.loads((RAW / name).read_text())


def barrier(row):
    message = row.get('verifier_message', '')
    if row.get('verification') == 'link_failure':
        return 'codegen_stack' if row.get('verifier_class') == 'linked_codegen' else 'link'
    if 'expected=ptr_, trusted_ptr_, rcu_ptr_' in message:
        return 'typed_pointer_call'
    if "invalid mem access 'scalar'" in message:
        return 'scalar_dereference'
    if row.get('verifier_class') == 'no_diagnostic_store':
        return 'store_without_terminating_diagnostic'
    if '32-bit pointer arithmetic prohibited' in message:
        return 'pointer_arithmetic'
    if 'invalid variable offset' in message:
        return 'variable_offset'
    return row.get('verifier_class', '')


def main():
    before = {x['function']: x for x in read('before/verdicts.json')}
    after = {x['function']: x for x in read('after/verdicts.json')}
    comparison = {x['function']: x for x in read('source-comparison.json')}
    metrics = read('measurement-summary.json')
    receipts = read('receipt-audit.json')
    assert before.keys() == after.keys() == comparison.keys()
    assert len(before) == 168
    assert all(x['paired_unit_identical'] and x['paired_object_identical'] and
               x['before_retained_identical'] and x['before_object_retained_identical']
               for x in comparison.values())
    assert all(metrics['metrics'][arm]['closure_complete'] == 3227 and
               metrics['metrics'][arm]['named'] == 3384 and
               metrics['metrics'][arm]['program_loads'] == 0
               for arm in ['before', 'after'])
    assert not metrics['gains'] and not metrics['losses']
    assert all(not x['missing'] and x['fresh_loads'] == x['complete_receipts']
               for x in receipts.values())
    assert sum(x['fresh_loads'] for x in receipts.values()) == 81
    assert all(x['live_equals_before'] for x in read('source-scope.json').values())
    for arm in ['before', 'after']:
        log = (RAW / ('control-' + arm + '.log')).read_text()
        assert 'cases=13 original_operations_and_authority=1' in log
        assert ('formal\t' + str(int(arm == 'after'))) in log
    changed = [n for n in before if barrier(before[n]) != barrier(after[n])]
    assert len(changed) == 18
    counts = collections.Counter(barrier(after[n]) for n in changed)
    assert counts == dict(scalar_dereference=3,
                          store_without_terminating_diagnostic=11,
                          pointer_arithmetic=2, variable_offset=1, codegen_stack=1)
    assert 'BPF stack limit is exceeded' in (RAW / 'new-codegen-failure.txt').read_text()
    rows = []

    def add(kind, name, old='', new='', detail='', evidence=''):
        rows.append(dict(kind=kind, name=name, before=old, trial=new,
                         detail=detail, evidence=evidence))

    for name, old, new in [
        ('closure_complete', 3227, 3227), ('named_admitted', 3384, 3384),
        ('compiled_image_functions', 15341, 15341), ('original_image_functions', 20965, 20965),
        ('typed_pointer_stops', 168, 150), ('scalar_dereference_stops', 155, 158),
        ('source_compilations', 168, 168), ('relinked_roots', 168, 168),
        ('load_candidates', 168, 167), ('successful_program_loads', 0, 0),
        ('fresh_complete_load_receipts', 3, 78), ('compiler_control_cases', 13, 13),
        ('newly_admitted_execution_cases', 0, 0), ('installed_product_changes', 0, 0),
    ]:
        add('metric', name, old, new, evidence='measurement-summary.json;receipt-audit.json;source-comparison.json')
    add('scope', 'compiler', 'LLVM 18.1.3', 'LLVM 18.1.3', 'Two isolated C++ edits; live product headers and linker remain unchanged.', 'candidate.patch;source-scope.json')
    add('scope', 'verifier_image', 'Linux 7.1.8 #10', 'Linux 7.1.8 #10', 'Canonical coverage image retains MAX_SUBPROGS=2048 versus upstream 256; this is not upstream-stock admission.', 'before/kvm;after/kvm')
    add('scope', 'native_differential', '', '', 'No newly admitted program was executed; no native differential claim.', '')
    add('scope', 'retained_baseline', 168, 168, 'The trial is not installed. The retained typed-stop count remains 168; scalar dereferences remain 155.', 'source-scope.json')
    add('scope', 'preliminary_preview', '', '', 'Linker-only preview excluded from final measurements.', 'linker-preview/scope.txt')
    for name, count in sorted(counts.items()):
        add('changed_barrier_count', name, 0, count)
    for name in sorted(before):
        a, b = before[name], after[name]
        add('function', name, barrier(a), barrier(b),
            json.dumps(dict(id=a['id'], before_rc=a.get('rc'), trial_rc=b.get('rc'),
                            changed_barrier=name in changed,
                            before_message=a.get('verifier_message', ''),
                            trial_message=b.get('verifier_message', ''),
                            source_unit_and_object_identical=True)),
            f"before/verdicts.json;after/verdicts.json;before/link/{a['id']};after/link/{a['id']}")
    with (OUT / 'comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['kind', 'name', 'before', 'trial', 'detail', 'evidence'])
        writer.writeheader()
        writer.writerows(rows)
    assert (OUT / 'comparison.csv').stat().st_size <= 1_000_000
    (OUT / 'analysis.md').write_text(
        'An isolated C++ trial retries inferred-object helper inlining after linking, preserving '
        'source contracts and write declarations: 168 paired compilations and 336 relinks move '
        '18 typed-pointer stops (168 → 150) to three scalar dereferences, eleven stores without '
        'a terminating verifier diagnostic, three pointer-offset refusals, and one BPF stack '
        'code-generation failure. Whole-image gain is **zero**: **3,384 admitted bodies and '
        '3,227 complete closures** remain unchanged. All 26 compiler control executions pass; '
        '81 fresh KVM load verdicts have complete raw logs under '
        '`results/p-inferred-call-context-20261021/`. No newly admitted program was executed. '
        'The trial stays isolated because it introduces the stack failure; the retained '
        'compiler still has 168 typed stops and 155 scalar dereferences. The canonical Linux '
        '7.1.8 coverage image retains its legacy subprogram budget; upstream-stock admission '
        'remains open. No verifier or budget changed. [CSV](comparison.csv).\n')
    print(json.dumps(dict(rows=len(rows), bytes=(OUT / 'comparison.csv').stat().st_size,
                          changed_barriers=dict(counts), whole_image_gain=0), sort_keys=True))


if __name__ == '__main__':
    main()

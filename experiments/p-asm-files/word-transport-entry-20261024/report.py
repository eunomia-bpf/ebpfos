from pathlib import Path
import collections
import csv
import gzip
import json

root = Path('/workspaces/repository')
raw = root / 'results/p-entry-word-transport-20261024'
out = Path(__file__).resolve().parent
before = {x['function']: x for x in json.load(open(raw / 'baseline.json'))}
paired = json.load(open(raw / 'paired-abi/summary.json'))
registers = json.load(open(raw / 'paired-register/summary.json'))
changed = {'mode_strip_sgid', 'in_group_or_capable'}
assert len(before) == len(paired) == len(registers) == 709
assert sum(x.get('input_bitcode_unchanged', False) for x in paired) == 673
assert {x['function'] for x in paired if x.get('status_changed')} == changed
assert {x['function'] for x in registers if not x.get('output_equal', True)} == {'in_group_or_capable'}
after = dict(before)
for x in json.load(open(raw / 'refresh.json')):
    assert x['function'] in changed and x['entry_status'] == 'prepared'
    after[x['function']] = x
objects = json.load(open(raw / 'instruction-comparison.json'))
assert len(objects) == 2 and all(x['instructions_equal'] for x in objects)
controls = json.loads(gzip.decompress((raw / 'paired-controls/summary.json.gz').read_bytes()))
assert len(controls['controls']) == 30 and controls['host_pairs'] == 8192
register_controls = json.loads((raw / 'register-controls.log').read_text())
assert len(register_controls['controls']) == 25 and register_controls['host_state_pairs'] == 29477
assert '26 read-only use-graph controls pass' in (raw / 'control.log').read_text()
assert '85 controls, instructions/roles unchanged' in (raw / 'pointee-controls.log').read_text()
rows = []
columns = ['kind', 'item', 'before', 'after', 'delta', 'detail']
def add(kind, item, b='', a='', detail=''):
    rows.append(dict(zip(columns, [kind, item, b, a,
        a-b if isinstance(a, int) and isinstance(b, int) else '', detail])))
def outcome(x):
    return x['stage'] if x['stage'] != 'checked' else x['entry_status'] or 'source_ABI:' + x['after_abi']
for item in ['linked', 'admitted_bodies', 'source_closures']:
    add('whole_image_demonstrated_gain', item, 0, 0,
        'No fresh KVM load or activation; exhaustive historical entry group is not a new whole-image admission census')
add('scope', 'historical_entry_check_names', 709, 709)
add('scope', 'retained_units', 673, 673, '36 units unavailable; included in the census')
add('audit', 'input_bitcode_unchanged', 673, 673)
add('audit', 'changed_ABI_verdicts', 0, 2, 'Only mode_strip_sgid and in_group_or_capable')
add('audit', 'register_output_byte_identical', 673, 672,
    'Only in_group_or_capable changes: native physical debug description, not instructions, source ABI or argument roles')
add('remaining_ABI_gap', 'native_register_limit', 39, 39,
    'Used sixth and later inputs need native argument marshalling; do not discard them or claim a five-register entry')
for key in sorted(set(map(outcome, before.values())) | set(map(outcome, after.values()))):
    add('cold_entry_outcome', key, sum(outcome(x) == key for x in before.values()),
        sum(outcome(x) == key for x in after.values()), 'All 709 historical entry_check names')
for x in objects:
    add('instruction_bytes_equal', x['function'], x['instruction_bytes'], x['instruction_bytes'],
        json.dumps(x, separators=(',', ':')))
add('controls', 'transport_graph', 0, 26, 'Copies, equality, phi/select/freeze accepted; narrow words, offsets, dereferences, integer escapes and arithmetic refused')
add('controls', 'physical_pointee_description', 73, 85, 'Original source ABI, all argument roles and instructions unchanged; repeated pass changes zero')
add('controls', 'paired_CLI_ABI', 0, 30, 'Frozen baseline and candidate; only full-word integer copies newly pass')
add('controls', 'existing_register_lowering', 25, 25)
add('controls', 'native_host_result_and_complete_state_pairs', 0, 37669,
    '8192 independently compiled opaque/complete source pairs plus 29477 existing packet-lowering pairs; no BPF execution claim')
add('compiler_builds', 'entry_ABI_and_register_entry', '', 2, 'LLVM18.1.3/BPFv3; no kernel/verifier change')
for name in sorted(before):
    b, a = before[name], after[name]
    add('entry_root', name, outcome(b), outcome(a), json.dumps(dict(
        id=b.get('id'), historical_reason=b['historical_reason'],
        historically_linked=b['historically_linked'], changed_ABI_verdict=name in changed,
        fresh_admission='unmeasured'), separators=(',', ':')))
with (out / 'comparison.csv').open('w', newline='') as stream:
    writer = csv.DictWriter(stream, fieldnames=columns, lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
assert (out / 'comparison.csv').stat().st_size < 1000000
(out / 'analysis.md').write_text(
    '**Two entry refusals repaired; demonstrated whole-image linked/admitted/closure gain 0.** '
    'The compiler accepts opaque pointer address copies through full-word integer spills only after '
    'the complete use graph excludes offsets, dereferences, narrowing, arithmetic and unknown direct '
    'calls; the ordinary verifier still checks every original spill and callee. A matching native '
    'prototype completes only the physical forward description after that audit, preserving source '
    'ABI and all argument tags. Across all 709 historical entry_check names (673 retained, 36 '
    'unavailable), mode_strip_sgid and in_group_or_capable advance: cold prepared entries 282→284 '
    'and logical-layout refusals 7→5. All audit inputs, 672 register outputs and both roots’ '
    '552 instruction bytes stay identical; only in_group_or_capable’s physical debug description '
    'changes. Two tools build; 166 ABI controls and 37,669 host result/state pairs pass. The '
    '39 native register-limit cases still require argument marshalling. No fresh KVM admission or '
    'activation is claimed. [CSV](comparison.csv); raw: '
    '`results/p-entry-word-transport-20261024/`; '
    '[baseline](../inlined-object-entry-20261024/analysis.md).\n')
print(len(rows), 'CSV rows', (out / 'comparison.csv').stat().st_size, 'bytes')

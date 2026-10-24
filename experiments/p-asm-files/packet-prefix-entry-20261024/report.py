from pathlib import Path
import csv
import json

root = Path('/workspaces/repository')
raw = root / 'results/p-entry-packet-prefix-20261024'
out = Path(__file__).resolve().parent
before = {x['function']: x for x in json.load(open(raw / 'baseline.json'))}
paired = json.load(open(raw / 'paired-register/summary.json'))
changed = {'__check_sticky', 'generic_permission', 'setattr_should_drop_sgid'}
assert len(before) == len(paired) == 709
assert sum('id' in x for x in paired) == 673
assert {x['function'] for x in paired if not x.get('output_equal', True)} == changed
assert {x['function'] for x in paired if x.get('status_changed')} == changed
after = dict(before)
for x in json.load(open(raw / 'refresh.json')):
    after[x['function']] = x
    if x['function'] in changed:
        assert x['register']['status'] == 'registers_restored' and x['entry_status'] == 'prepared'
        assert x['register']['pointer_transport_formals'] == x['register']['native_pointees_restored'] == 1
    else:
        assert x['register']['status'] == 'source_prototype_layout'
plugin = json.load(open(raw / 'plugin-refresh/refresh.json'))
assert {x['function'] for x in plugin if x['entry_status'] == 'prepared'} == changed
controls = json.load(open(raw / 'prefix-controls-emitted/summary.json'))
assert len(controls['controls']) == 36 and controls['host_pairs'] == 16384
assert controls['input_bitcode_unchanged'] and controls['refused_bodies_unchanged']
assert controls['CLI_and_plugin_bodies_equal'] and not controls['KVM']
register_controls = json.loads((raw / 'register-controls.log').read_text())
assert len(register_controls['controls']) == 40 and register_controls['host_state_pairs'] == 29477
objects = json.load(open(raw / 'instruction-comparison.json'))
assert {x['function'] for x in objects} == changed
assert all(x['CLI_plugin_instructions_equal'] and x['CLI_plugin_objects_equal'] for x in objects)
rows = []
columns = ['kind', 'item', 'before', 'after', 'delta', 'detail']
def add(kind, item, b='', a='', detail=''):
    rows.append(dict(zip(columns, [kind, item, b, a,
        a-b if isinstance(a, int) and isinstance(b, int) else '', detail])))
def outcome(x):
    return x['stage'] if x['stage'] != 'checked' else x['entry_status'] or 'source_ABI:' + x['after_abi']
for item in ['linked', 'admitted_bodies', 'source_closures']:
    add('whole_image_demonstrated_gain', item, 0, 0,
        'No fresh KVM admission or activation; cold entry preparation is not a new whole-image admission census')
add('scope', 'historical_entry_check_names', 709, 709)
add('scope', 'retained_units', 673, 673, '36 unavailable units included in the census')
add('audit', 'register_output_byte_identical', 673, 670,
    'Only the three named packet entries change; every other retained output is byte-identical')
add('audit', 'source_prototype_layout', 5, 2,
    'do_truncate and may_create_dentry still make unchecked direct calls with the incomplete pointer')
add('remaining_ABI_gap', 'native_register_limit', 39, 39, 'Used sixth and later inputs still need native argument marshalling')
for key in sorted(set(map(outcome, before.values())) | set(map(outcome, after.values()))):
    add('cold_entry_outcome', key, sum(outcome(x) == key for x in before.values()),
        sum(outcome(x) == key for x in after.values()), 'All 709 historical entry_check names')
for x in objects:
    add('emitted_instruction_bytes', x['function'], x['before_instruction_bytes'], x['after_instruction_bytes'],
        'Compiler-pass and CLI emitted objects are entirely byte-identical')
add('compiler_pass', 'real_original_entries_cold_prepared', 0, 3,
    'Separate pass-only replay of the three retained Linux units, followed by export preparation/code generation/native entry checks')
add('controls', 'packet_prefix_ABI', 0, 36,
    '12 cases through frozen CLI/current CLI/current pass; offsets, narrowing, arithmetic, reads, wrong nominal type and unknown direct calls refuse')
add('controls', 'after_inlining_exposed_read', 'source_prototype_layout', 'pointer_transport_access',
    'The initial copy becomes a dereference after stack cleanup; the complete draft is refused and the original body retained')
add('controls', 'emitted_BTF_argument_descriptions', 0, 10,
    'Five positives through CLI/pass; full hidden record and exact untrusted/nullable roles checked in emitted BTF')
add('controls', 'existing_register_lowering_CLI_and_pass', 40, 40)
add('controls', 'native_host_result_and_complete_state_pairs', 0, 45861,
    '16384 original C versus transformed CLI/pass pairs plus 29477 existing register controls; no BPF execution claim')
add('compiler_builds', 'register_entry_CLI_and_pass', '', 2, 'LLVM18.1.3/BPFv3; no kernel/verifier change')
for name in sorted(before):
    b, a = before[name], after[name]
    add('entry_root', name, outcome(b), outcome(a), json.dumps(dict(
        id=b.get('id'), historical_reason=b['historical_reason'],
        historically_linked=b['historically_linked'], changed_register_output=name in changed,
        fresh_admission='unmeasured'), separators=(',', ':')))
with (out / 'comparison.csv').open('w', newline='') as stream:
    writer = csv.DictWriter(stream, fieldnames=columns, lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
assert (out / 'comparison.csv').stat().st_size < 1000000
(out / 'analysis.md').write_text(
    '**Three packet-entry ABI refusals repaired; demonstrated whole-image linked/admitted/closure gain 0.** '
    'The compiler applies the existing nominal address-copy audit to retained pointer registers '
    'when neighbouring arguments use a private packet, rechecks after inlining and stack cleanup, and completes '
    'the physical native description in both CLI and compiler pass while retaining source ABI and '
    'argument roles. Across all 709 historical entry_check names (673 retained, 36 unavailable), '
    'only __check_sticky, generic_permission and setattr_should_drop_sgid change: cold prepared '
    'entries 284→287; packet source-prototype refusals 5→2. The other 670 outputs remain '
    'byte-identical, and separate pass-only replay prepares the same three Linux entries with '
    'byte-identical CLI/pass objects. Both builds, 76 ABI controls, 10 emitted-BTF checks and '
    '45,861 native host result/state pairs pass; an access exposed after inlining still refuses '
    'without publishing its draft. No fresh KVM admission or activation is claimed. '
    '[CSV](comparison.csv); raw: `results/p-entry-packet-prefix-20261024/`; '
    '[baseline](../word-transport-entry-20261024/analysis.md).\n')
print(len(rows), 'CSV rows', (out / 'comparison.csv').stat().st_size, 'bytes')

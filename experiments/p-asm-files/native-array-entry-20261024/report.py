from pathlib import Path
import collections
import csv
import json

r = Path('/workspaces/repository')
out = Path(__file__).resolve().parent
raw = r / 'results/p-entry-array-shapes-20261024'
before = {x['function']: x for run in ['p-entry-check-refresh-20261024/code-words',
          'p-entry-register-refresh-20261024', 'p-entry-other-refresh-20261024']
          for x in json.load(open(r / 'results' / run / 'refresh.json'))}
for x in json.load(open(r / 'results/p-unused-packet-refresh-20261024/refresh.json')):
    before[x['function']] = x
assert len(before) == 709
paired = json.load(open(raw / 'paired-register/summary.json'))
changed = [x for x in paired if not x.get('output_equal', True)]
assert len(changed) == 1 and changed[0]['function'] == 'workingset_update_node'
assert sum('before' in x for x in paired) == 673
assert sum(x.get('output_equal', False) for x in paired) == 672
after = dict(before)
for x in json.load(open(raw / 'refresh.json')):
    after[x['function']] = x
assert before['workingset_update_node']['entry_status'] == 'emitted_native_contract_argument_0'
assert after['workingset_update_node']['entry_status'] == 'prepared'
assert after['workingset_update_node']['register']['native_pointees_restored'] == 1
controls = json.load(open(raw / 'pointee-controls/summary.json'))
assert controls['controls'] == 73 and controls['host_pairs'] == 8192 and controls['mismatches'] == 0
instructions = json.load(open(raw / 'instruction-comparison.json'))
assert instructions == dict(sections_equal=True, bytes=248)
rows = []
columns = ['kind', 'item', 'before', 'after', 'delta', 'detail']


def add(kind, item, b='', a='', detail=''):
    rows.append(dict(zip(columns, [kind, item, b, a,
        a - b if isinstance(a, int) and isinstance(b, int) else '', detail])))


def outcome(x):
    if x['stage'] != 'checked':
        return x['stage']
    return x['entry_status'] or 'source_ABI:' + x['after_abi']


for kind in ['linked', 'admitted_bodies', 'source_closures']:
    add('whole_image_demonstrated_gain', kind, 0, 0,
        'No fresh KVM load, activation or full-image census; cold preparation supplies no admission credit')
add('scope', 'historical_entry_check_names', 709, 709)
add('scope', 'retained_units', 673, 673)
add('paired_register_output', 'byte_identical', '', 672,
    'Paired old/new register-entry tools; all other retained outputs unchanged')
add('paired_register_output', 'changed', 0, 1,
    'Only workingset_update_node; physical debug/BTF array description changes')
for key, count in sorted(collections.Counter(outcome(x) for x in before.values()).items()):
    add('cold_entry_outcome', key, count, sum(outcome(x) == key for x in after.values()),
        'Exhaustive historical 709-name group, not all image functions; 36 retained units unavailable')
add('array_shape', 'xa_node.tags', '3x1', '3',
    'Complete physical and original source layouts must match native BTF; no new type, byte extent, pointer capability or verifier change')
add('instruction_bytes', 'workingset_update_node', 248, 248,
    'Actual paired emitted .text sections are equal')
add('controls', 'native_entry_pointees', 57, 73,
    '16 added array controls: nested/list dimensions, idempotence, tags, counts, leaf sign, name, extent, address space, bounds, stride and conflicting contracts')
add('controls', 'host_return_and_complete_state_pairs', 0, 8192,
    'Before/after array-mutating bodies each compared with independent native C over 4096 inputs; all 56 object bytes compared, no KVM claim')
add('controls', 'fixture_instruction_bytes', controls['equal_BPF_instruction_bytes'],
    controls['equal_BPF_instruction_bytes'], 'BPF .text equality and llvm-diff body comparison')
add('compiler', 'identity', '', 'LLVM18.1.3/BPFv3', 'Host ABI/compiler checks; no kernel/verifier changes')
for name in sorted(before):
    b, a = before[name], after[name]
    add('entry_root', name, outcome(b), outcome(a), json.dumps(dict(
        id=b.get('id'), historical_reason=b['historical_reason'],
        historically_linked=b['historically_linked'], changed_register_output=name == 'workingset_update_node',
        fresh_admission='unmeasured'), separators=(',', ':')))
with (out / 'comparison.csv').open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=columns, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
assert (out / 'comparison.csv').stat().st_size < 1000000
(out / 'analysis.md').write_text(
    '**One compiler entry refusal repaired; demonstrated whole-image linked/admitted/closure gain 0.** '
    'Native BTF flattens xa_node.tags to three elements while LLVM emits 3×1; the compiler now uses '
    'the native physical description only after complete source and physical layout checks, preserving '
    'source metadata, instructions and argument contracts. Across all 709 historical entry_check names '
    '(673 retained units, 36 unavailable), only workingset_update_node changes: cold prepared entries '
    '280→281, argument-zero contract refusals 4→3; the other 672 register outputs are byte-identical '
    'and this root’s 248 instruction bytes match. All 73 pointee controls and 8,192 native host '
    'return/state comparisons pass. No fresh KVM admission or runtime activation is claimed. '
    '[CSV](comparison.csv); raw: `results/p-entry-array-shapes-20261024/`; '
    '[baseline and raw references](../entry-refusals-refresh-20261024/analysis.md).\n')
print(len(rows), 'CSV rows', (out / 'comparison.csv').stat().st_size, 'bytes')

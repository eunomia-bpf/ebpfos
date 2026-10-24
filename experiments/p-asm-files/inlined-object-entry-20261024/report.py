from pathlib import Path
import collections
import csv
import gzip
import json

r = Path('/workspaces/repository')
out = Path(__file__).resolve().parent
raw = r / 'results/p-entry-inlined-objects-20261024'
before = {x['function']: x for x in json.load(open(raw / 'baseline.json'))}
paired = json.load(open(raw / 'paired-abi/summary.json'))
assert len(before) == len(paired) == 709
assert sum(x.get('input_bitcode_unchanged', False) for x in paired) == 673
changed = [x for x in paired if x.get('status_changed')]
assert len(changed) == 1 and changed[0]['function'] == 'zstd_reset_dstream'
after = dict(before)
for x in json.load(open(raw / 'refresh.json')):
    after[x['function']] = x
assert before['zstd_reset_dstream']['after_abi'] == 'logical_argument_layout'
assert after['zstd_reset_dstream']['after_abi'] == 'compatible'
assert after['zstd_reset_dstream']['entry_status'] == 'prepared'
obj = json.load(open(raw / 'object-comparison.json'))
assert obj['equal'] and obj['before_bytes'] == obj['after_bytes'] == 20456
controls = json.load(open(raw / 'controls/summary.json'))
assert controls['controls'] == 22 and controls['host_pairs'] == 4096 and not controls['differences']
fields = json.loads(gzip.decompress((raw / 'field-controls/summary.json.gz').read_bytes()))
host = json.loads(gzip.decompress((raw / 'field-controls/host-differential.json.gz').read_bytes()))
assert len(fields) == 36 and host['pairs'] == 513 and not host['differences']
broad = json.load(open(raw / 'object-control-comparison.json'))
assert broad == dict(baseline_failure='caller', candidate_failure='caller',
                     inference_counts_equal=True, body_diff='')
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
        'No fresh KVM load, runtime activation or full-image census; cold preparation supplies no admission credit')
add('scope', 'historical_entry_check_names', 709, 709)
add('scope', 'retained_units', 673, 673, '36 retained units unavailable')
add('audit', 'input_bitcode_unchanged', 673, 673, 'Read-only old/new ABI audits over all available units')
add('audit', 'changed_verdicts', 0, 1, 'Only zstd_reset_dstream; logical_argument_layout to compatible')
for key, count in sorted(collections.Counter(outcome(x) for x in before.values()).items()):
    add('cold_entry_outcome', key, count, sum(outcome(x) == key for x in after.values()),
        'Exhaustive historical 709-name group; not all image functions')
add('emitted_object', 'zstd_reset_dstream_bytes', 20456, 20456,
    'Entire emitted ELF is byte-identical, including instructions, BTF, contracts and relocations')
add('source_proof', 'inlined_complete_definition', 'opaque declaration', 'original source definition',
    'Requires original inline scope/signature, complete native layout, actual source struct/field index/offset/width, and the existing closed scalar-use audit; no metadata or instruction rewrite')
add('controls', 'new_CLI_ABI_cases', 0, 22,
    'Missing witness, inferred current type only, altered source type/member/sign, wrong physical type/name, byte offsets, pointer loads and unknown forwarding remain refused')
add('controls', 'existing_field_layout_cases', 36, 36,
    'Existing comparison tool optional; candidate-only regression arm retains all positive/negative expectations')
add('controls', 'host_return_and_complete_state_pairs', 0, 4609,
    '4096 native C versus actual cross-TU inlined bodies, plus 513 existing field controls; no KVM claim')
add('compiler_builds', 'entry_ABI_register_entry_type_pass', '', 3, 'LLVM18.1.3/BPFv3; no kernel/verifier change')
add('broader_object_typing_suite', 'caller_assertion', 'fails', 'fails',
    'Pre-existing failure reproduced with frozen baseline and candidate; inferred counts and generated bodies match; this suite is not claimed passing')
for name in sorted(before):
    b, a = before[name], after[name]
    add('entry_root', name, outcome(b), outcome(a), json.dumps(dict(
        id=b.get('id'), historical_reason=b['historical_reason'],
        historically_linked=b['historically_linked'], changed_ABI_verdict=name == 'zstd_reset_dstream',
        fresh_admission='unmeasured'), separators=(',', ':')))
with (out / 'comparison.csv').open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=columns, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
assert (out / 'comparison.csv').stat().st_size < 1000000
(out / 'analysis.md').write_text(
    '**One opaque-source ABI refusal repaired; demonstrated whole-image linked/admitted/closure gain 0.** '
    'The compiler uses zstd_reset_dstream’s original inlined complete definition only after native '
    'layout and source GEP field checks; a current inferred type alone cannot qualify. Across all '
    '709 historical entry_check names (673 retained units, 36 unavailable), only this ABI verdict '
    'changes: cold prepared entries 281→282 and logical-layout refusals 8→7. All audit inputs '
    'and the complete 20,456-byte emitted object remain unchanged. Three tools build; 58 dedicated '
    'ABI controls and 4,609 host return/state pairs pass. The broader object-typing suite still '
    'fails caller in both frozen baseline and candidate, with matching counts and bodies. '
    'No fresh KVM admission or activation is claimed. [CSV](comparison.csv); '
    'raw: `results/p-entry-inlined-objects-20261024/`; '
    '[baseline and raw references](../native-array-entry-20261024/analysis.md).\n')
print(len(rows), 'CSV rows', (out / 'comparison.csv').stat().st_size, 'bytes')

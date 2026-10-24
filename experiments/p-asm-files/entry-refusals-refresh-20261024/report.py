from pathlib import Path
import collections
import csv
import gzip
import json

r = Path('/workspaces/repository')
out = Path(__file__).resolve().parent
raw = r / 'results/p-entry-register-refresh-20261024'
runs = ['p-entry-check-refresh-20261024/code-words',
        'p-entry-register-refresh-20261024', 'p-entry-other-refresh-20261024']
before = {x['function']: x for run in runs
          for x in json.load(open(r / 'results' / run / 'refresh.json'))}
assert len(before) == 709
paired = json.load(open(raw / 'paired-register/summary.json'))
changed = {x['function'] for x in paired if not x.get('output_equal', True)}
assert changed == {'__probestub_mm_shrink_slab_start', '__probestub_mm_shrink_slab_end'}
assert sum('before' in x for x in paired) == 673
assert sum(x.get('output_equal', False) for x in paired) == 671
after = dict(before)
for row in json.load(open(r / 'results/p-unused-packet-refresh-20261024/refresh.json')):
    after[row['function']] = row
assert all(after[n]['entry_status'] == 'prepared' for n in changed)
assert all(before[n]['historically_linked'] for n in changed)
rows = []
columns = ['kind', 'item', 'before', 'after', 'delta', 'detail']


def add(kind, item, b='', a='', detail=''):
    rows.append(dict(zip(columns, [kind, item, b, a,
        a - b if isinstance(a, int) and isinstance(b, int) else '', detail])))


def outcome(row):
    if row['stage'] != 'checked':
        return row['stage']
    return row['entry_status'] or 'source_ABI:' + row['after_abi']


for key in ['linked', 'admitted_bodies', 'source_closures']:
    add('whole_image_demonstrated_gain', key, 0, 0,
        'No fresh KVM admission/activation or complete-image load; repaired entries were historically linked')
for key, count in [('canonical_functions', 20965), ('compiled', 15341),
                   ('admitted_bodies', 3428), ('source_closures', 3256)]:
    add('frozen_prior_P_bank', key, count, count,
        'Retained earlier bank, not a new full-image census or upstream-stock admission claim')
add('historical_entry_class', 'all', 709, 709, 'All historical link entry_check names, including previously linked entries')
add('paired_register_preparation', 'retained_units', 673, 673,
    'LLVM18.1.3/BPFv3; all available retained units compared with old/new register-entry tools')
add('paired_register_preparation', 'unchanged_output_bitcode', '', 671,
    'Exact bitcode equality; only two outputs change; no verifier or native runtime changes')
for key, count in sorted(collections.Counter(outcome(x) for x in before.values()).items()):
    add('cold_entry_outcome', key, count, sum(outcome(x) == key for x in after.values()),
        'Preparation only; source ABI refusals are retained explicitly when no emitted entry is selected')
for key, count in sorted(collections.Counter(x.get('register', {}).get('status', 'unavailable')
                                           for x in before.values()).items()):
    add('compiler_entry_outcome', key, count,
        sum(x.get('register', {}).get('status', 'unavailable') == key for x in after.values()))
new = json.load(open(raw / 'unused-controls/summary.json'))
old = json.loads(gzip.decompress((raw / 'register-plugin-controls/summary.json.gz').read_bytes()))
assert len(new['checks']) == 18 and new['host_pairs'] == 4096 and new['mismatches'] == 0
assert len(old['controls']) == 40 and old['host_state_pairs'] == 29477 and old['return_and_state_match']
add('controls', 'new_CLI_and_automatic_pass', 0, len(new['checks']),
    'Opaque unused fields at arities 2/6 repair; observed loads and wrong nominal types still refuse without mutation')
add('controls', 'existing_CLI_and_automatic_pass', 0, len(old['controls']),
    'Pointer width, descriptors, field layout, existing callers, contracts, size permutations and used/unused registers')
add('controls', 'host_return_state_pairs', 0, new['host_pairs'] + old['host_state_pairs'],
    'Separate native host controls only; no KVM execution claim')
for name in sorted(before):
    b, a = before[name], after[name]
    add('entry_root', name, outcome(b), outcome(a), json.dumps(dict(
        id=b.get('id'), historical_reason=b['historical_reason'],
        historically_linked=b['historically_linked'], prior_body_admitted=b.get('prior_body_admitted'),
        register_before=b.get('register', {}).get('status'),
        register_after=a.get('register', {}).get('status'),
        changed_register_output=name in changed, fresh_admission='unmeasured'), separators=(',', ':')))
with (out / 'comparison.csv').open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=columns, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
assert (out / 'comparison.csv').stat().st_size < 1000000
(out / 'analysis.md').write_text(
    '**Two compiler entry refusals repaired; demonstrated whole-image link/admission/closure gain 0.** '
    'All 709 historical entry_check names are accounted for: 673 retained units replay, 36 are unavailable. '
    'After packet inlining, unused opaque address fields need no object extent; both shrink-slab stubs now '
    'pass cold entry preparation (278→280), while thermal_get_trend still refuses its observed field access. '
    'The other 671 register outputs are byte-identical. The largest remaining compiler ABI class is '
    '39 native_register_limit refusals; used native arguments beyond register five remain unsupported. '
    '18 new and 40 existing CLI/pass controls plus 33,573 host return/state comparisons pass. '
    'The frozen P bank remains 15341/20965 compiled, 3428 admitted bodies/3256 closures; no fresh KVM '
    'load or activation is claimed. [CSV](comparison.csv); raw: `results/p-entry-register-refresh-20261024/`, '
    '`results/p-entry-other-refresh-20261024/`, `results/p-entry-check-refresh-20261024/` and '
    '`results/p-unused-packet-refresh-20261024/`.\n')
print(len(rows), 'CSV rows', (out / 'comparison.csv').stat().st_size, 'bytes')

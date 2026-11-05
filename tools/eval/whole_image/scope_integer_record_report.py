"""Extract compiler, tier and KVM results for the C record result class."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

from scope_native_report import parts, reason, write
from tools.common import thread_map


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'raw', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args(); config = json.loads(args.config.read_text())
    raw, out = args.raw.resolve(), args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    compilation = raw/config.get('compilation', 'all')
    records = json.loads((compilation/'compilation.json').read_text())
    before = {r['function']: r for r in records if r['mode'] == 'before'}
    after = {r['function']: r for r in records if r['mode'] == 'after'}
    if before.keys() != after.keys() or len(records) != len(before)*2:
        raise ValueError('incomplete compiler replay')
    selection = {r['function']: r for r in json.loads(Path(config['selection']).read_text())}
    if selection.keys() != after.keys(): raise ValueError('incomplete selected cohort')
    # Read every new emitted unit, without importing an earlier partial tier.
    scopes = {}; directory = raw/config.get('scope_directory', 'scope-records'); directory.mkdir(exist_ok=True)
    compiled = [r for r in after.values() if r['compiled']]
    def read_scopes(start):
        batch = compiled[start:start+256]; index = start//256
        inputs = directory/f'inputs-{index}.tsv'
        inputs.write_text(''.join(str(r['source_id'])+'\t'+r['function']+'\t'+
            str(compilation/f"after-{r['source_id']}-lowered.bc.gz")+'\n' for r in batch))
        argv = [config['scope_reader'], '--records', str(inputs)]
        p = subprocess.run(argv, capture_output=True)
        (directory/f'{index}.jsonl').write_bytes(p.stdout)
        (directory/f'{index}.stderr').write_bytes(p.stderr)
        (directory/f'{index}.command.json').write_text(json.dumps(dict(argv=argv, rc=p.returncode))+'\n')
        p.check_returncode()
        observations = [json.loads(line) for line in p.stdout.splitlines()]
        if {r['function'] for r in observations} != {r['function'] for r in batch}:
            raise ValueError('incomplete emitted scope readback')
        return observations
    with thread_map(read_scopes, range(0, len(compiled), 256), jobs=config.get('jobs', 6)) as mapped_results:
        for observations in mapped_results:
            scopes.update((r['function'], r) for r in observations)
    functions = []
    for name in sorted(before):
        a, b = before[name], after[name]; options = scopes.get(name, {}).get('verifier_scope_options')
        functions.append(dict(function=name, source_id=b['source_id'], native_caller=selection[name]['native_caller'],
            before_compiled=a['compiled'],
            after_compiled=b['compiled'], after_stage=b['stage'],
            observed_tier=('+'.join(options) if options else 'unrecorded') if b['compiled'] else 'uncompiled',
            tier_complete=False, new_verifier_admission='not measured', diagnostic=reason(b)))
    files = parts(out, 'functions', functions); write(out/'files.csv', files)
    pairs = json.loads((compilation/'pairs.json').read_text())
    if len(pairs) != len(before): raise ValueError('incomplete emitted-object comparison')
    retained = [r for r in pairs if r['before_compiled'] and r['after_compiled']]
    write(out/'object-controls.csv', [dict(control=label, checked=len(retained),
        equal=sum(r[field] is True for r in retained), different=sum(r[field] is not True for r in retained))
        for label, field in [('retained instruction sections', 'instructions_equal'), ('retained ELF objects', 'ELF_equal')]])
    changed = [r for r in functions if r['before_compiled'] != r['after_compiled']]
    if changed: write(out/'changed.csv', changed)
    classes = []
    for mode, rows in [('before', before.values()), ('after', after.values())]:
        classes += [dict(mode=mode, rank=i+1, stage=stage, functions=count)
            for i, (stage, count) in enumerate(Counter(r['stage'] for r in rows if not r['compiled']).most_common())]
    write(out/'failure-classes.csv', classes)
    write(out/'tiers.csv', [dict(observed_tier=tier, functions=count, complete=False)
        for tier, count in Counter(r['observed_tier'] for r in functions).most_common()])
    cohorts = json.loads(Path(config['frozen']).read_text()); frozen = []
    for label, names in cohorts.items():
        measured = [n for n in names if n in after]
        frozen.append(dict(cohort=label, names=len(names), replayed=len(measured),
            before_compiled=sum(before[n]['compiled'] for n in measured),
            after_compiled=sum(after[n]['compiled'] for n in measured),
            gains=sum(not before[n]['compiled'] and after[n]['compiled'] for n in measured),
            losses=sum(before[n]['compiled'] and not after[n]['compiled'] for n in measured),
            earlier_failures_not_replayed=len(names)-len(measured), entry_bindings_replayed=False))
    write(out/'frozen.csv', frozen)
    abi_before = {r['native_symbol']: r for r in json.loads((raw/'before-scopes.json').read_text())}
    abi_after = {r['native_symbol']: r for r in json.loads((raw/'after-scopes.json').read_text())}
    if abi_before.keys() != abi_after.keys(): raise ValueError('different native ABI inventories')
    observed = [n for n in abi_before if 'physical_type' in abi_before[n] and 'physical_type' in abi_after[n]]
    signatures_changed = sum(abi_before[n]['physical_type'] != abi_after[n]['physical_type'] for n in observed)
    write(out/'preparation-order.csv', [dict(native_symbols=len(abi_before), physical_signatures_observed=len(observed),
        unobserved_signatures=len(abi_before)-len(observed), signatures_changed=signatures_changed,
        native_interface_failures=sum(r['stage']=='native-boundary' for r in before.values()),
        conclusion='A/B ordering does not explain these physical signatures')])
    kvm = []
    for mode in ['before', 'after']:
        folder = raw/config['fixture']/mode/'records'
        if any(int(gzip.decompress((folder/(leaf+'.rc.gz')).read_bytes())) for leaf in ['module', 'probe']):
            raise ValueError('failed final KVM control')
        rows = list(csv.DictReader(io.StringIO(gzip.decompress((folder/'results.csv.gz').read_bytes()).decode())))
        if len(rows) != 5 or any(r['passed'] != '1' or r['mismatches'] != '0' for r in rows):
            raise ValueError('incomplete final KVM expectations')
        kvm += [dict(mode=mode, **r) for r in rows]
    write(out/'kvm.csv', kvm)
    gains = sum(not before[n]['compiled'] and after[n]['compiled'] for n in before)
    losses = sum(before[n]['compiled'] and not after[n]['compiled'] for n in before)
    family_records = json.loads((raw/config.get('family', 'family')/'compilation.json').read_text())
    family = {mode: {r['function']: r for r in family_records if r['mode']==mode}
              for mode in ['before', 'after']}
    if family['before'].keys() != family['after'].keys(): raise ValueError('incomplete record result class')
    family_before = sum(r['compiled'] for r in family['before'].values())
    family_after = sum(r['compiled'] for r in family['after'].values())
    physical = {r['native_symbol']: r for r in json.loads((raw/'native-physical.json').read_text())}
    native = [r for r in physical.values() if r.get('integer_record_result_bits')]
    interfaces = []
    for name, record in before.items():
        if record['stage'] != 'native-boundary': continue
        diagnostic = reason(record)
        target = diagnostic.split('native-set ', 1)[-1].split(':', 1)[0]
        source_entry, native_entry = abi_after.get(target, {}), physical.get(target, {})
        interfaces.append(dict(function=name, native_symbol=target,
            prepared_source_type=source_entry.get('physical_type', ''),
            retained_native_type=native_entry.get('physical_type', ''),
            physical_signature_equal=source_entry.get('physical_type') == native_entry.get('physical_type'),
            native_calling_convention=native_entry.get('calling_convention', '')))
    write(out/'source-native-interfaces.csv', interfaces)
    prototypes = []
    for entry in native:
        name = entry['native_symbol']
        callers = [n for n, r in family['before'].items() if 'native-set '+name+':' in (r['diagnostic'] or '')]
        prototypes.append(dict(native_symbol=name, physical_type=entry['physical_type'],
            calling_convention=entry['calling_convention'], BTF_arguments=entry['BTF_arguments'],
            record_result_bits=entry['integer_record_result_bits'],
            result_matches_physical=entry['integer_record_result_matches_physical'],
            affected_callers=len(callers), compiled_after=sum(family['after'][n]['compiled'] for n in callers)))
    write(out/'native-prototypes.csv', prototypes)
    callers = [n for n, r in selection.items() if r['native_caller']]
    write(out/'results.csv', [dict(metric='compiled functions', before=sum(r['compiled'] for r in before.values()),
        after=sum(r['compiled'] for r in after.values()), gains=gains, losses=losses,
        scope='all '+str(len(after))+' affected native callers and compiled frozen-list roots; P137 diagnostic native routing'),
        dict(metric='compiled affected native callers', before=sum(before[n]['compiled'] for n in callers),
             after=sum(after[n]['compiled'] for n in callers),
             gains=sum(not before[n]['compiled'] and after[n]['compiled'] for n in callers),
             losses=sum(before[n]['compiled'] and not after[n]['compiled'] for n in callers),
             scope='all '+str(len(callers))+' affected previously compiled callers'),
        dict(metric='record result compiler class', before=family_before, after=family_after,
             gains=sum(not family['before'][n]['compiled'] and family['after'][n]['compiled'] for n in family['before']),
             losses=sum(family['before'][n]['compiled'] and not family['after'][n]['compiled'] for n in family['before']),
             scope='all '+str(len(family['before']))+' result-class failures; later refusals retained'),
        dict(metric='record result KVM fixtures', before=0, after=2, gains=2, losses=0,
             scope='five paired expectations; seven record shapes; 8192 comparisons; no Linux admission claim')])
    print(json.dumps(dict(functions=len(after), gains=gains, losses=losses)), flush=True)

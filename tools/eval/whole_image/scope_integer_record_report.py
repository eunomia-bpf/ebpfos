"""Extract compiler, tier and KVM results for the C record result class."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path

from scope_native_report import parts, reason, write, compiler_rows
from tools.common import write_csv as write_table
from tools.common import thread_map, run_logged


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
    selection = {r['function']: r for r in json.loads(Path(config['selection']).read_text())}
    # Read every new emitted unit, without importing an earlier partial tier.
    scopes = {}; directory = raw/config.get('scope_directory', 'scope-records'); directory.mkdir(exist_ok=True)
    compiled = [r for r in after.values() if r['compiled']]
    def read_scopes(start):
        batch = compiled[start:start+256]; index = start//256
        inputs = directory/f'inputs-{index}.tsv'
        inputs.write_text(''.join(str(r['source_id'])+'\t'+r['function']+'\t'+
            str(compilation/f"after-{r['source_id']}-lowered.bc.gz")+'\n' for r in batch))
        argv = [config['scope_reader'], '--records', str(inputs)]
        p = run_logged(argv, stdout_log=directory/f'{index}.jsonl', stderr_log=directory/f'{index}.stderr',
                       record=directory/f'{index}.command.json', indent=None, newline='\n', log_first=True)
        observations = [json.loads(line) for line in p.stdout.splitlines()]
        return observations
    with thread_map(read_scopes, range(0, len(compiled), 256), jobs=config.get('jobs', 6)) as mapped_results:
        for observations in mapped_results:
            scopes.update((r['function'], r) for r in observations)
    functions=compiler_rows(before,after,selection,scopes)
    files=parts(out,'functions',functions);write_table(out/'files.csv',files,['file','rows'])
    pairs = json.loads((compilation/'pairs.json').read_text())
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
    write_table(out/'failure-classes.csv',classes,['mode','rank','stage','functions'])
    write(out/'tiers.csv', [dict(observed_tier=tier, functions=count, complete=False)
        for tier, count in Counter(r['observed_tier'] for r in functions).most_common()])
    cohorts = json.loads(Path(config['frozen']).read_text()); frozen = []
    for label, names in cohorts.items():
        measured = [n for n in names if n in after]
        frozen.append(dict(cohort=label, names=len(names), replayed=len(measured),
            before_compiled=sum(before.get(n,{}).get('compiled') is True for n in names),
            after_compiled=sum(after[n]['compiled'] for n in measured),
            gains=sum(before.get(n,{}).get('compiled') is False and after[n]['compiled'] is True for n in measured),
            losses=sum(before.get(n,{}).get('compiled') is True and after[n]['compiled'] is False for n in measured),
            earlier_failures_not_replayed=sum(before.get(n,{}).get('compiled') is False and n not in after for n in names),
            unobserved_after=len(names)-len(measured),entry_bindings_replayed=False))
    write(out/'frozen.csv', frozen)
    abi_before = {r['native_symbol']: r for r in json.loads((raw/'before-scopes.json').read_text())}
    abi_after = {r['native_symbol']: r for r in json.loads((raw/'after-scopes.json').read_text())}
    observed=[n for n in abi_before.keys() & abi_after.keys() if 'physical_type' in abi_before[n] and 'physical_type' in abi_after[n]]
    signatures_changed = sum(abi_before[n]['physical_type'] != abi_after[n]['physical_type'] for n in observed)
    write(out/'preparation-order.csv', [dict(native_symbols=len(abi_before.keys() | abi_after.keys()), physical_signatures_observed=len(observed),
        unobserved_signatures=len(abi_before.keys() | abi_after.keys())-len(observed), signatures_changed=signatures_changed,
        native_interface_failures=sum(r['stage']=='native-boundary' for r in before.values()),
        conclusion='available paired physical signatures; absent observations remain unknown')])
    kvm=[];fixture_status=[]
    for mode in ['before', 'after']:
        folder = raw/config['fixture']/mode/'records'
        statuses={leaf+'_rc':int(gzip.decompress((folder/(leaf+'.rc.gz')).read_bytes())) for leaf in ['module','probe']}
        rows = list(csv.DictReader(io.StringIO(gzip.decompress((folder/'results.csv.gz').read_bytes()).decode())))
        fixture_status.append(dict(mode=mode,observed_rows=len(rows),**statuses))
        kvm += [dict(mode=mode,**statuses,**r) for r in rows]
    write(out/'kvm.csv',kvm);write(out/'fixture-status.csv',fixture_status)
    gains = sum(before[n]['compiled'] is False and after[n]['compiled'] is True for n in before.keys() & after.keys())
    losses = sum(before[n]['compiled'] is True and after[n]['compiled'] is False for n in before.keys() & after.keys())
    family_records = json.loads((raw/config.get('family', 'family')/'compilation.json').read_text())
    family = {mode: {r['function']: r for r in family_records if r['mode']==mode}
              for mode in ['before', 'after']}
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
            physical_signature_equal=(source_entry['physical_type']==native_entry['physical_type'] if 'physical_type' in source_entry and 'physical_type' in native_entry else None),
            native_calling_convention=native_entry.get('calling_convention', '')))
    write_table(out/'source-native-interfaces.csv',interfaces,['function','native_symbol','prepared_source_type','retained_native_type','physical_signature_equal','native_calling_convention'])
    prototypes = []
    for entry in native:
        name = entry['native_symbol']
        callers = [n for n, r in family['before'].items() if 'native-set '+name+':' in (r['diagnostic'] or '')]
        prototypes.append(dict(native_symbol=name, physical_type=entry['physical_type'],
            calling_convention=entry['calling_convention'], BTF_arguments=entry['BTF_arguments'],
            record_result_bits=entry['integer_record_result_bits'],
            result_matches_physical=entry['integer_record_result_matches_physical'],
            affected_callers=len(callers), compiled_after=sum(family['after'].get(n,{}).get('compiled') is True for n in callers)))
    write_table(out/'native-prototypes.csv',prototypes,['native_symbol','physical_type','calling_convention','BTF_arguments','record_result_bits','result_matches_physical','affected_callers','compiled_after'])
    callers = [n for n, r in selection.items() if r['native_caller']]
    write(out/'results.csv', [dict(metric='compiled functions', before=sum(r['compiled'] for r in before.values()),
        after=sum(r['compiled'] for r in after.values()), gains=gains, losses=losses,
        scope='available native caller and frozen-name compiler observations'),
        dict(metric='compiled affected native callers', before=sum(before.get(n,{}).get('compiled') is True for n in callers),
             after=sum(after.get(n,{}).get('compiled') is True for n in callers),
             gains=sum(before.get(n,{}).get('compiled') is False and after.get(n,{}).get('compiled') is True for n in callers),
             losses=sum(before.get(n,{}).get('compiled') is True and after.get(n,{}).get('compiled') is False for n in callers),
             scope='all '+str(len(callers))+' affected previously compiled callers'),
        dict(metric='record result compiler class', before=family_before, after=family_after,
             gains=sum(family['before'][n]['compiled'] is False and family['after'][n]['compiled'] is True for n in family['before'].keys() & family['after'].keys()),
             losses=sum(family['before'][n]['compiled'] is True and family['after'][n]['compiled'] is False for n in family['before'].keys() & family['after'].keys()),
             scope='all '+str(len(family['before']))+' result-class failures; later refusals retained'),
        dict(metric='record result control observations',before=None,after=len(kvm),gains=None,losses=None,
             scope='saved rows and per-process return codes; no Linux admission claim')])
    print(json.dumps(dict(functions=len(after), gains=gains, losses=losses)), flush=True)

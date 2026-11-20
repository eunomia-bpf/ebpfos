"""Read whole-function native registration and compiler-class measurements."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
import re
from pathlib import Path
from tools.common import write_csv as write_table
from tools.common import json_lines


def write(path, rows):
    write_table(path, rows)


def parts(out, prefix, rows):
    index = []
    for start in range(0, len(rows), 1000):
        leaf = f'{prefix}-{start//1000+1:03d}.csv'
        write(out/leaf, rows[start:start+1000]); index.append(dict(file=leaf, rows=min(1000,len(rows)-start)))
    return index


def reason(record):
    text = record.get('diagnostic') or ''
    for marker in ['LLVM ERROR:', 'error:']:
        if marker in text: return text.split(marker, 1)[1].splitlines()[0][:400]
    return text.splitlines()[0][:400] if text else ''


def compiler_rows(before,after,selection,scopes):
    result=[]
    for name in sorted(before.keys() | after.keys() | selection.keys()):
        a,b=before.get(name,{}),after.get(name,{})
        options=scopes.get(name,{}).get('verifier_scope_options')
        compiled=b.get('compiled')
        result.append(dict(function=name,source_id=b.get('source_id'),
            native_caller=selection.get(name,{}).get('native_caller'),
            before_compiled=a.get('compiled'),after_compiled=compiled,after_stage=b.get('stage'),
            observed_tier=(('+'.join(options) if options else 'unrecorded') if compiled is True else
                           'uncompiled' if compiled is False else 'unrecorded'),
            tier_complete=False,new_verifier_admission='not measured',diagnostic=reason(b)))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'raw', 'out']: parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args(); config = json.loads(args.config.read_text())
    raw, out = args.raw, args.out; out.mkdir(parents=True, exist_ok=True)
    source = Path(config['source'])
    selection = json.loads((raw/'selection.json').read_text())
    selected = {r['function']: r for r in selection}
    facts = json.loads((raw/'current-image-compile/compilation.json').read_text())
    before = {r['function']: r for r in facts if r['mode']=='before'}
    after = {r['function']: r for r in facts if r['mode']=='after'}
    scopes = {r['function']: r for p in sorted((raw/'scope-records').glob('*.jsonl'))
              for line in p.read_text().splitlines() if (r := json.loads(line))}
    registrations = json.loads((raw/'current-image-registration.json').read_text())
    old_abi = {r['native_symbol']: r for r in json.loads((raw/'native-abi/entry-owners.json').read_text())}
    new_abi = {r['native_symbol']: r for r in json.loads((raw/'native-abi/owner-retained-entries.json').read_text())}
    added = {r['native_symbol'] for r in registrations['entries'] if r['status']=='selected'}
    summary = []
    def metric(name,a,b,scope,pairs=None):
        summary.append(dict(metric=name,before=a,after=b,net_observed_change=b-a,
            gains=sum(x is False and y is True for x,y in pairs) if pairs is not None else None,
            losses=sum(x is True and y is False for x,y in pairs) if pairs is not None else None,scope=scope))
    metric('assembly candidates with native registration', registrations['existing'],
           registrations['existing']+registrations['additional'], 'all 2256 assembly failures')
    metric('registered native entries', len(old_abi)-len(added & old_abi.keys()), len(new_abi), 'actual image; includes existing non-assembly interfaces')
    metric('C calling convention', sum(old_abi[n].get('calling_convention')==0 for n in added & old_abi.keys()),
           sum(new_abi[n].get('calling_convention')==0 for n in added & new_abi.keys()), 'all added native entries')
    metric('BTF and physical argument counts equal', sum(old_abi[n].get('BTF_arity_matches_physical') is True for n in added & old_abi.keys()),
           sum(new_abi[n].get('BTF_arity_matches_physical') is True for n in added & new_abi.keys()),
           'diagnostic only; C aggregate and variadic representations can differ')
    metric('compiled functions', sum(r['compiled'] for r in before.values()), sum(r['compiled'] for r in after.values()),
           'available compiler observations',[(before[n]['compiled'],after[n]['compiled']) for n in before.keys() & after.keys()])
    callers = [n for n,r in selected.items() if r['native_caller']]
    metric('compiled affected callers',sum(before.get(n,{}).get('compiled') is True for n in callers),
           sum(after.get(n,{}).get('compiled') is True for n in callers),'observed affected callers',
           [(before.get(n,{}).get('compiled'),after.get(n,{}).get('compiled')) for n in callers])
    write(out/'results.csv', summary)
    functions=compiler_rows(before,after,selected,scopes)
    losses=[row for row in functions if row['before_compiled'] is True and row['after_compiled'] is False]
    files=parts(out,'functions',functions)
    write_table(out/'losses.csv',losses,list(functions[0]) if functions else ['function','before_compiled','after_compiled'])
    native = []
    for r in registrations['entries']:
        native.append(dict(function=r['function'], native_symbol=r['native_symbol'], status=r['status'],
            declared_native_exception=r['status'] in ['selected','existing'],
            observed_tier='native' if r['status'] in ['selected','existing'] else 'uncompiled', tier_complete=False,
            reason=r.get('reason','')))
    files += parts(out, 'native-functions', native)
    abi = []
    for name in sorted(new_abi):
        a,b=old_abi.get(name,{}),new_abi[name]
        abi.append(dict(native_symbol=name, added=name in added, before_convention=a.get('calling_convention',''),
            after_convention=b.get('calling_convention',''), before_physical_arguments=a.get('physical_arguments',''),
            after_physical_arguments=b.get('physical_arguments',''), BTF_arguments=b.get('BTF_arguments',''),
            source_arguments=b.get('source_arguments',''), scalar_source_layout_observed=b.get('source_register_layout',''),
            observation=b['status']))
    files += parts(out,'native-abi',abi);write_table(out/'files.csv',files,['file','rows'])
    cohorts=json.loads(Path(config['frozen']).read_text()); frozen=[]
    for label,names in cohorts.items():
        measured=[n for n in names if n in after]
        frozen.append(dict(cohort=label,names=len(names),replayed=len(measured),before_compiled=sum(before.get(n,{}).get('compiled') is True for n in names),
            after_compiled=sum(after[n]['compiled'] for n in measured),losses=sum(before.get(n,{}).get('compiled') is True and after[n]['compiled'] is False for n in measured),
            earlier_failures_not_replayed=sum(before.get(n,{}).get('compiled') is False and n not in after for n in names),
            unobserved_after=len(names)-len(measured),entry_bindings_replayed=False))
    write(out/'frozen.csv',frozen)
    write_table(out/'failure-classes.csv',[dict(rank=i+1,stage=s,functions=n)
        for i,(s,n) in enumerate(Counter(r['stage']for r in after.values()if not r['compiled']).most_common())],['rank','stage','functions'])
    write(out/'tiers.csv',[dict(observed_tier=s,functions=n,complete=False)
        for s,n in Counter(r['observed_tier']for r in functions).most_common()])
    terminal=list(json_lines(source/'compilation-only.jsonl.gz'))
    write_table(out/'source-failure-classes.csv',[dict(rank=i+1,stage=s,functions=n)
        for i,(s,n) in enumerate(Counter(r['compiler_stage']for r in terminal if not r['compiled']).most_common())],['rank','stage','functions'])
    def read(label, leaf):
        return gzip.decompress((raw/label/'fixture'/(leaf+'.gz')).read_bytes()).decode()
    calls=list(csv.DictReader(io.StringIO(read('callx-controls-final','results.csv'))))
    native=list(csv.DictReader(io.StringIO(read('abi-controls-final','results.csv'))))
    call_launch=int(read('callx-controls-final','launch.rc').strip())
    native_launch=int(read('abi-controls-final','launch.rc').strip())
    compared=re.search(r'native_BPF_pairs=(\d+) pointer_runs=(\d+) errors=(\d+)',
                       read('callx-controls-final','probe.stderr'))
    kvm=[dict(control=r['program'],load_rc=r['load_rc'],passed=r['passed'],fixture_rc=call_launch,
              comparisons='',pointer_runs='',scope='saved callx control') for r in calls]
    kvm.extend(dict(control='retained unused C argument '+str(i),load_rc=native_launch,fixture_rc=native_launch,
        passed=((native_launch==0 and r['oracle_errors']=='0' and r['mismatches']=='0') if 'oracle_errors' in r and 'mismatches' in r else None),
        comparisons=r.get('native_comparisons'),pointer_runs=0,scope='saved whole native fixture') for i,r in enumerate(native))
    kvm.append(dict(control='callx execution comparisons',load_rc=call_launch,fixture_rc=call_launch,
        passed=(call_launch==0 and compared[3]=='0') if compared else None,
        comparisons=compared[1] if compared else None,pointer_runs=compared[2] if compared else None,
        scope='saved callx fixture counters'))
    write(out/'kvm.csv',kvm)
    registration=[]
    for label in ['callx-controls-final','abi-controls-final']:
        observations=re.findall(r'native kfunc set: count=(\d+) registration=(-?\d+) replacement=(-?\d+)',read(label,'kernel.log'))
        registration.extend(dict(control=label,count=int(count),registration=int(code),replacement=int(replacement))
                            for count,code,replacement in observations)
        if not observations:registration.append(dict(control=label,count=None,registration=None,replacement=None))
    write(out/'registration.csv',registration)
    print(json.dumps(summary),flush=True)

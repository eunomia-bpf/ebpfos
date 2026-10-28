"""Read whole-function native registration and compiler-class measurements."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
import re
from pathlib import Path


def write(path, rows):
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    if path.stat().st_size > 1024 * 1024:
        raise ValueError('split oversized CSV: '+str(path))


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
    if set(before)!=set(selected) or set(after)!=set(selected) or len(facts)!=2*len(selected):
        raise ValueError('incomplete compiler cohort')
    scopes = {r['function']: r for p in sorted((raw/'scope-records').glob('*.jsonl'))
              for line in p.read_text().splitlines() if (r := json.loads(line))}
    if set(scopes)!={name for name,row in after.items() if row['compiled']}:
        raise ValueError('incomplete emitted-unit scope readback')
    registrations = json.loads((raw/'current-image-registration.json').read_text())
    old_abi = {r['native_symbol']: r for r in json.loads((raw/'native-abi/entry-owners.json').read_text())}
    new_abi = {r['native_symbol']: r for r in json.loads((raw/'native-abi/owner-retained-entries.json').read_text())}
    added = {r['native_symbol'] for r in registrations['entries'] if r['status']=='selected'}
    if not added<=old_abi.keys() or not added<=new_abi.keys(): raise ValueError('missing native entries')
    summary = []
    def metric(name, a, b, scope):
        summary.append(dict(metric=name, before=a, after=b, gains=max(0,b-a), losses=max(0,a-b), scope=scope))
    metric('assembly candidates with native registration', registrations['existing'],
           registrations['existing']+registrations['additional'], 'all 2256 assembly failures')
    metric('registered native entries', len(old_abi)-len(added), len(new_abi), 'actual image; includes existing non-assembly interfaces')
    metric('C calling convention', sum(old_abi[n].get('calling_convention')==0 for n in added),
           sum(new_abi[n].get('calling_convention')==0 for n in added), 'all added native entries')
    metric('BTF and physical argument counts equal', sum(old_abi[n].get('BTF_arity_matches_physical') is True for n in added),
           sum(new_abi[n].get('BTF_arity_matches_physical') is True for n in added),
           'diagnostic only; C aggregate and variadic representations can differ')
    metric('compiled functions', sum(r['compiled'] for r in before.values()), sum(r['compiled'] for r in after.values()),
           'complete affected caller and compiled frozen-name union; refreshed image and native selection')
    callers = [n for n,r in selected.items() if r['native_caller']]
    metric('compiled affected callers', len(callers), sum(after[n]['compiled'] for n in callers), 'all affected current compiled callers')
    write(out/'results.csv', summary)
    functions = []; losses = []
    for name in sorted(selected):
        a, b = before[name], after[name]
        options = scopes.get(name, {}).get('verifier_scope_options')
        functions.append(dict(function=name, source_id=b['source_id'], native_caller=selected[name]['native_caller'],
            before_compiled=a['compiled'], after_compiled=b['compiled'], after_stage=b['stage'],
            observed_tier=('+'.join(options) if options else 'unrecorded') if b['compiled'] else 'uncompiled',
            tier_complete=False, new_verifier_admission='not measured', diagnostic=reason(b)))
        if a['compiled'] and not b['compiled']: losses.append(functions[-1])
    files = parts(out, 'functions', functions); write(out/'losses.csv', losses)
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
    files += parts(out, 'native-abi', abi); write(out/'files.csv',files)
    cohorts=json.loads(Path(config['frozen']).read_text()); frozen=[]
    for label,names in cohorts.items():
        measured=[n for n in names if n in after]
        frozen.append(dict(cohort=label,names=len(names),replayed=len(measured),before_compiled=len(measured),
            after_compiled=sum(after[n]['compiled'] for n in measured),losses=sum(not after[n]['compiled'] for n in measured),
            earlier_failures_not_replayed=len(names)-len(measured),entry_bindings_replayed=False))
    write(out/'frozen.csv',frozen)
    write(out/'failure-classes.csv',[dict(rank=i+1,stage=s,functions=n)
        for i,(s,n) in enumerate(Counter(r['stage']for r in after.values()if not r['compiled']).most_common())])
    write(out/'tiers.csv',[dict(observed_tier=s,functions=n,complete=False)
        for s,n in Counter(r['observed_tier']for r in functions).most_common()])
    with gzip.open(source/'compilation-only.jsonl.gz','rt')as stream:
        terminal=[json.loads(line)for line in stream]
    write(out/'source-failure-classes.csv',[dict(rank=i+1,stage=s,functions=n)
        for i,(s,n) in enumerate(Counter(r['compiler_stage']for r in terminal if not r['compiled']).most_common())])
    def read(label, leaf):
        return gzip.decompress((raw/label/'fixture'/(leaf+'.gz')).read_bytes()).decode()
    calls=list(csv.DictReader(io.StringIO(read('callx-controls-final','results.csv'))))
    native=list(csv.DictReader(io.StringIO(read('abi-controls-final','results.csv'))))
    if read('callx-controls-final','launch.rc').strip()!='0' or read('abi-controls-final','launch.rc').strip()!='0':
        raise ValueError('incomplete final guest control')
    if len(calls)!=14 or not all(r['passed']=='1' for r in calls) or len(native)!=1:
        raise ValueError('failed final guest controls')
    if native[0]['oracle_errors']!='0' or native[0]['mismatches']!='0':
        raise ValueError('native C entry mismatches')
    compared=re.search(r'native_BPF_pairs=(\d+) pointer_runs=(\d+) errors=(\d+)',
                      read('callx-controls-final','probe.stderr'))
    if not compared or compared[3]!='0': raise ValueError('missing callx execution results')
    write(out/'kvm.csv',[dict(control=r['program'],load_rc=r['load_rc'],passed=r['passed'],
        comparisons='',pointer_runs='',scope='existing callx regression')for r in calls]+
        [dict(control='retained unused C argument',load_rc=0,passed=True,
              comparisons=native[0]['native_comparisons'],pointer_runs=0,scope='whole native fixture function'),
         dict(control='callx execution comparisons',load_rc=0,passed=True,
              comparisons=compared[1],pointer_runs=compared[2],scope='existing callx fixtures')])
    for label in ['callx-controls-final','abi-controls-final']:
        if 'native kfunc set: count=2175 registration=0 replacement=0' not in read(label,'kernel.log'):
            raise ValueError('native registration did not complete')
    print(json.dumps(summary),flush=True)

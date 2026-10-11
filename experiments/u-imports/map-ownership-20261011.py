#!/usr/bin/env python3
"""Replay three unchanged WK regression objects; never a whole-image run."""
import csv, gzip, hashlib, importlib.util, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT/'.build/u-map-ownership'
RAW = ROOT/'results/u-map-ownership-20261011'
WK = ROOT/'results/wk-20261011T020934Z'

def pack(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(data))

def main():
    global RAW
    if len(sys.argv)>1:
        if sys.argv[1] == '--differential':
            differential(); return
        if sys.argv[1] == '--regressions':
            regressions(); return
        if sys.argv[1] != '--paired': raise ValueError(sys.argv[1])
        RAW=RAW/'paired'
    RAW.mkdir()
    spec = importlib.util.spec_from_file_location('map_guest', ROOT/'experiments/u-imports/atomic-retry-20261011.py')
    helper = importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
    helper.BUILD, helper.RAW = BUILD, RAW
    identity = json.loads(gzip.decompress((WK/'identity.json.gz').read_bytes()))
    image = Path(identity['kernel_build'])/'arch/x86/boot/bzImage'
    assert hashlib.file_digest(image.open('rb'), 'sha256').hexdigest() == identity['input']['image.bzImage']
    ids = ['18', '22', '66']
    files = [(BUILD/p, p) for p in ['loader-old', 'loader-new', 'fields', *[i+'.o' for i in ids]]]
    commands = '/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'
    commands += '\n'.join('/loader-'+v+' /'+i+'.o /output/'+v+'-'+i+' /fields > /output/'+v+'-'+i+'.libbpf 2>&1' for v in ['old', 'new'] for i in ids)
    for path, name in files:
        pack(RAW/'artifacts'/(name+'.gz'), path.read_bytes())
    for path in [Path(__file__), ROOT/'tools/componentizer/whole_kernel/batch_load.cpp']:
        pack(RAW/'sources'/(path.name+'.gz'), path.read_bytes())
    pack(RAW/'identity.json.gz', json.dumps(dict(image=identity['input']['image.bzImage'],
        wk=str(WK), artifacts={name:hashlib.sha256(path.read_bytes()).hexdigest() for path,name in files}), indent=2).encode())
    outputs = helper.guest('paired-load', image, commands, files)
    for name, data in outputs.items(): pack(RAW/'outputs'/(name+'.gz'), data)
    for i in ids:
        for v in ['old','new']: print(v, i, outputs.get(v+'-'+i+'.json', b'').decode(), flush=True)

def differential():
    raw=RAW/'differential';raw.mkdir()
    spec=importlib.util.spec_from_file_location('map_diff',ROOT/'experiments/u-imports/atomic-retry-20261011.py')
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    helper.BUILD,helper.RAW=BUILD,raw
    for p in ['source.bc','context.bc','source.o','source.fields','source.sites','native','bpf','build-commands.json']:
        pack(raw/'artifacts'/(p+'.gz'),(BUILD/p).read_bytes())
    for p in BUILD.glob('build-*.log'):pack(raw/'diagnostics'/(p.name+'.gz'),p.read_bytes())
    for p in (BUILD/'compile-logs').glob('*'):pack(raw/'diagnostics'/p.name,p.read_bytes())
    for p in [Path(__file__),ROOT/'tests/typed-kernel-memory/map_state_source.c',ROOT/'tests/typed-kernel-memory/map_state_execute.cpp']:
        pack(raw/'sources'/(p.name+'.gz'),p.read_bytes())
    image=ROOT/'.build/wk-typed-store-094d11884/image/arch/x86/boot/bzImage'
    candidate=helper.guest('map-effects',image,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n/bpf /source.o /source.fields > /output/execution.csv 2> /output/execution.stderr\necho EXECUTION_RC=$?',[(BUILD/p,p) for p in ['bpf','source.o','source.fields']])
    native=helper.guest('native-effects',helper.CANONICAL/'image.bzImage','/native > /output/execution.csv 2> /output/execution.stderr\necho EXECUTION_RC=$?',[(BUILD/'native','native')])
    for label,outputs in [('candidate',candidate),('native',native)]:
        for name,data in outputs.items():pack(raw/label/(name+'.gz'),data)
    print('records',len(candidate.get('execution.csv',b'').splitlines()),len(native.get('execution.csv',b'').splitlines()),'equal',candidate.get('execution.csv')==native.get('execution.csv'),flush=True)
    print(candidate.get('execution.stderr',b'').decode()[-1600:],flush=True)

def regressions():
    """Only the two original U bodies still lacking current WK admission."""
    raw = RAW/'regressions'; raw.mkdir()
    build = BUILD/'regressions'; build.mkdir()
    names = {r['function'] for r in csv.DictReader(
        (ROOT/'experiments/u-imports/wk-regression-checkpoint-20261010.csv').open())
        if r['group'] == 'original U loop/store regression'}
    with gzip.open(WK/'per-function.jsonl.gz', 'rt') as source:
        rows = [r for line in source if (r := json.loads(line))['function'] in names]
    assert len(rows) == 14
    pending = [r for r in rows if not r['own_body_admitted']]
    assert {r['function'] for r in pending} == {'init_cea_offsets', 'nr_processes'}
    identity = json.loads(gzip.decompress((WK/'identity.json.gz').read_bytes()))
    image = Path(identity['kernel_build'])/'arch/x86/boot/bzImage'
    assert hashlib.file_digest(image.open('rb'), 'sha256').hexdigest() == identity['input']['image.bzImage']
    inputs = json.loads(gzip.decompress((WK/'verdict-cache-inputs.json.gz').read_bytes()))
    files = [(BUILD/p, p) for p in ['loader-old', 'loader-new', 'fields']]
    for row in pending:
        name = str(row['id'])+'.o'; digest = inputs['objects'][str(row['id'])]
        payload = gzip.decompress((ROOT/'results/wk-cache/blobs'/digest[:2]/(digest+'.gz')).read_bytes())
        assert hashlib.sha256(payload).hexdigest() == digest and payload.startswith(b'\x7fELF')
        (build/name).write_bytes(payload); files.append((build/name, name))
    commands = '/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'
    commands += '\n'.join('/loader-'+v+' /'+str(r['id'])+'.o /output/'+v+'-'+str(r['id'])+
        ' /fields > /output/'+v+'-'+str(r['id'])+'.libbpf 2>&1' for v in ['old', 'new'] for r in pending)
    spec = importlib.util.spec_from_file_location('regression_guest', ROOT/'experiments/u-imports/atomic-retry-20261011.py')
    helper = importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
    helper.BUILD, helper.RAW = build, raw
    for path, name in files: pack(raw/'artifacts'/(name+'.gz'), path.read_bytes())
    pack(raw/'sources/map-ownership-20261011.py.gz', Path(__file__).read_bytes())
    pack(raw/'wk-original-regressions.json.gz', json.dumps(rows, indent=2).encode())
    pack(raw/'identity.json.gz', json.dumps(dict(image=identity['input']['image.bzImage'],
        wk=str(WK), artifacts={name:hashlib.sha256(path.read_bytes()).hexdigest() for path,name in files}), indent=2).encode())
    outputs = helper.guest('remaining-regressions', image, commands, files)
    for name, data in outputs.items(): pack(raw/'outputs'/(name+'.gz'), data)
    for row in pending:
        for arm in ['old', 'new']:
            print(row['function'], arm, outputs.get(arm+'-'+str(row['id'])+'.json', b'').decode(), flush=True)

if __name__ == '__main__': main()

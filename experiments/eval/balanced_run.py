#!/usr/bin/env python3
"""Balanced live memory-policy comparisons with unchanged-body and native controls."""
import argparse
import gzip
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-live'))
from component_run import guest,packed


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['library-run','source-run','foundation-run','image','sdk','libbpf','work','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();work,out=a.work.resolve(),a.out.resolve();inputs=work/'inputs';source=work/'source'
    inputs.mkdir(parents=True);source.mkdir();out.mkdir(parents=True,exist_ok=True)
    with tarfile.open(a.library_run/'executed-tools.tar.gz','r|gz')as t:
        for m in t:
            if not m.isfile()or not m.name.startswith('run/inputs/'):continue
            name=m.name.removeprefix('run/inputs/')
            if '/'not in name and name not in ['controller','extra-bench']:(inputs/name).write_bytes(t.extractfile(m).read())
    with tarfile.open(a.foundation_run/'executed-tools.tar.gz','r|gz')as t:
        for m in t:
            if m.isfile()and m.name in ['inputs/field_authority.o','inputs/field_authority_load.o']:(inputs/Path(m.name).name).write_bytes(t.extractfile(m).read())
    with tarfile.open(a.source_run/'executed-source.tar.gz')as t:
        for name in ['experiments/rt-live/ondemand_switch.cpp','experiments/rt-live/function_entries.h','tools/componentizer/idioms/field_authority.h']:
            ms=[m for m in t if m.isfile()and m.name.endswith('/'+name)];assert len(ms)==1
            path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(t.extractfile(ms[0]).read())
    own=['controller.cpp']+[str(p.relative_to(ROOT/'archive/experiments/eval'))for p in (ROOT/'archive/experiments/eval').rglob('*.h')]
    for name in own:
        path=source/'archive/experiments/eval'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes((ROOT/'archive/experiments/eval'/name).read_bytes())
    (source/'experiments/rt-live/function_entries_observe.h').write_bytes((ROOT/'experiments/rt-live/function_entries_observe.h').read_bytes())
    sdk=a.sdk.resolve();inc=['-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib')]
    llvm=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
    argv=['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=272','-DRT_INDEPENDENT_OBJECTS',*inc,'-I/usr/lib/llvm-18/include',str(source/'experiments/eval/controller.cpp'),str(inputs/'field_authority.o'),str(inputs/'field_authority_load.o'),str(a.libbpf.resolve()),*llvm,'-lelf','-lz','-lzstd','-MD','-MF',str(work/'controller.d'),'-o',str(inputs/'controller')]
    r=subprocess.run(argv,capture_output=True);packed(out/'controller-build.log.gz',json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr);r.check_returncode()
    deps={Path(s).resolve()for s in shlex.split((work/'controller.d').read_text().replace('\\\n',' ').split(':',1)[1])}
    with tarfile.open(out/'built-source.tar.gz','w:gz')as t:
        for path in sorted(deps|{Path(__file__).resolve(),ROOT/'experiments/rt-live/component_run.py',*sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c'}):t.add(path,arcname=str(path).lstrip('/'),recursive=False)
    packed(out/'compiler-versions.txt.gz',subprocess.check_output(['clang++-18','--version']))
    original=json.loads((inputs/'functions.json').read_text());assert len(original)==1 and original[0]['function']=='is_mergeable_anon_vma'
    identical=json.loads(json.dumps(original));identical[0]['next_object']=identical[0]['object'];identical[0]['next_fields']=identical[0]['fields']
    (inputs/'functions-policy.json').write_text(json.dumps(original,indent=2));(inputs/'functions-identical.json').write_text(json.dumps(identical,indent=2))
    packed(out/'method.json.gz',json.dumps(dict(argv=sys.argv,blocks=8,order='xorshift32 seed chooses ABBA or BAAB per block',trials=32,warm_batches_per_trial=1,measured_batches_per_trial=1,updates_per_batch=16384,cow_snapshots_per_batch=16,timing_includes_cow=True,persistent_allocation=True,configuration=['default-locked','explicit-unlock'],arms=['native','identical original/original','policy original/revised'],seed_by_repeat=[13,29],counter_seed=13),indent=2).encode())
    plans=[]
    for mode in ['locked','unlocked']:
        for repeat,seed,arms in [('repeat-00',13,['native','identical','policy']),('repeat-01',29,['policy','identical','native'])]:
            plans.extend((Path(mode)/'ordinary'/repeat,arm+'-plain',seed)for arm in arms)
        plans.extend((Path(mode)/'coverage',arm+'-counted',13)for arm in ['identical','policy'])
    for group,arm,seed in plans:
        kind,obs=arm.split('-');configuration=group.parts[0];files={p.name:p for p in inputs.iterdir()if p.is_file()and p.name not in ['field_authority.o','field_authority_load.o']}
        files['functions.json']=inputs/('functions-identical.json'if kind=='identical'else'functions-policy.json')
        launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\nRT_CPU_HOTPLUG=1 EV_ONE_WORKLOAD_ROUND=1 EV_JOB_COUNTS=1 EV_BALANCED_RECORDS='+str(seed)+' EV_SODIUM_UNLOCK='+str(int(configuration=='unlocked'))+' /bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '+('native'if kind=='native'else'compiled')+' '+obs+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
        packed(out/group/(arm+'-launch.sh.gz'),launch.encode());guest(work/'runs'/group/arm,out/group,a.image.resolve(),files,launch,arm)
        base=out/group/arm;rc=int(gzip.decompress((base/'controller.rc.gz').read_bytes()))
        if rc:raise RuntimeError('Controller rc='+str(rc)+'; retain '+str(base))
        s=json.loads(gzip.decompress((base/'summary.json.gz').read_bytes()));print(json.dumps(dict(group=str(group),arm=arm,controller_rc=rc,**s)),flush=True)
        if s['errors']:raise RuntimeError('Retain failed guest: '+str(base))


if __name__=='__main__':main()

#!/usr/bin/env python3
"""Test the existing memory policy through single-mm-user and threaded API callers."""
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
    for name in ['foundation-run','image','sdk','work','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();work,out=a.work.resolve(),a.out.resolve();inputs=work/'inputs';source=work/'source';inputs.mkdir(parents=True);source.mkdir();out.mkdir(parents=True,exist_ok=True)
    with tarfile.open(a.foundation_run/'executed-tools.tar.gz','r|gz')as t:
        for m in t:
            if not m.isfile():continue
            if m.name.startswith('inputs/')and '/'not in m.name.removeprefix('inputs/')and Path(m.name).name not in ['pool-bench','extra-bench','hits.o']:(inputs/Path(m.name).name).write_bytes(t.extractfile(m).read())
            elif m.name.startswith('include/')or m.name=='source/experiments/rt-live/function_entries.h':
                path=work/m.name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(t.extractfile(m).read())
    for name in ['usefulness/sodium_concurrency.c','usefulness/sodium_pool.c','coverage/concurrency_hits.bpf.c']:
        path=source/'archive/experiments/eval'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes((ROOT/'archive/experiments/eval'/name).read_bytes())
    sdk=a.sdk.resolve();includes=['-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib')]
    builds=[('concurrency-bench',['gcc','-O2','-Wall','-Wextra','-pthread','-I'+str(work/'include'),str(source/'experiments/eval/usefulness/sodium_concurrency.c'),str(inputs/'libsodium.so.23'),'-Wl,-rpath,/']),('hits.o',['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-DRT_ENTRY_CAPACITY=272','-DRT_INDEPENDENT_OBJECTS',*includes,'-I/usr/include/x86_64-linux-gnu','-c',str(source/'experiments/eval/coverage/concurrency_hits.bpf.c')])]
    deps=set()
    for label,argv in builds:
        argv+=['-MD','-MF',str(work/(label+'.d')),'-o',str(inputs/label)];r=subprocess.run(argv,capture_output=True);packed(out/(label+'-build.log.gz'),json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr);r.check_returncode()
        deps.update(Path(s).resolve()for s in shlex.split((work/(label+'.d')).read_text().replace('\\\n',' ').split(':',1)[1]))
    (inputs/'extra-bench').write_text('#!/bin/busybox sh\nexec /ld-linux-x86-64.so.2 --library-path / /concurrency-bench "$@"\n')
    with tarfile.open(out/'built-source.tar.gz','w:gz')as t:
        for path in sorted(deps|{Path(__file__).resolve(),ROOT/'experiments/rt-live/component_run.py',*sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c'}):t.add(path,arcname=str(path).lstrip('/'),recursive=False)
    packed(out/'compiler-versions.txt.gz',subprocess.check_output(['gcc','--version'])+subprocess.check_output(['clang-18','--version']))
    packed(out/'dynamic-dependencies.txt.gz',subprocess.check_output(['readelf','-d',str(inputs/'concurrency-bench')]))
    original=json.loads((inputs/'functions.json').read_text());reverse=json.loads(json.dumps(original));assert len(original)==1
    for r in reverse:r['object'],r['next_object']=r['next_object'],r['object'];r['fields'],r['next_fields']=r['next_fields'],r['fields']
    (inputs/'functions-original-first.json').write_text(json.dumps(original));(inputs/'functions-revised-first.json').write_text(json.dumps(reverse))
    packed(out/'method.json.gz',json.dumps(dict(argv=sys.argv,functions=['is_mergeable_anon_vma'],unchanged_full_source_proposal=True,updates_per_worker=16384,words_per_update=32,models=['one/four separate processes','one/four worker threads plus waiting main'],configuration=['default-locked','explicit-unlock'],COW='before and after timed loops, outside thread lifetimes',counter='named timed workers, fexit mm_users/map_count regime and low-byte Boolean',slot_order={'ordinary/repeat-00':['original','revised'],'ordinary/repeat-01':['revised','original'],'coverage':['original','revised']}),indent=2).encode())
    for group,arms in [(Path('ordinary/repeat-00'),['native-plain','compiled-plain']),(Path('ordinary/repeat-01'),['compiled-plain','native-plain']),(Path('coverage'),['native-counted','compiled-counted'])]:
        for arm in arms:
            mode,obs=arm.split('-');files={p.name:p for p in inputs.iterdir()if p.is_file()and p.name not in ['field_authority.o','field_authority_load.o']};files['functions.json']=inputs/('functions-revised-first.json'if str(group)=='ordinary/repeat-01'else'functions-original-first.json')
            launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\nRT_CPU_HOTPLUG=1 EV_ONE_WORKLOAD_ROUND=1 EV_JOB_COUNTS=1 EV_RECOVERY_EXTRA=1 /bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '+mode+' '+obs+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
            packed(out/group/(arm+'-launch.sh.gz'),launch.encode());guest(work/'runs'/group/arm,out/group,a.image.resolve(),files,launch,arm)
            base=out/group/arm;rc=int(gzip.decompress((base/'controller.rc.gz').read_bytes()))
            if rc:raise RuntimeError('Controller rc='+str(rc)+'; retain '+str(base))
            s=json.loads(gzip.decompress((base/'summary.json.gz').read_bytes()));print(json.dumps(dict(group=str(group),arm=arm,controller_rc=rc,**s)),flush=True)
            if s['errors']:raise RuntimeError('Retain failed guest: '+str(base))


if __name__=='__main__':main()

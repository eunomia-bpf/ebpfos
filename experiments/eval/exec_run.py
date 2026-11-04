#!/usr/bin/env python3
"""Run independent exec-started guarded-memory clients on one/four CPUs."""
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
            if m.name.startswith('inputs/')and '/'not in m.name.removeprefix('inputs/')and Path(m.name).name not in ['pool-bench','exec-bench','extra-bench','hits.o']:(inputs/Path(m.name).name).write_bytes(t.extractfile(m).read())
            elif m.name.startswith('include/')or m.name=='source/experiments/rt-live/function_entries.h':
                path=work/m.name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(t.extractfile(m).read())
    for name in ['usefulness/sodium_exec.c','usefulness/sodium_pool.c','coverage/exec_hits.bpf.c']:
        path=source/'archive/experiments/eval'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes((ROOT/'archive/experiments/eval'/name).read_bytes())
    sdk=a.sdk.resolve();includes=['-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib')]
    builds=[('exec-bench',['gcc','-O2','-Wall','-Wextra','-I'+str(work/'include'),str(source/'experiments/eval/usefulness/sodium_exec.c'),str(inputs/'libsodium.so.23'),'-Wl,-rpath,/']),('hits.o',['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-DRT_ENTRY_CAPACITY=272','-DRT_INDEPENDENT_OBJECTS',*includes,'-I/usr/include/x86_64-linux-gnu','-c',str(source/'experiments/eval/coverage/exec_hits.bpf.c')])]
    deps=set()
    for label,argv in builds:
        argv+=['-MD','-MF',str(work/(label+'.d')),'-o',str(inputs/label)];r=subprocess.run(argv,capture_output=True);packed(out/(label+'-build.log.gz'),json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr);r.check_returncode()
        deps.update(Path(s).resolve()for s in shlex.split((work/(label+'.d')).read_text().replace('\\\n',' ').split(':',1)[1]))
    (inputs/'extra-bench').write_text('#!/bin/busybox sh\nexec /ld-linux-x86-64.so.2 --library-path / /exec-bench "$@"\n')
    with tarfile.open(out/'built-source.tar.gz','w:gz')as t:
        for path in sorted(deps|{Path(__file__).resolve(),ROOT/'experiments/rt-live/component_run.py',*sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c'}):t.add(path,arcname=str(path).lstrip('/'),recursive=False)
    packed(out/'compiler-versions.txt.gz',subprocess.check_output(['gcc','--version'])+subprocess.check_output(['clang-18','--version']))
    packed(out/'dynamic-dependencies.txt.gz',subprocess.check_output(['readelf','-d',str(inputs/'exec-bench')]))
    original=json.loads((inputs/'functions.json').read_text());reverse=json.loads(json.dumps(original));identical=json.loads(json.dumps(original));assert len(original)==1
    for r in reverse:r['object'],r['next_object']=r['next_object'],r['object'];r['fields'],r['next_fields']=r['next_fields'],r['fields']
    identical[0]['next_object']=identical[0]['object'];identical[0]['next_fields']=identical[0]['fields']
    for name,data in [('original-first',original),('revised-first',reverse),('identical',identical)]:(inputs/('functions-'+name+'.json')).write_text(json.dumps(data))
    packed(out/'method.json.gz',json.dumps(dict(argv=sys.argv,functions=['is_mergeable_anon_vma'],unchanged_full_source_proposal=True,warm_updates=4096,measured_updates=16384,words_per_update=32,cow_interval=1024,models=['one/four independently exec-started processes'],configuration=['default-locked','explicit-unlock'],counter='named measured workers, fexit mm_users/map_count and low-byte Boolean',active_faulty_refusal=True,slot_order={'ordinary/repeat-00':['original','revised'],'ordinary/repeat-01':['revised','original'],'coverage':['original','revised']}),indent=2).encode())
    for group,arms in [(Path('ordinary/repeat-00'),['native-plain','identical-plain','policy-plain']),(Path('ordinary/repeat-01'),['policy-plain','identical-plain','native-plain']),(Path('coverage'),['native-counted','policy-counted'])]:
        for arm in arms:
            kind,obs=arm.split('-');mode='native'if kind=='native'else'compiled';files={p.name:p for p in inputs.iterdir()if p.is_file()and p.name not in ['field_authority.o','field_authority_load.o']}
            files['functions.json']=inputs/('functions-identical.json'if kind=='identical'else'functions-revised-first.json'if str(group)=='ordinary/repeat-01'else'functions-original-first.json')
            launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\nRT_CPU_HOTPLUG=1 EV_ONE_WORKLOAD_ROUND=1 EV_JOB_COUNTS=1 EV_LIVE_REFUSAL=1 EV_RECOVERY_EXTRA=1 /bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '+mode+' '+obs+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
            packed(out/group/(arm+'-launch.sh.gz'),launch.encode());guest(work/'runs'/group/arm,out/group,a.image.resolve(),files,launch,arm)
            base=out/group/arm;rc=int(gzip.decompress((base/'controller.rc.gz').read_bytes()))
            if rc:raise RuntimeError('Controller rc='+str(rc)+'; retain '+str(base))
            s=json.loads(gzip.decompress((base/'summary.json.gz').read_bytes()));print(json.dumps(dict(group=str(group),arm=arm,controller_rc=rc,**s)),flush=True)
            if s['errors']:raise RuntimeError('Retain failed guest: '+str(base))


if __name__=='__main__':main()

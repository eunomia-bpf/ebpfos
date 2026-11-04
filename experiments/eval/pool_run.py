#!/usr/bin/env python3
"""Reuse the full-source memory proposal and library in pool-size controls."""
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
    for name in ['library-run','source-run','image','sdk','libbpf','authority','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();work,out=a.work.resolve(),a.out.resolve();inputs=work/'inputs';source=work/'source'
    inputs.mkdir(parents=True);source.mkdir();out.mkdir(parents=True,exist_ok=True)
    with tarfile.open(a.library_run/'executed-tools.tar.gz','r|gz')as t:
        for m in t:
            if not m.isfile():continue
            if m.name.startswith('run/inputs/'):
                name=m.name.removeprefix('run/inputs/')
                if '/'not in name and name not in ['live-records-bench','sodium-bench','controller','hits.o']:(inputs/name).write_bytes(t.extractfile(m).read())
            if m.name.startswith('run/package-root/usr/include/'):
                path=work/'include'/m.name.removeprefix('run/package-root/usr/include/');path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(t.extractfile(m).read())
    wanted=['experiments/rt-live/ondemand_switch.cpp','experiments/rt-live/function_entries.h','tools/componentizer/idioms/field_authority.h']
    with tarfile.open(a.source_run/'executed-source.tar.gz')as t:
        for name in wanted:
            matches=[m for m in t if m.isfile()and m.name.endswith('/'+name)];assert len(matches)==1,(name,len(matches))
            dest=source/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(t.extractfile(matches[0]).read())
    own=['controller.cpp','usefulness/sodium_pool.c','coverage/pool_hits.bpf.c']+[str(p.relative_to(ROOT/'archive/experiments/eval'))for p in (ROOT/'archive/experiments/eval').rglob('*.h')]
    for name in own:
        dest=source/'archive/experiments/eval'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/'archive/experiments/eval'/name).read_bytes())
    path=source/'experiments/rt-live/function_entries_observe.h';path.write_bytes((ROOT/'experiments/rt-live/function_entries_observe.h').read_bytes())
    for name in ['field_authority.o','field_authority_load.o']:(inputs/name).write_bytes((a.authority/name).read_bytes())
    sdk=a.sdk.resolve();inc=['-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib')]
    defines=['-DRT_ENTRY_CAPACITY=272','-DRT_INDEPENDENT_OBJECTS'];llvm=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
    builds=[('controller',['clang++-18','-static','-O2','-std=c++17',*defines,*inc,'-I/usr/lib/llvm-18/include',str(source/'experiments/eval/controller.cpp'),str(inputs/'field_authority.o'),str(inputs/'field_authority_load.o'),str(a.libbpf.resolve()),*llvm,'-lelf','-lz','-lzstd']),
      ('pool-bench',['gcc','-O2','-Wall','-Wextra','-I'+str(work/'include'),str(source/'experiments/eval/usefulness/sodium_pool.c'),str(inputs/'libsodium.so.23'),'-Wl,-rpath,/']),
      ('hits.o',['clang-18','-target','bpf','-mcpu=v3','-O2','-g',*defines,*inc,'-I/usr/include/x86_64-linux-gnu','-c',str(source/'experiments/eval/coverage/pool_hits.bpf.c')])]
    deps=set()
    for label,argv in builds:
        argv+=['-MD','-MF',str(work/(label+'.d')),'-o',str(inputs/label)]
        r=subprocess.run(argv,capture_output=True);packed(out/(label+'-build.log.gz'),json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr);r.check_returncode()
        deps.update(Path(s).resolve()for s in shlex.split((work/(label+'.d')).read_text().replace('\\\n',' ').split(':',1)[1]))
    (inputs/'extra-bench').write_text('#!/bin/busybox sh\nexec /ld-linux-x86-64.so.2 --library-path / /pool-bench "$@"\n')
    with tarfile.open(out/'built-source.tar.gz','w:gz')as t:
        for path in sorted(deps|{Path(__file__).resolve(),ROOT/'experiments/rt-live/component_run.py',*sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c'}):t.add(path,arcname=str(path).lstrip('/'),recursive=False)
    packed(out/'compiler-versions.txt.gz',subprocess.check_output(['clang++-18','--version'])+subprocess.check_output(['gcc','--version']))
    packed(out/'method.json.gz',json.dumps(dict(argv=sys.argv,library='retained unmodified libsodium1.0.18',kernel_policy='retained full-source original/revised is_mergeable_anon_vma',pool_sizes=[1,8,32,64],configurations=['default locked','explicit unlock'],updates_per_case=16384,cow_checks_per_case=2,cow_timing='outside update loop',fixed_rounds=1,case_counts='timed named parent only; VMA regime observed at fexit'),indent=2).encode())
    files={p.name:p for p in inputs.iterdir()if p.is_file()and p.name not in ['field_authority.o','field_authority_load.o']}
    plans=[(Path('ordinary/repeat-00'),['native-plain','compiled-plain']),
      (Path('ordinary/repeat-01'),['compiled-plain','native-plain']),
      (Path('coverage'),['native-counted','compiled-counted'])]
    for group,arms in plans:
        for arm in arms:
            mode,obs=arm.split('-')
            launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\nRT_CPU_HOTPLUG=1 EV_ONE_WORKLOAD_ROUND=1 EV_JOB_COUNTS=1 EV_RECOVERY_EXTRA=1 /bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '+mode+' '+obs+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
            packed(out/group/(arm+'-launch.sh.gz'),launch.encode())
            guest(work/'runs'/group/arm,out/group,a.image.resolve(),files,launch,arm)
            base=out/group/arm;rc=int(gzip.decompress((base/'controller.rc.gz').read_bytes()))
            if rc:raise RuntimeError('Controller rc='+str(rc)+'; retain '+str(base))
            s=json.loads(gzip.decompress((base/'summary.json.gz').read_bytes()))
            print(json.dumps(dict(group=str(group),arm=arm,controller_rc=rc,**s)),flush=True)
            if s['errors']:raise RuntimeError('Retain failed guest: '+str(base))


if __name__=='__main__':main()

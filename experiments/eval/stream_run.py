#!/usr/bin/env python3
"""Keep four ordinary memory callers live across real and unchanged selections."""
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
    for name in ['foundation-run','runtime-source-run','image','sdk','libbpf','work','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();work,out=a.work.resolve(),a.out.resolve();inputs=work/'inputs';source=work/'source';inputs.mkdir(parents=True);source.mkdir();out.mkdir(parents=True,exist_ok=True)
    with tarfile.open(a.foundation_run/'executed-tools.tar.gz','r|gz')as t:
        for m in t:
            if not m.isfile():continue
            if m.name.startswith('inputs/')and '/'not in m.name.removeprefix('inputs/')and Path(m.name).name not in ['controller','exec-bench','concurrency-bench']:(inputs/Path(m.name).name).write_bytes(t.extractfile(m).read())
            elif m.name.startswith('include/'):
                path=work/m.name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(t.extractfile(m).read())
    with tarfile.open(a.runtime_source_run/'built-source.tar.gz')as t:
        for name in ['experiments/rt-live/ondemand_switch.cpp','experiments/rt-live/function_entries.h','tools/componentizer/idioms/field_authority.h']:
            ms=[m for m in t if m.isfile()and m.name.endswith('/source/'+name)];assert len(ms)==1
            path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(t.extractfile(ms[0]).read())
    for name in ['stream_control.cpp','usefulness/protected_stream.c','usefulness/protected_stream.h','usefulness/lifecycle.h','usefulness/sodium_pool.c']:
        path=source/'archive/experiments/eval'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes((ROOT/'archive/experiments/eval'/name).read_bytes())
    sdk=a.sdk.resolve();includes=['-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib')]
    llvm=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
    builds=[('controller',['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=272','-DRT_INDEPENDENT_OBJECTS',*includes,'-I/usr/lib/llvm-18/include',str(source/'experiments/eval/stream_control.cpp'),str(inputs/'field_authority.o'),str(inputs/'field_authority_load.o'),str(a.libbpf.resolve()),*llvm,'-lelf','-lz','-lzstd']),('stream-worker',['gcc','-O2','-Wall','-Wextra','-I'+str(work/'include'),str(source/'experiments/eval/usefulness/protected_stream.c'),str(inputs/'libsodium.so.23'),'-Wl,-rpath,/'])]
    deps=set()
    for label,argv in builds:
        argv+=['-MD','-MF',str(work/(label+'.d')),'-o',str(inputs/label)];r=subprocess.run(argv,capture_output=True);packed(out/(label+'-build.log.gz'),json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr);r.check_returncode()
        deps.update(Path(s).resolve()for s in shlex.split((work/(label+'.d')).read_text().replace('\\\n',' ').split(':',1)[1]))
    with tarfile.open(out/'built-source.tar.gz','w:gz')as t:
        for path in sorted(deps|{Path(__file__).resolve(),ROOT/'experiments/rt-live/component_run.py',*sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c'}):t.add(path,arcname=str(path).lstrip('/'),recursive=False)
    packed(out/'compiler-versions.txt.gz',subprocess.check_output(['clang++-18','--version'])+subprocess.check_output(['gcc','--version']))
    packed(out/'method.json.gz',json.dumps(dict(argv=sys.argv,workers=4,trials=32,unchanged_selections=16,retargets=16,warm_updates_per_worker=4096,COW_interval=1024,measurement='64-update block sum/max and systematic last-pair sample; COW intervals separate',application_lifetime='GO after all ready; STOP only after requests and native-restoration interval',faulty_refusal_trials=[4,6],post_refusal_wait_us=20000,inter_selection_wait_us=20000,restored_native_wait_us=100000),indent=2).encode())
    plans=[(Path('ordinary/repeat-00'),kind+'-plain',False)for kind in ['native','identical','policy']]+[(Path('ordinary/repeat-01'),kind+'-plain',False)for kind in ['policy','identical','native']]+[(Path('coverage'),kind+'-counted',False)for kind in ['native','policy']]+[(Path('locked'),'policy-counted',True)]
    for group,arm,locked in plans:
        kind,obs=arm.split('-');mode='native'if kind=='native'else'compiled'
        files={p.name:p for p in inputs.iterdir()if p.is_file()and p.name not in ['field_authority.o','field_authority_load.o','extra-bench','pool-bench']}
        files['functions.json']=inputs/('functions-identical.json'if kind=='identical'else'functions-revised-first.json'if str(group).endswith('repeat-01')else'functions-original-first.json')
        env='EV_STREAM_LOCKED=1 'if locked else''
        launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\n'+env+'RT_CPU_HOTPLUG=1 /bin/busybox taskset -c 0 /controller /functions.json /manager.o /hits.o '+mode+' '+obs+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
        packed(out/group/(arm+'-launch.sh.gz'),launch.encode());guest(work/'runs'/group/arm,out/group,a.image.resolve(),files,launch,arm)
        base=out/group/arm;rc=int(gzip.decompress((base/'controller.rc.gz').read_bytes()))
        if rc:raise RuntimeError('Controller rc='+str(rc)+'; retain '+str(base))
        s=json.loads(gzip.decompress((base/'summary.json.gz').read_bytes()));print(json.dumps(dict(group=str(group),arm=arm,controller_rc=rc,**s)),flush=True)
        if s['errors']:raise RuntimeError('Retain failed guest: '+str(base))


if __name__=='__main__':main()

#!/usr/bin/env python3
"""Observe one/four independent memory callers, with contemporaneous plain controls."""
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
    p.add_argument('--observed-only',action='store_true')
    a=p.parse_args();work,out=a.work.resolve(),a.out.resolve();inputs=work/'inputs';source=work/'source';inputs.mkdir(parents=True);source.mkdir();out.mkdir(parents=True,exist_ok=True)
    with tarfile.open(a.foundation_run/'executed-tools.tar.gz','r|gz')as t:
        for m in t:
            if not m.isfile():continue
            if m.name.startswith('inputs/')and '/'not in m.name.removeprefix('inputs/'):(inputs/Path(m.name).name).write_bytes(t.extractfile(m).read())
            elif m.name=='source/experiments/rt-live/function_entries.h':
                path=work/m.name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(t.extractfile(m).read())
    for name in ['experiments/eval/overhead/exec_call_spans.bpf.c','experiments/eval/overhead/memory_states.h','experiments/rt-live/function_entries_observe.h']:
        path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes((ROOT/name).read_bytes())
    sdk=a.sdk.resolve();includes=['-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib')]
    argv=['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-DRT_ENTRY_CAPACITY=272','-DRT_INDEPENDENT_OBJECTS',*includes,'-I/usr/include/x86_64-linux-gnu','-MD','-MF',str(work/'observer.d'),'-c',str(source/'experiments/eval/overhead/exec_call_spans.bpf.c'),'-o',str(inputs/'observer.o')]
    r=subprocess.run(argv,capture_output=True);packed(out/'observer-build.log.gz',json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr);r.check_returncode()
    deps={Path(s).resolve()for s in shlex.split((work/'observer.d').read_text().replace('\\\n',' ').split(':',1)[1])}
    with tarfile.open(out/'built-source.tar.gz','w:gz')as t:
        for path in sorted(deps|{Path(__file__).resolve(),ROOT/'experiments/rt-live/component_run.py',*sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c'}):t.add(path,arcname=str(path).lstrip('/'),recursive=False)
    packed(out/'compiler-versions.txt.gz',subprocess.check_output(['clang-18','--version']))
    packed(out/'method.json.gz',json.dumps(dict(argv=sys.argv,functions=['is_mergeable_anon_vma'],retained_workload='EV31 sodium_exec binary; no client rebuild',observer='fixed measured workers only; input checks before timestamp; case 4 retains unexpected readable input regimes; low-byte bool argument and return; 2048-sample reservoir per CPU/case/direction/return',input_regime='same populated anon_vma, mm_users=1, 0<=map_count<128',counter='not enabled: observed mode',configurations=['default-locked','explicit-unlock'],slot_order={'repeat-00':['original','revised'],'repeat-01':['revised','original']}),indent=2).encode())
    plans=[('repeat-00',['native-plain','policy-plain','native-observed','policy-observed']),('repeat-01',['policy-observed','native-observed','policy-plain','native-plain'])]
    for repetition,arms in plans:
        for arm in arms:
            kind,obs=arm.split('-')
            if a.observed_only and obs!='observed':continue
            group=Path('ordinary'if obs=='plain'else'observed')/repetition;mode='native'if kind=='native'else'compiled'
            files={p.name:p for p in inputs.iterdir()if p.is_file()and p.name not in ['field_authority.o','field_authority_load.o']}
            files['functions.json']=inputs/('functions-revised-first.json'if repetition=='repeat-01'else'functions-original-first.json')
            launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\nRT_CPU_HOTPLUG=1 EV_ONE_WORKLOAD_ROUND=1 EV_LIVE_REFUSAL=1 EV_RECOVERY_EXTRA=1 EV_OBSERVE_FUNCTION=is_mergeable_anon_vma /bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '+mode+' '+obs+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
            packed(out/group/(arm+'-launch.sh.gz'),launch.encode());guest(work/'runs'/group/arm,out/group,a.image.resolve(),files,launch,arm)
            base=out/group/arm;rc=int(gzip.decompress((base/'controller.rc.gz').read_bytes()))
            if rc:raise RuntimeError('Controller rc='+str(rc)+'; retain '+str(base))
            s=json.loads(gzip.decompress((base/'summary.json.gz').read_bytes()));print(json.dumps(dict(group=str(group),arm=arm,controller_rc=rc,**s)),flush=True)
            if s['errors']:raise RuntimeError('Retain failed guest: '+str(base))


if __name__=='__main__':main()

#!/usr/bin/env python3
"""Measure a committed RT cohort using its frozen loader and matching image."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-live'))
from component_run import guest, packed


def prepare(a,selected_functions=None,extra_source=None):
    work,out=a.work.resolve(),a.out.resolve()
    inputs,source=work/'inputs',work/'source'
    inputs.mkdir(parents=True);source.mkdir();out.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(a.handoff/'inputs.zip') as archive:
        names=['archive/experiments/rt-live/'+n for n in ['ondemand_switch.cpp','function_entries.h','function_entries.bpf.c','workload.sh']]+['tools/componentizer/idioms/field_authority.h']
        for name in names:
            path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(archive.read('source/'+name))
        for name in ['field_authority.o','field_authority_load.o']:
            (inputs/name).write_bytes(archive.read('tools/'+name))
    own=['controller.cpp','bench.c','invalid.bpf.c','coverage/hits.bpf.c','overhead/cohort_spans.bpf.c']
    own += [str(p.relative_to(ROOT/'archive/experiments/eval'))for p in sorted((ROOT/'archive/experiments/eval').rglob('*.h'))]
    for name in own:
        path=source/'archive/experiments/eval'/name;path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes((ROOT/'archive/experiments/eval'/name).read_bytes())
    # The sample-map ABI is evaluation-owned and accompanies the frozen loader.
    header=source/'experiments/rt-live/function_entries_observe.h'
    header.write_bytes((ROOT/'experiments/rt-live/function_entries_observe.h').read_bytes())
    rows=json.loads(gzip.decompress((a.handoff/'current-functions.json.gz').read_bytes()))
    if selected_functions is not None:
        rows=[r for r in rows if r['function'] in selected_functions]
        assert {r['function'] for r in rows}==set(selected_functions)
    packed(out/'host-manifest.json.gz',json.dumps(rows,indent=2).encode())
    capacity=len(rows)
    functions=[]
    for row in rows:
        item=dict(row)
        for key in ['object','fields','next_object','next_fields']:
            if key not in item:continue
            path=Path(item[key]);name='artifact-'+str(len(functions))+'-'+key+('.o'if key.endswith('object')else'.tsv')
            (inputs/name).write_bytes(path.read_bytes());item[key]='/'+name
        functions.append(item)
    (inputs/'functions.json').write_text(json.dumps(functions,indent=2))
    (inputs/'workload').write_bytes((source/'experiments/rt-live/workload.sh').read_bytes())
    (inputs/'scheduler-load').write_bytes(a.scheduler_load.read_bytes())
    sdk=a.sdk.resolve()
    includes=['-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib')]
    defines=['-DRT_ENTRY_CAPACITY='+str(capacity),'-DRT_INDEPENDENT_OBJECTS']
    llvm=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
    builds=[('controller',['clang++-18','-static','-O2','-std=c++17',*defines,*includes,'-I/usr/lib/llvm-18/include',str(source/'experiments/eval/controller.cpp'),str(inputs/'field_authority.o'),str(inputs/'field_authority_load.o'),str(a.libbpf.resolve()),*llvm,'-lelf','-lz','-lzstd']),
            ('bench',['gcc','-static','-O2','-Wall','-Wextra',str(source/'experiments/eval/bench.c')])]
    if extra_source is not None:
        builds.append(('extra-bench',['gcc','-static','-O2','-Wall','-Wextra',str(extra_source.resolve())]))
    for label,path in [('manager','experiments/rt-live/function_entries.bpf.c'),('invalid','experiments/eval/invalid.bpf.c'),('hits','experiments/eval/coverage/hits.bpf.c'),('observer','experiments/eval/overhead/cohort_spans.bpf.c')]:
        builds.append((label,['clang-18','-target','bpf','-mcpu=v3','-O2','-g',*defines,*includes,'-I/usr/include/x86_64-linux-gnu','-c',str(source/path)]))
    dependencies=set()
    for label,argv in builds:
        output=inputs/(label if label in ['controller','bench','extra-bench']else label+'.o')
        argv += ['-MD','-MF',str(work/(label+'.d')),'-o',str(output)]
        result=subprocess.run(argv,capture_output=True)
        packed(out/(label+'-build.log.gz'),json.dumps(dict(argv=argv,rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr)
        result.check_returncode()
        dependencies.update(Path(s).resolve()for s in shlex.split((work/(label+'.d')).read_text().replace('\\\n',' ').split(':',1)[1]))
    with tarfile.open(out/'built-source.tar.gz','w:gz')as archive:
        for path in sorted(dependencies|{Path(__file__).resolve(),ROOT/'experiments/rt-live/component_run.py',*sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c'}):archive.add(path,arcname=str(path).lstrip('/'),recursive=False)
    packed(out/'compiler-versions.txt.gz',subprocess.check_output(['clang++-18','--version'])+subprocess.check_output(['gcc','--version']))
    canonical={r['function']for r in csv.DictReader((ROOT/'archive/history/wk-runs/wk-20261013T184705Z-busybox-worklist/paths-01.csv').open())}
    labels='function,module,canonical_BusyBox_member\n'+''.join(r['function']+','+r['module']+','+str(int(r['function']in canonical))+'\n'for r in rows)
    packed(out/'cohort-labels.csv.gz',labels.encode())
    return inputs,rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['handoff','image','sdk','libbpf','scheduler-load','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();work,out=a.work.resolve(),a.out.resolve()
    inputs,rows=prepare(a);capacity=len(rows)
    packed(out/'method.json.gz',json.dumps(dict(argv=sys.argv,handoff=str(a.handoff),installed_functions=capacity,versions='unchanged handoff bodies in two independent copies',fixed_job_counters=True,span_functions=['get_next_ino','has_pid_permissions'],span_phase=2,background_events_in_windows=True,new_policy=False),indent=2).encode())
    files={p.name:p for p in inputs.iterdir()if p.is_file()and p.name not in ['field_authority.o','field_authority_load.o']}
    plans=[(Path('ordinary/repeat-00'),['native-plain','compiled-plain']),
           (Path('ordinary/repeat-01'),['compiled-plain','native-plain']),
           (Path('coverage'),['native-counted','compiled-counted']),
           (Path('observed'),['native-observed','compiled-observed'])]
    for group,arms in plans:
        for arm in arms:
            mode,observation=arm.split('-')
            launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\nRT_CPU_HOTPLUG=1 EV_PROGRESS=1 EV_JOB_COUNTS=1 EV_OBSERVE_FUNCTION=get_next_ino,has_pid_permissions /bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '+mode+' '+observation+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
            packed(out/group/(arm+'-launch.sh.gz'),launch.encode())
            guest(work/'runs'/group/arm,out/group,a.image.resolve(),files,launch,arm)
            base=out/group/arm;rc=int(gzip.decompress((base/'controller.rc.gz').read_bytes()))
            if rc:raise RuntimeError('Controller rc='+str(rc)+'; retain '+str(base))
            summary=json.loads(gzip.decompress((base/'summary.json.gz').read_bytes()))
            print(json.dumps(dict(group=str(group),arm=arm,controller_rc=rc,**summary)),flush=True)
            if summary['errors']:raise RuntimeError('Retain failed guest: '+str(base))


if __name__=='__main__':main()

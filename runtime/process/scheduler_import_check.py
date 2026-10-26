"""Compare scheduler methods that import original mutable Linux storage."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import shutil
import subprocess
from runtime.link.api import Session
from runtime.link.pipeline import ROOT
from runtime.link.source_module import compile_units
from tools.kvm_guest import guest

ACTORS = ['global','rt','after_rt','fair','restored']


def native_reference(work,out,image,client,state):
    guest(work,out,image,{'interval-workload':client,'rt_sched_state.ko':state},
          '/bin/busybox insmod /rt_sched_state.ko\necho $? > /output/state.rc\n/interval-workload original original > /output/intervals.csv 2> /output/intervals.log\necho $? > /output/intervals.rc\n/bin/busybox rmmod rt_sched_state\necho $? > /output/state-close.rc\n',
          'native',memory_mib=512,timeout_seconds=120)


def report(raw):
    def read(path):return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()
    native=list(csv.DictReader(io.StringIO(read(raw/'native/native/intervals.csv'))))
    if any(read(raw/'native/native'/name).strip()!='0' for name in ['state.rc','state-close.rc']):raise ValueError('native state writer failed')
    if read(raw/'native/native/intervals.rc').strip()!='0' or len(native)!=9:raise ValueError('native interval workload failed')
    rows=[]
    for actor in ACTORS:
        values=list(csv.DictReader(io.StringIO(read(raw/'session/object-link'/(actor+'.csv')))))
        if len(values)!=9:raise ValueError('incomplete interval actor: '+actor)
        for row,original in zip(values,native):
            if any(row[key]!=value for key,value in [('calls','64'),('errors','0'),('order','1'),('tables_unchanged','1')]):raise ValueError('interval method or class identity differs: '+actor)
            selected=(actor=='rt' and row['policy']!='0') or (actor=='fair' and row['policy']=='0')
            if bool(int(row['target']))!=selected:raise ValueError('method jump differs: '+actor)
            if any(row[key]!=original[key] for key in original if key!='target'):raise ValueError('native interval differs: '+actor)
            rows.append(dict(actor=actor,**row))
    events=[json.loads(line) for line in read(raw/'session/object-link/object-session.jsonl').splitlines()]
    refused=[e for e in events if e['op']=='prepare_global' and e['errno']]
    if [(e['name'],e['errno']) for e in refused]!=[('wrong',-95),('abi',-91)] or any(e['kernel_publications'] for e in refused):raise ValueError('interval refusal controls differ')
    statuses=[e for e in events if e['op']=='status']
    if [e['code_units_alive'] for e in statuses]!=[1,0,1,0] or [e['controller_journal_open'] for e in statuses]!=[True,False,True,False]:raise ValueError('sequential scheduler journal lifetime differs')
    out=raw/'extract';out.mkdir(exist_ok=True)
    for name,data in [('intervals',rows),('native',native),('sessions',[dict(step=e['step'],op=e['op'],errno=e['errno'],reason=e.get('reason',''),code_units_alive=e.get('code_units_alive',''),controller_journal_open=e.get('controller_journal_open','')) for e in events])]:
        with (out/(name+'.csv')).open('w') as f:
            writer=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');writer.writeheader();writer.writerows(data)
    return dict(operations=len(events),observations=len(rows),explicit_method_calls=sum(int(r['calls']) for r in rows),native_observations=len(native),executed_native_bodies=2)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['source','build','image','binding-ir','binding-optimized-ir','binding-elf','effects-reader','module','units','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();work=a.work.resolve();out=a.out.resolve();work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    source=a.source.resolve();build=a.build.resolve()
    def run(label,cmd,cwd=None):
        cmd=list(map(str,cmd));q=subprocess.run(cmd,cwd=cwd,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=cmd,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-2000:])
        return q.stdout
    for path in [Path(__file__),*(ROOT/'tests/scheduler-views').iterdir()]:
        if path.is_file():(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    run('workload-build',['clang-18','-O2','-static',ROOT/'tests/scheduler-views/interval.c','-o',work/'interval-workload'])
    state=work/'state';state.mkdir(exist_ok=True)
    shutil.copyfile(ROOT/'tests/scheduler-views/state.c',state/'state.c')
    (state/'Makefile').write_text('obj-m := rt_sched_state.o\nrt_sched_state-y := state.o\n')
    run('state-build',['make','-s','-C',source,'O='+str(build),'M='+str(state),'LLVM=-18','modules'])
    (out/'state.ko.gz').write_bytes(gzip.compress((state/'rt_sched_state.ko').read_bytes()))
    effects={};roots=['get_rr_interval_rt','get_rr_interval_fair']
    for index,unit in enumerate(json.loads(a.units.read_text())['translation_units']):
        _,compiled=compile_units(build=build,recipe=Path(unit['recipe']),units=[('unit'+str(index),Path(unit['source']).read_text())],work=work,out=out,run=run)
        names={line.split()[-1] for line in run('names-'+str(index),['llvm-nm-18','--defined-only',compiled[0]]).decode().splitlines() if line.split()}
        for root in roots:
            if root in names:effects[root]=compiled[0]
    assert set(effects)==set(roots)
    versions=json.loads((a.module.parent/'versions.json').read_text())['versions'];targets={entry['source']:entry['target'] for entry in versions[0]['entries']}
    def binding(root,replacement=None):return [dict(function=root,replacement=replacement or targets[root],source=str(effects[root]),source_function=root)]
    s=Session()
    for root in roots:s.baseline(root,effects[root])
    s.execute(['/bin/busybox','insmod','/rt_sched_imports.ko']).execute(['/bin/busybox','insmod','/rt_sched_state.ko']).execute(['/interval-workload','original','original'],stdout='/output/global.csv')
    s.link('wrong',binding(roots[0]),backend='native',module='rt_sched_imports',shared_object='idle_sched_class',expect_errno=-95)
    s.link('abi',binding(roots[0],targets['dequeue_task_idle']),backend='native',module='rt_sched_imports',shared_object='rt_sched_class',expect_errno=-91)
    s.link('rt',binding(roots[0]),backend='native',module='rt_sched_imports',shared_object='rt_sched_class').status('rt').select('rt')
    s.execute(['/interval-workload',targets[roots[0]],'original'],stdout='/output/rt.csv').execute(['/interval-workload','pinned']).unlink('rt').execute(['/interval-workload','unload']).status('rt',release_wait_ms=5000)
    s.execute(['/interval-workload','original','original'],stdout='/output/after_rt.csv').execute(['/bin/busybox','insmod','/rt_sched_imports.ko'])
    s.link('fair',binding(roots[1]),backend='native',module='rt_sched_imports',shared_object='fair_sched_class').status('fair').select('fair')
    s.execute(['/interval-workload','original',targets[roots[1]]],stdout='/output/fair.csv').execute(['/interval-workload','pinned']).unlink('fair').execute(['/interval-workload','unload']).status('fair',release_wait_ms=5000)
    s.execute(['/interval-workload','original','original'],stdout='/output/restored.csv').execute(['/bin/busybox','rmmod','rt_sched_state'])
    s.run(work=work/'session',out=out/'session',sdk=source,image=a.image.resolve(),libbpf=build/'tools/bpf/resolve_btfids/libbpf/libbpf.a',binding_ir=a.binding_ir.resolve(),binding_optimized_ir=a.binding_optimized_ir.resolve(),binding_elf=a.binding_elf.resolve(),effects_reader=a.effects_reader.resolve(),differential_effects=True,mode='native-comparison',file=['interval-workload='+str(work/'interval-workload'),'rt_sched_imports.ko='+str(a.module.resolve()),'rt_sched_state.ko='+str(state/'rt_sched_state.ko')])
    native=out/'native';native.mkdir(exist_ok=True)
    native_reference(work/'native',native,a.image.resolve(),work/'interval-workload',state/'rt_sched_state.ko')
    print(json.dumps(report(out)),flush=True)


if __name__=='__main__':main()

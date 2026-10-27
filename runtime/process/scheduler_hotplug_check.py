"""Exercise unchanged shared scheduler methods through real CPU hotplug."""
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

METHODS = ['rq_offline_dl', 'rq_online_dl', 'rq_offline_rt', 'rq_online_rt']
STAGES = ['original', 'first', 'restored-first', 'second', 'restored-second']


def report(raw):
    def read(path): return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()
    def table(path): return list(csv.DictReader(io.StringIO(read(path))))
    output = raw/'session/object-link'; native = raw/'native/native'
    reference, = table(native/'hotplug.csv')
    if read(native/'hotplug.rc').strip() != '0':
        raise ValueError('native CPU hotplug failed')
    if any(read(native/(name+'.rc')).strip() != '0' for name in ['trace','close']):
        raise ValueError('native trace module lifetime differs')
    native_trace = table(native/'hotplug-trace.csv')
    if len(native_trace) != 16 or any(sum(int(r['calls']) for r in native_trace if int(r['method']) == i) == 0 for i in range(4)):
        raise ValueError('native scheduler callbacks were not observed')
    observations = []; traces = []; calls = []
    for stage in STAGES:
        row, = table(output/(stage+'.csv'))
        if any(row[k] != reference[k] for k in ['rounds','offline','online','children','order','tables_unchanged']):
            raise ValueError('native CPU hotplug results differ: '+stage)
        if any(row[k] != v for k,v in dict(rounds='8',offline='24',online='24',children='48',order='1',tables_unchanged='1').items()):
            raise ValueError('CPU or class state differs: '+stage)
        hits = table(output/(stage+'-trace.csv'))
        if [(int(r['method']),int(r['cpu'])) for r in hits] != [(i,cpu) for i in range(8) for cpu in range(4)]:
            raise ValueError('incomplete callback counters')
        totals = [sum(int(r['calls']) for r in hits if int(r['method']) == i) for i in range(8)]
        active = set(range(4)) if stage == 'first' else set(range(4,8)) if stage == 'second' else set()
        if any((totals[i] > 0) != (i in active) for i in range(8)):
            raise ValueError('callback generation differs: '+stage+' '+str(totals))
        observations.append(dict(stage=stage, **row))
        traces += [dict(stage=stage, **r) for r in hits]
        calls += [dict(stage=stage,generation=i//4+1,function=METHODS[i%4],calls=total) for i,total in enumerate(totals)]
    if any(len({r[k] for r in observations}) != 1 for k in ['stop','deadline','rt','fair','idle']):
        raise ValueError('class addresses changed')
    events = [json.loads(line) for line in read(output/'object-session.jsonl').splitlines()]
    refused = [e for e in events if e['errno']]
    if [(e.get('name'),e['errno']) for e in refused] != [('wrong',-95)] or any(e.get('kernel_publications',0) for e in refused):
        raise ValueError('wrong-owner refusal differs')
    prepared = [e for e in events if e['op'] == 'prepare_global' and not e['errno']]
    if len(prepared) != 4 or any(e['kernel_publications'] != 1 for e in prepared):
        raise ValueError('class generation was not prepared')
    statuses = [e for e in events if e['op'] == 'status']
    if [e['code_units_alive'] for e in statuses] != [1]*8+[0]*4 or [e['controller_journal_open'] for e in statuses] != [True]*4+[False]*8:
        raise ValueError('class code lifetime differs')
    extract = raw/'extract'; extract.mkdir(exist_ok=True)
    for name,rows in [('observations',observations),('calls',calls),('traces',traces),('native',[reference]),('native-traces',native_trace),('sessions',[dict(step=e['step'],op=e['op'],errno=e['errno'],name=e.get('name',''),kernel_publications=e.get('kernel_publications',''),code_units_alive=e.get('code_units_alive','')) for e in events]),('lifetime',[dict(name=e['name'],code_alive=e['code_units_alive'],journal_open=e['controller_journal_open']) for e in statuses])]:
        with (extract/(name+'.csv')).open('w') as f:
            writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
    return dict(operations=len(events),observations=len(observations),native_observations=1,offline_transitions=120,online_transitions=120,children=240,replacement_calls=sum(r['calls'] for r in calls),executed_native_bodies=8,source_methods=4,new_ebpf_admissions=0)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['source','build','image','binding-ir','binding-optimized-ir','binding-elf','effects-reader','module','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--interface',choices=['library','command'],default='library')
    a=p.parse_args();source=a.source.resolve();build=a.build.resolve();work=a.work.resolve();out=a.out.resolve()
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    def run(label,args,cwd=None):
        args=list(map(str,args));q=subprocess.run(args,cwd=cwd,capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        if q.returncode: raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-3000:])
        return q.stdout
    fixture=ROOT/'tests/scheduler-views'
    for path in [Path(__file__),*[fixture/name for name in ['hotplug.c','control.h','trace.c','trace.h','device.c']]]:
        (out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    client=work/'hotplug-workload'
    run('workload-build',['clang-18','-O2','-Wall','-Wextra','-Werror','-static',fixture/'hotplug.c','-o',client])
    observer=work/'trace';observer.mkdir(exist_ok=True)
    for name in ['trace.c','trace.h']: shutil.copyfile(fixture/name,observer/name)
    (observer/'Makefile').write_text('obj-m := rt_hotplug_trace.o\nrt_hotplug_trace-y := trace.o\n')
    run('trace-build',['make','-s','-C',source,'O='+str(build),'M='+str(observer),'LLVM=-18','modules'])
    versions=json.load((a.module.parent/'versions.json').open())['versions'];effects={}
    for i,unit in enumerate(versions[0]['translation_units']):
        _,compiled=compile_units(build=build,recipe=Path(unit['recipe']),units=[('original'+str(i),Path(unit['source_file']).read_text())],work=work,out=out,run=run)
        for entry in unit['entries']: effects[entry['source']]=compiled[0]
    targets=[{e['source']:e['target'] for e in v['entries']} for v in versions]
    def binding(index,methods):
        return [dict(function=m,replacement=targets[index][m],source=str(effects[m]),source_function=m) for m in methods]
    s=Session()
    for method in METHODS: s.baseline(method,effects[method])
    s.execute(['/bin/busybox','insmod','/rt_sched_hotplug.ko']).execute(['/bin/busybox','insmod','/rt_hotplug_trace.ko','all_tasks=1','methods='+','.join(targets[i][m] for i in range(2) for m in METHODS)])
    s.execute(['/hotplug-workload','original'],stdout='/output/original.csv')
    s.link('wrong',binding(0,METHODS[:2]),backend='native',module='rt_sched_hotplug',shared_object='fair_sched_class',expect_errno=-95)
    for i,name in enumerate(['first','second']):
        for suffix,methods,owner in [('dl',METHODS[:2],'dl_sched_class'),('rt',METHODS[2:],'rt_sched_class')]:
            s.link(name+'-'+suffix,binding(i,methods),backend='native',module='rt_sched_hotplug',shared_object=owner).status(name+'-'+suffix)
    s.execute(['/hotplug-workload','pinned'])
    for name in ['first','second']:
        s.select(name+'-dl').select(name+'-rt').execute(['/hotplug-workload',name],stdout='/output/'+name+'.csv')
        s.unlink(name+'-dl',retirement_wait_ms=10000).unlink(name+'-rt',retirement_wait_ms=10000)
        s.execute(['/hotplug-workload','restored-'+name],stdout='/output/restored-'+name+'.csv')
        s.status(name+'-dl').status(name+'-rt')
    s.execute(['/bin/busybox','rmmod','rt_hotplug_trace']).execute(['/hotplug-workload','unload'])
    for name in ['first-dl','first-rt','second-dl','second-rt']: s.status(name,release_wait_ms=5000)
    config=dict(sdk=source,image=a.image.resolve(),libbpf=build/'tools/bpf/resolve_btfids/libbpf/libbpf.a',binding_ir=a.binding_ir.resolve(),binding_optimized_ir=a.binding_optimized_ir.resolve(),binding_elf=a.binding_elf.resolve(),effects_reader=a.effects_reader.resolve(),differential_effects=True,mode='native-comparison',memory_mib=2048,timeout_seconds=1200,file=['hotplug-workload='+str(client),'rt_hotplug_trace.ko='+str(observer/'rt_hotplug_trace.ko'),'rt_sched_hotplug.ko='+str(a.module.resolve())])
    if a.interface=='library': s.run(work=work/'session',out=out/'session',**config)
    else:
        args=['python3','-B',ROOT/'tools/rt.py','session','--plan',s.write(work/'plan.json'),'--work',work/'session','--out',out/'session']
        for key,value in config.items():
            if key=='file':
                for item in value: args+=['--file',item]
            elif value is True: args+=['--'+key.replace('_','-')]
            else: args+=['--'+key.replace('_','-'),str(value)]
        run('command',args)
    native=out/'native';native.mkdir(exist_ok=True)
    launch='/bin/busybox insmod /rt_hotplug_trace.ko all_tasks=1 methods='+','.join(METHODS)+'\necho $? > /output/trace.rc\n/hotplug-workload hotplug > /output/hotplug.csv 2> /output/hotplug.log\necho $? > /output/hotplug.rc\n/bin/busybox rmmod rt_hotplug_trace\necho $? > /output/close.rc\n'
    guest(work/'native',native,a.image.resolve(),{'hotplug-workload':client,'rt_hotplug_trace.ko':observer/'rt_hotplug_trace.ko'},launch,'native',memory_mib=512,timeout_seconds=600)
    result=report(out);(out/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)


if __name__=='__main__': main()

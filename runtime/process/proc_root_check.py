"""Exercise shared proc root methods and original public data in KVM."""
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
from runtime.link.sdk import sdk_includes
from runtime.link.source_module import compile_units
from tools.kvm_guest import guest

STAGES=['original','first','restored-first','second','restored-second']


def report(raw):
    def read(path):return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()
    def table(path):return list(csv.DictReader(io.StringIO(read(path))))
    output=raw/'session/object-link';native=raw/'native/native'
    events=[json.loads(line)for line in read(output/'object-session.jsonl').splitlines()]
    if [(e.get('name'),e['errno'])for e in events if e['errno']]!=[('wrong',-95)]:raise ValueError('proc root session failed')
    prepared=[e for e in events if e['op']=='prepare_global'and not e['errno']]
    if [e['compared_versions']for e in prepared]!=[1,2]or any(e['kernel_publications']!=1 for e in prepared):raise ValueError('proc root generations were not prepared')
    if any(e.get('kernel_publications',0)for e in events if e['errno']):raise ValueError('refused owner published an entry')
    statuses=[e for e in events if e['op']=='status']
    if [e['code_units_alive']for e in statuses]!=[1,1,1,1,0,0]or[e['controller_journal_open']for e in statuses]!=[True,True,False,False,False,False]:raise ValueError('proc root lifetime differs')
    observations=[];references=[];traces=[];counts=[]
    for stage in STAGES:
        rows=table(output/(stage+'.csv'));refs=table(native/(stage+'.csv'))
        if len(rows)!=3 or len(refs)!=3 or read(native/(stage+'.rc')).strip()!='0':raise ValueError('incomplete proc root observation')
        for group in [rows,refs]:
            if [int(r['phase'])for r in group]!=[0,1,2]:raise ValueError('proc directory phases differ')
            if [int(r['base_nlink'])-int(group[0]['base_nlink'])for r in group]!=[0,3,0]:raise ValueError('original proc root changes differ')
            for r in group:
                if any(r[k]!=v for k,v in dict(worker_calls='64',normal_calls='64',errors='0',has_mm='0',table_unchanged='1').items()):raise ValueError('proc root worker failed')
                if int(r['nlink'])!=int(r['base_nlink'])+int(r['processes']):raise ValueError('proc root link-count relation differs')
        for row,ref in zip(rows,refs):
            if any(row[k]!=ref[k]for k in row if k not in ['inode','operations','method','root','processes','nlink']):raise ValueError('native proc root attributes differ')
        hits=table(output/(stage+'-trace.csv'));native_hits=table(native/(stage+'-trace.csv'))
        if [(int(r['method']),int(r['cpu']))for r in hits]!=[(i,c)for i in range(2)for c in range(4)]:raise ValueError('incomplete proc root trace')
        totals=[sum(int(r['calls'])for r in hits if int(r['method'])==i)for i in range(2)]
        expected=[384 if stage=='first'else 0,384 if stage=='second'else 0]
        if totals!=expected or any(int(r['calls'])for r in native_hits):raise ValueError('proc root replacement counts differ: '+stage+' '+str(totals))
        observations+=rows;references+=refs;traces += [dict(stage=stage,**r)for r in hits]
        counts.append(dict(stage=stage,first_calls=totals[0],second_calls=totals[1],worker_calls=192,normal_calls=192))
    if any(len({r[k]for r in observations})!=1 for k in ['inode','operations','method','root']):raise ValueError('proc root identity changed')
    for name in ['versions','observer','trace','trace-close','observer-close','versions-close']:
        if read(native/(name+'.rc')).strip()!='0':raise ValueError('native proc root control failed: '+name)
    extract=raw/'extract';extract.mkdir(exist_ok=True)
    for name,records in [('observations',observations),('native',references),('traces',traces),('calls',counts),('sessions',[dict(step=e['step'],op=e['op'],errno=e['errno'],name=e.get('name',''),kernel_publications=e.get('kernel_publications',''),code_units_alive=e.get('code_units_alive',''))for e in events])]:
        with(extract/(name+'.csv')).open('w')as f:
            writer=csv.DictWriter(f,fieldnames=records[0],lineterminator='\n');writer.writeheader();writer.writerows(records)
    return dict(operations=len(events),observations=len(observations),native_observations=len(references),worker_getattr_calls=960,normal_stat_calls=960,replacement_calls=sum(r['first_calls']+r['second_calls']for r in counts),directory_additions=15,generations=2,new_ebpf_admissions=0)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['source','build','image','binding-ir','binding-optimized-ir','binding-elf','effects-reader','module','work','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--interface',choices=['library','command'],default='library');a=p.parse_args()
    source=a.source.resolve();build=a.build.resolve();work=a.work.resolve();out=a.out.resolve();work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    def run(label,args,cwd=None):
        args=list(map(str,args));q=subprocess.run(args,cwd=cwd,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-3000:])
        return q.stdout
    fixture=ROOT/'tests/inode-views';tracer=ROOT/'tests/scheduler-views'
    for path in [Path(__file__),*[fixture/n for n in ['proc-root-client.c','proc-root-device.c','proc-root-control.h']],tracer/'trace.c',tracer/'trace.h']:(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    includes=sdk_includes(source,work,run);client=work/'proc-root-workload';libbpf=build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
    run('workload-build',['clang-18','-O2','-Wall','-Wextra','-Werror','-D__EXPORTED_HEADERS__','-static','-I'+str(ROOT),*includes,fixture/'proc-root-client.c','-o',client])
    observer=work/'observer';observer.mkdir(exist_ok=True)
    for n in ['proc-root-device.c','proc-root-control.h']:shutil.copyfile(fixture/n,observer/n)
    for n in ['trace.c','trace.h']:shutil.copyfile(tracer/n,observer/n)
    (observer/'Makefile').write_text('obj-m := rt_procroot_observer.o rt_procroot_trace.o\nrt_procroot_observer-y := proc-root-device.o\nrt_procroot_trace-y := trace.o\nccflags-y += -I'+str(source/'fs/proc')+'\n')
    run('observer-build',['make','-s','-C',source,'O='+str(build),'M='+str(observer),'LLVM=-18','modules'])
    versions=json.load((a.module.parent/'versions.json').open())['versions'];unit=versions[0];text=Path(unit['source_file']).read_text()
    if any(Path(v['source_file']).read_text()!=text for v in versions):raise ValueError('diagnostic requires unchanged complete source units')
    _,effects=compile_units(build=build,recipe=Path(unit['recipe']),units=[('original',text)],work=work,out=out,run=run)
    method='proc_root_getattr';targets=[v['entries'][0]['target']for v in versions]
    binding=lambda i:[dict(function=method,replacement=targets[i],source=str(effects[0]),source_function=method)]
    s=Session().baseline(method,effects[0]).execute(['/bin/busybox','insmod','/rt_procroot_versions.ko']).execute(['/bin/busybox','insmod','/rt_procroot_observer.ko'])
    s.execute(['/bin/busybox','insmod','/rt_procroot_trace.ko','methods='+','.join(targets),'all_tasks=1'])
    s.execute(['/proc-root-workload','original'],stdout='/output/original.csv')
    s.link('wrong',binding(0),backend='native',module='rt_procroot_versions',shared_object='pidfs_inode_operations',expect_errno=-95)
    for i,name in enumerate(['first','second']):s.link(name,binding(i),backend='native',module='rt_procroot_versions',shared_object='proc_root_inode_operations').status(name)
    s.execute(['/proc-root-workload','pinned'])
    for name in ['first','second']:
        s.select(name).execute(['/proc-root-workload',name],stdout='/output/'+name+'.csv').unlink(name,retirement_wait_ms=10000)
        stage='restored-'+name;s.execute(['/proc-root-workload',stage],stdout='/output/'+stage+'.csv').status(name)
    s.execute(['/bin/busybox','rmmod','rt_procroot_trace']).execute(['/bin/busybox','rmmod','rt_procroot_observer']).execute(['/bin/busybox','rmmod','rt_procroot_versions'])
    for name in ['first','second']:s.status(name,release_wait_ms=5000)
    files=['proc-root-workload='+str(client),'rt_procroot_versions.ko='+str(a.module.resolve()),'rt_procroot_observer.ko='+str(observer/'rt_procroot_observer.ko'),'rt_procroot_trace.ko='+str(observer/'rt_procroot_trace.ko')]
    config=dict(sdk=source,image=a.image.resolve(),libbpf=libbpf,binding_ir=a.binding_ir.resolve(),binding_optimized_ir=a.binding_optimized_ir.resolve(),binding_elf=a.binding_elf.resolve(),effects_reader=a.effects_reader.resolve(),differential_effects=True,mode='native-comparison',memory_mib=2048,timeout_seconds=1200,file=files)
    if a.interface=='library':s.run(work=work/'session',out=out/'session',**config)
    else:
        args=['python3','-B',ROOT/'tools/rt.py','session','--plan',s.write(work/'plan.json'),'--work',work/'session','--out',out/'session']
        for key,value in config.items():
            if key=='file':
                for item in value:args+=['--file',item]
            elif value is True:args+=['--'+key.replace('_','-')]
            else:args+=['--'+key.replace('_','-'),str(value)]
        run('command',args)
    native=out/'native';native.mkdir(exist_ok=True);launch=''
    def execute(name,args):
        nonlocal launch
        launch+=' '.join(args)+' > /output/'+name+'.csv 2> /output/'+name+'.log\necho $? > /output/'+name+'.rc\n'
    execute('versions',['/bin/busybox','insmod','/rt_procroot_versions.ko']);execute('observer',['/bin/busybox','insmod','/rt_procroot_observer.ko']);execute('trace',['/bin/busybox','insmod','/rt_procroot_trace.ko','methods='+','.join(targets),'all_tasks=1'])
    for stage in STAGES:execute(stage,['/proc-root-workload',stage])
    execute('trace-close',['/bin/busybox','rmmod','rt_procroot_trace']);execute('observer-close',['/bin/busybox','rmmod','rt_procroot_observer']);execute('versions-close',['/bin/busybox','rmmod','rt_procroot_versions'])
    guest(work/'native',native,a.image.resolve(),{item.split('=',1)[0]:Path(item.split('=',1)[1])for item in files},launch,'native',memory_mib=512,timeout_seconds=600)
    result=report(out);(out/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)


if __name__=='__main__':main()

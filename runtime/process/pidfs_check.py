"""Exercise pidfd inode views and original public idmapping storage in KVM."""
import argparse
import csv
import gzip
import hashlib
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

ACTORS=['keep','revoke']


def report(raw):
    def read(path):return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()
    def rows(path):return list(csv.DictReader(io.StringIO(read(path))))
    output=raw/'session/object-link';native=raw/'native/native'
    events=[json.loads(line)for line in read(output/'object-session.jsonl').splitlines()]
    if any(e['errno']for e in events):raise ValueError('pidfs session failed')
    if [e['operations_tables']for e in events if e['op']=='prepare']!=[1,1]:raise ValueError('pidfs private table was not prepared')
    statuses=[e for e in events if e['op']=='status']
    if [e['code_units_alive']for e in statuses]!=[1,1,0,0]:raise ValueError('pidfs code lifetime differs')
    observations=[];references=[]
    for actor,count in [('global',1),('keep',6),('revoke',6)]:
        actual=rows(output/(actor+'.csv'));reference=rows(native/(actor+'.csv'))
        if len(actual)!=count or len(reference)!=count or read(native/(actor+'.rc')).strip()!='0':raise ValueError('incomplete pidfs observations')
        for row,ref in zip(actual,reference):
            if any(row[k]!=ref[k]for k in row if k not in ['method','operations','inode']):raise ValueError('native pidfs state differs')
            if any(row[k]!=v for k,v in dict(calls='64',idmap_calls='128',errors='0',has_mm='0',nop_count='1',invalid_count='1').items()):raise ValueError('pidfs or idmap worker failed')
            observations.append(dict(actor=actor,**row));references.append(dict(actor=actor,**ref))
    original=observations[0]['method'];private=[]
    for actor in ACTORS:
        values=[r for r in observations if r['actor']==actor]
        if len({r['inode']for r in values})!=1 or len({r['operations']for r in values})!=1:raise ValueError('reopened PID descriptors lost object identity')
        first=[r for r in values if r['stage']=='initial'];after=[r for r in values if r['stage']=='after-unlink']
        if len({r['method']for r in first})!=1 or first[0]['method']==original:raise ValueError('PID view aliases original')
        expected=first[0]['method']if actor=='keep'else original
        if any(r['method']!=expected for r in after):raise ValueError('retained or revoked PID method differs')
        private.append(first[0])
    if len({r['inode']for r in private})!=2 or len({r['operations']for r in private})!=2 or len({r['method']for r in private})!=2:raise ValueError('PID views alias each other')
    if read(native/'observer.rc').strip()!='0' or read(native/'observer-close.rc').strip()!='0':raise ValueError('native observer carrier failed')
    extract=raw/'extract';extract.mkdir(exist_ok=True)
    for name,records in [('observations',observations),('native',references),('sessions',[dict(step=e['step'],op=e['op'],errno=e['errno'],name=e.get('name',''),operations_tables=e.get('operations_tables',''),code_units_alive=e.get('code_units_alive',''))for e in events])]:
        with(extract/(name+'.csv')).open('w')as f:
            writer=csv.DictWriter(f,fieldnames=records[0],lineterminator='\n');writer.writeheader();writer.writerows(records)
    return dict(operations=len(events),observations=len(observations),explicit_getattr_calls=64*len(observations),explicit_idmap_calls=128*len(observations),native_observations=len(references),new_inode_tables=1,versions=2,new_ebpf_admissions=0)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['source','build','image','binding-ir','effects-reader','module','count-field','work','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--interface',choices=['library','command'],default='library');a=p.parse_args()
    source=a.source.resolve();build=a.build.resolve();work=a.work.resolve();out=a.out.resolve()
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    def run(label,args,cwd=None):
        args=list(map(str,args));q=subprocess.run(args,cwd=cwd,capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-3000:])
        return q.stdout
    fixture=ROOT/'tests/inode-views'
    for path in [Path(__file__),*[fixture/n for n in ['pidfs-client.c','pidfs-device.c','pidfs-control.h']]]:(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    includes=sdk_includes(source,work,run);libbpf=build/'tools/bpf/resolve_btfids/libbpf/libbpf.a';client=work/'pidfs-workload'
    run('workload-build',['clang-18','-O2','-Wall','-Wextra','-Werror','-D__EXPORTED_HEADERS__','-static','-I'+str(ROOT),*includes,fixture/'pidfs-client.c',libbpf,'-lelf','-lz','-lzstd','-o',client])
    versions=json.load((a.module.parent/'versions.json').open())['versions'];targets=[{r['source']:r['target']for r in v['entries']}for v in versions]
    carrier=work/'carrier';carrier.mkdir(exist_ok=True)
    makefile=(a.module.parent/'Makefile').read_text();objects=makefile.split('-y := ',1)[1].strip().split()
    before={}
    for name in objects:
        if name=='bootstrap.o':continue
        path=a.module.parent/name;shutil.copyfile(path,carrier/name);before[name]=hashlib.sha256(path.read_bytes()).hexdigest()
    for name in ['pidfs-device.c','pidfs-control.h']:shutil.copyfile(fixture/name,carrier/name)
    field=json.load(a.count_field.open());(out/'count-field.json').write_text(json.dumps(field,indent=2)+'\n')
    (carrier/'bootstrap.c').write_text('#define RT_PIDFS_FIRST_GET '+targets[0]['mnt_idmap_get']+'\n#define RT_PIDFS_SECOND_GET '+targets[1]['mnt_idmap_get']+'\n#define RT_PIDFS_COUNT_OFFSET '+str(field['offset'])+'\n#include "pidfs-device.c"\n')
    (carrier/'Makefile').write_text(makefile)
    run('carrier-build',['make','-s','-C',source,'O='+str(build),'M='+str(carrier),'LLVM=-18','modules'])
    for name,expected in before.items():
        if hashlib.sha256((carrier/name).read_bytes()).hexdigest()!=expected:raise ValueError('Kbuild rebuilt a Linux version object')
    (out/'version-objects.json').write_text(json.dumps(before,indent=2)+'\n')
    for name in ['bootstrap.c','Makefile','rt_pidfs_versions.ko']:(out/(name+'.gz')).write_bytes(gzip.compress((carrier/name).read_bytes()))
    effects={}
    for i,u in enumerate(versions[0]['translation_units']):
        _,compiled=compile_units(build=build,recipe=Path(u['recipe']),units=[('original'+str(i),Path(u['source_file']).read_text())],work=work,out=out,run=run)
        for entry in u['entries']:effects[entry['source']]=compiled[0]
    method='pidfs_getattr';s=Session().baseline(method,effects[method]).execute(['/bin/busybox','insmod','/rt_pidfs_versions.ko']).execute(['/pidfs-workload','global'],stdout='/output/global.csv')
    for i,actor in enumerate(ACTORS):s.link(actor,[dict(function=method,replacement=targets[i][method],source=str(effects[method]),source_function=method)],backend='native',module='rt_pidfs_versions')
    for i,actor in enumerate(ACTORS):s.spawn(actor,['/pidfs-workload','hold','/output/'+actor,targets[i][method],targets[i][method]if actor=='keep'else method,str(i+1),'1'if actor=='keep'else'0'],view=actor,ready=True,stdout='/output/'+actor+'.csv')
    s.unlink('keep').revoke('revoke').unlink('revoke').status('keep').status('revoke').execute(['/pidfs-workload','pinned']).execute(['/bin/busybox','touch','/output/keep.release','/output/revoke.release'])
    for actor in ACTORS:s.execute(['/pidfs-workload','wait','/output/'+actor,'done'])
    s.execute(['/pidfs-workload','unload']).status('keep',release_wait_ms=5000).status('revoke',release_wait_ms=5000)
    s.execute(['/bin/busybox','touch','/output/keep.finish','/output/revoke.finish'])
    for actor in ACTORS:s.join(actor)
    config=dict(sdk=source,image=a.image.resolve(),libbpf=libbpf,binding_ir=a.binding_ir.resolve(),effects_reader=a.effects_reader.resolve(),differential_effects=True,mode='native-comparison',memory_mib=2048,timeout_seconds=1200,file=['pidfs-workload='+str(client),'rt_pidfs_versions.ko='+str(carrier/'rt_pidfs_versions.ko')])
    if a.interface=='library':s.run(work=work/'session',out=out/'session',**config)
    else:
        args=['python3','-B',ROOT/'tools/rt.py','session','--plan',s.write(work/'plan.json'),'--work',work/'session','--out',out/'session']
        for key,value in config.items():
            if key=='file':
                for item in value:args+=['--file',item]
            elif value is True:args+=['--'+key.replace('_','-')]
            else:args+=['--'+key.replace('_','-'),str(value)]
        run('command',args)
    native=out/'native';native.mkdir(exist_ok=True)
    launch='/bin/busybox insmod /rt_pidfs_versions.ko\necho $? > /output/observer.rc\n/pidfs-workload global > /output/global.csv\necho $? > /output/global.rc\n'
    for actor in ACTORS:launch+='RT_WORKLOAD_READY_FD=3 /pidfs-workload hold /output/'+actor+' '+method+' '+method+' 0 0 3>/dev/null > /output/'+actor+'.csv 2> /output/'+actor+'.log &\nrt_pidfs_'+actor+'=$!\n/pidfs-workload wait /output/'+actor+' ready\n'
    launch+='/bin/busybox touch /output/keep.release /output/revoke.release\n'
    for actor in ACTORS:launch+='/pidfs-workload wait /output/'+actor+' done\n'
    launch+='/bin/busybox rmmod rt_pidfs_versions\necho $? > /output/observer-close.rc\n/bin/busybox touch /output/keep.finish /output/revoke.finish\n'
    for actor in ACTORS:launch+='wait "$rt_pidfs_'+actor+'"\necho $? > /output/'+actor+'.rc\n'
    guest(work/'native',native,a.image.resolve(),{'pidfs-workload':client,'rt_pidfs_versions.ko':carrier/'rt_pidfs_versions.ko','manager.o':work/'session/manager.o'},launch,'native',memory_mib=512,timeout_seconds=600)
    result=report(out);(out/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)


if __name__=='__main__':main()

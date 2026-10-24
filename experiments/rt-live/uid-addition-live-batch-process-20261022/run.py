#!/usr/bin/env python3
"""Add newly verified user-identity functions while old stateful process versions keep calling."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent;fixture=here.parent/'live-credential-batch-process-20261022'

def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-500:],q.stderr[-1200:],flush=True);q.check_returncode()

build=json.loads(gzip.decompress(Path('results/rt-distinct-components-20261018-01/groups-controller-build/controller.log.gz').read_bytes()).split(b'\n',1)[0])['argv'];inputs=json.loads(Path('.build/rt-credential-batches-20261020-01/runtime-inputs.json').read_text())
build=[('-I'+inputs['sdk']+v[v.index('/kernel-source/')+len('/kernel-source'):]if v.startswith('-I')and'/kernel-source/'in v else inputs['authority_load']if v.endswith('/field_authority_load.o')else inputs['authority']if v.endswith('/field_authority.o')else v)for v in build]
build[build.index('-o')+1]=str(w/'controller');build[build.index('-I/usr/lib/llvm-18/include')+1]=str(here.parent/'ondemand_switch.cpp');run('controller-build',build)
run('priority-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-pthread',fixture/'priority.c','-o',w/'priority'])
for name in ['uid-race','uid-restored','live-race']:
 source=fixture/'shared_race.c'if name=='live-race'else here/'shared_uid.c'
 flags=['-DLIVE_WORKLOAD','-DROUNDS=8192','-DOUTPUT_PREFIX="live-race"']if name=='live-race'else ['-DOUTPUT_PREFIX="'+name+'"']
 run(name+'-build',['clang-18','-O2','-g','-Wall','-Wextra','-static','-pthread',*[v for v in build if v.startswith('-I')],*flags,source,Path('.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve(),'-lelf','-lz','-lzstd','-o',w/name])
offers=json.loads(gzip.decompress((r/'functions.json.gz').read_bytes()));base_functions=['__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min','__x64_sys_umask','__x64_sys_personality','__x64_sys_getgid','__x64_sys_getegid','__x64_sys_getcpu'];fresh=['__x64_sys_getuid','__x64_sys_geteuid'];functions=base_functions+fresh
assert len(offers)==9 and {v['function']for v in offers if v['status']=='emitted'}==set(functions)
catalog=w/'catalog.json';catalog.write_text(json.dumps(offers));new=[v for v in offers if v['function']in fresh];newcatalog=w/'uid.json';newcatalog.write_text(json.dumps(new));bad=[dict(v)for v in new];wrong=next(v for v in bad if v['function']==fresh[1]);donor=next(v for v in offers if v['function']=='__x64_sys_getgid');wrong.update({k:donor[k]for k in ['object','fields']});badcatalog=w/'incomplete-uid.json';badcatalog.write_text(json.dumps(bad));(r/'incomplete-functions.json.gz').write_bytes(gzip.compress(json.dumps(bad).encode()));sample=w/'sample.json';sample.write_text(json.dumps([dict(function=n,slot=i,result_bits=64,scalar_differential=False)for i,n in enumerate(functions)]))
commands=[];positions={}
def command(label,**kw):positions[label]=len(commands);commands.append(kw)
def snapshot(tag):
 command('snapshot-'+tag,op='exec',argv=['/live-race','--snapshot',tag],native_stdout='snapshot-'+tag+'.csv',stdout='/output/snapshot-'+tag+'.csv')
 command('running-'+tag,op='job_status')
command('empty',op='status',lifetimes=True)
command('first',op='link',functions=base_functions,require_all=True)
command('second',op='link',functions=base_functions,catalog=str(catalog),require_all=True)
command('background',op='spawn',argv=['/live-race'],inherit_views=[1,2],ready=True,stdout='/output/live.csv')
snapshot('before')
command('refused',op='link',functions=fresh,catalog=str(badcatalog),require_all=True,expect_errno=-125)
snapshot('refused')
command('retire-cold',op='retire',functions=fresh[:1],candidates={fresh[0]:14})
command('cold-gone',op='status',lifetimes=True,lifetime_wait_ms=5000,lifetime_candidates=[14])
snapshot('cold-retired')
command('added',op='link',functions=fresh,catalog=str(newcatalog),require_all=True)
command('replaced',op='link',functions=fresh,catalog=str(newcatalog),require_all=True)
snapshot('published')
command('foreground',op='exec',argv=['/uid-race'],inherit_views=[3,4],native_stdout='foreground.csv',stdout='/output/foreground.csv')
command('priority',op='exec',argv=['/priority'],native_stdout='priority.csv',stdout='/output/priority.csv')
command('restore',op='rollback')
command('retire-replacement',op='retire',functions=fresh,candidates={n:17+i for i,n in enumerate(fresh)})
command('replacement-gone',op='status',lifetimes=True,lifetime_wait_ms=5000,lifetime_candidates=[17,18])
command('foreground-restored',op='exec',argv=['/uid-restored'],inherit_views=[3,3],native_stdout='foreground-restored.csv',stdout='/output/foreground-restored.csv')
snapshot('restored')
command('joined',op='join')
command('remove-addition',op='rollback')
command('retire-addition',op='retire',functions=fresh,candidates={n:15+i for i,n in enumerate(fresh)})
command('restore-first',op='rollback')
command('restore-empty',op='rollback')
command('retire-all',op='retire',functions=functions)
command('final',op='status',lifetimes=True,lifetime_wait_ms=5000)
(r/'positions.json.gz').write_bytes(gzip.compress(json.dumps(positions).encode()))
path=w/'commands.jsonl';path.write_text(''.join(json.dumps(v)+'\n'for v in commands));base=json.loads(gzip.decompress(Path('results/rt-cpu-output-source-batches-20261022-01/shared/plan.json.gz').read_bytes()));files={name:base['files'][name]for name in ['manager.o','task-manager.o','observer.o']};files.update({'controller':str(w/'controller'),'priority':str(w/'priority'),'live-race':str(w/'live-race'),'uid-race':str(w/'uid-race'),'uid-restored':str(w/'uid-restored'),'sample.json':str(sample)})
tags=['before','refused','cold-retired','published','restored']
native = """/live-race > /output/live.csv &
worker=$!
while [ ! -e /output/live-race-ready ]; do
 kill -0 "$worker" || exit 1
 /bin/busybox sleep 0.01
done
"""+''.join('/live-race --snapshot '+tag+' > /output/snapshot-'+tag+'.csv || exit 1\n'for tag in tags[:-1])+"""/uid-race > /output/foreground.csv || exit 1
/priority > /output/priority.csv || exit 1
/uid-restored > /output/foreground-restored.csv || exit 1
/live-race --snapshot restored > /output/snapshot-restored.csv || exit 1
wait "$worker" || exit 1
"""
plan=dict(image=base['image'],controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,sessions=[dict(scope='task',catalog=str(catalog),commands=str(path),environment='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o')],native=native,compare=[dict(native=n+'.csv',compiled=n+'.csv')for n in ['live','foreground','foreground-restored','priority']]+[dict(native='snapshot-'+n+'.csv',compiled='snapshot-'+n+'.csv')for n in tags])
path=w/'plan.json';path.write_text(json.dumps(plan,indent=2));run('retry',['python3','tools/rt.py','run','--plan',path,'--work',w/'retry-guests','--out',r/'retry','--guest-jobs','1'])

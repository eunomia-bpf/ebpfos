#!/usr/bin/env python3
"""Refuse a verified incompatible return type while complete process views keep calling."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent;fixture=here.parent/'live-credential-batch-process-20261022'

def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-500:],q.stderr[-1200:],flush=True);q.check_returncode()

build=json.loads(gzip.decompress(Path('results/rt-distinct-components-20261018-01/groups-controller-build/controller.log.gz').read_bytes()).split(b'\n',1)[0])['argv'];inputs=json.loads(Path('.build/rt-credential-batches-20261020-01/runtime-inputs.json').read_text())
build=[('-I'+inputs['sdk']+v[v.index('/kernel-source/')+len('/kernel-source'):]if v.startswith('-I')and'/kernel-source/'in v else inputs['authority_load']if v.endswith('/field_authority_load.o')else inputs['authority']if v.endswith('/field_authority.o')else v)for v in build]
build[build.index('-o')+1]=str(w/'controller');build[build.index('-I/usr/lib/llvm-18/include')+1]=str(here.parent/'ondemand_switch.cpp');run('controller-build',build)
for name in ['groups-race','retained-race','live-race']:
 source=here.parent/'groups-batch-retained-credentials-20261022/shared_groups.c'
 flags=['-DLIVE_WORKLOAD','-DROUNDS=8192','-DOUTPUT_PREFIX="live-race"']if name=='live-race'else ['-DOUTPUT_PREFIX="'+name+'"']
 run(name+'-build',['clang-18','-O2','-g','-Wall','-Wextra','-static','-pthread',*[v for v in build if v.startswith('-I')],*flags,source,Path('.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve(),'-lelf','-lz','-lzstd','-o',w/name])
offers=json.loads(gzip.decompress((r/'functions.json.gz').read_bytes()));functions=['__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min','__x64_sys_umask','__x64_sys_personality','__x64_sys_getgid','__x64_sys_getegid','__x64_sys_getcpu','__x64_sys_getuid','__x64_sys_geteuid','__x64_sys_getresuid','__x64_sys_getresgid','__x64_sys_getgroups'];changed=['__x64_sys_getresuid','__x64_sys_getgroups']
assert len(offers)==12 and {v['function']for v in offers if v['status']=='emitted'}==set(functions)
catalog=w/'catalog.json';catalog.write_text(json.dumps(offers));newcatalog=w/'replacement.json';newcatalog.write_text(json.dumps([v for v in offers if v['function']in changed]));badcatalog=w/'incompatible.json';badcatalog.write_bytes(gzip.decompress((r/'incompatible-functions.json.gz').read_bytes()));sample=w/'sample.json';sample.write_text(json.dumps([dict(function=n,slot=i,result_bits=64,scalar_differential=False)for i,n in enumerate(functions)]))
commands=[];positions={}
def command(label,**kw):positions[label]=len(commands);commands.append(kw)
def snapshot(tag):
 command('snapshot-'+tag,op='exec',argv=['/live-race','--snapshot',tag],native_stdout='snapshot-'+tag+'.csv',stdout='/output/snapshot-'+tag+'.csv')
 command('running-'+tag,op='job_status')
command('empty',op='status',lifetimes=True)
command('first',op='link',functions=functions,require_all=True)
command('second',op='link',functions=functions,catalog=str(catalog),require_all=True)
command('background',op='spawn',argv=['/live-race'],inherit_views=[1,2],ready=True,stdout='/output/live.csv')
snapshot('before')
command('refused',op='link',functions=changed,catalog=str(badcatalog),require_all=True,expect_errno=-125)
command('preserved',op='status',lifetimes=True)
snapshot('refused')
command('retire-cold',op='retire',functions=changed[:1],candidates={changed[0]:24})
command('cold-gone',op='status',lifetimes=True,lifetime_wait_ms=5000,lifetime_candidates=[24])
snapshot('cold-retired')
command('replaced',op='link',functions=changed,catalog=str(newcatalog),require_all=True)
snapshot('published')
command('foreground',op='exec',argv=['/groups-race'],inherit_views=[1,3],native_stdout='foreground.csv',stdout='/output/foreground.csv')
command('restore',op='rollback')
command('retire-replacement',op='retire',functions=changed,candidates={n:25+i for i,n in enumerate(changed)})
command('replacement-gone',op='status',lifetimes=True,lifetime_wait_ms=5000,lifetime_candidates=[25,26])
command('foreground-after',op='exec',argv=['/retained-race'],inherit_views=[2,2],native_stdout='foreground-after.csv',stdout='/output/foreground-after.csv')
snapshot('restored')
command('joined',op='join')
command('restore-first',op='rollback')
command('restore-empty',op='rollback')
command('retire-all',op='retire',functions=functions)
command('final',op='status',lifetimes=True,lifetime_wait_ms=5000)
(r/'positions.json.gz').write_bytes(gzip.compress(json.dumps(positions).encode()))
path=w/'commands.jsonl';path.write_text(''.join(json.dumps(v)+'\n'for v in commands));base=json.loads(gzip.decompress(Path('results/rt-cpu-output-source-batches-20261022-01/shared/plan.json.gz').read_bytes()));files={name:base['files'][name]for name in ['manager.o','task-manager.o','observer.o']};files.update({name:str(w/name)for name in ['controller','live-race','groups-race','retained-race']});files['sample.json']=str(sample)
tags=['before','refused','cold-retired','published','restored']
native = """/live-race > /output/live.csv &
worker=$!
while [ ! -e /output/live-race-ready ]; do
 kill -0 "$worker" || exit 1
 /bin/busybox sleep 0.01
done
"""+''.join('/live-race --snapshot '+tag+' > /output/snapshot-'+tag+'.csv || exit 1\n'for tag in tags[:-1])+"""/groups-race > /output/foreground.csv || exit 1
/retained-race > /output/foreground-after.csv || exit 1
/live-race --snapshot restored > /output/snapshot-restored.csv || exit 1
wait "$worker" || exit 1
"""
plan=dict(image=base['image'],controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,sessions=[dict(scope='task',catalog=str(catalog),commands=str(path),environment='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o')],native=native,compare=[dict(native=n+'.csv',compiled=n+'.csv')for n in ['live','foreground','foreground-after']]+[dict(native='snapshot-'+n+'.csv',compiled='snapshot-'+n+'.csv')for n in tags])
path=w/'plan.json';path.write_text(json.dumps(plan,indent=2));run('matched',['python3','tools/rt.py','run','--plan',path,'--work',w/'guests','--out',r/'matched','--guest-jobs','1'])

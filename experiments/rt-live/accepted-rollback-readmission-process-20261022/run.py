#!/usr/bin/env python3
"""Publish newly source-verified filesystem callbacks while task groups retain distinct views."""
import argparse,gzip,json,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--phase',default='retire');a=p.parse_args();w=a.work.resolve();r=a.out.resolve();here=Path(__file__).resolve().parent

def value(path):return json.loads(gzip.decompress(Path(path).read_bytes()))
def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-600:],q.stderr[-900:],flush=True);q.check_returncode()
base=value('results/rt-directory-position-state-batch-process-20261022-01/matched/plan.json.gz');build=value('results/rt-directory-position-state-batch-process-20261022-01/controller-build-command.json.gz')['argv']
run(a.phase+'-build',['clang-18','-O2','-g','-Wall','-Wextra','-static','-pthread',*[v for v in build if v.startswith('-I')],here/'directory.c',Path('.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve(),'-lelf','-lz','-lzstd','-o',w/'directory'])
names=['__x64_sys_getgroups','__x64_sys_umask','__x64_sys_personality'];versions=value('results/rt-group-query-common-compiler-20261022-01/functions.json.gz');peers=[v for v in value('results/rt-directory-position-state-batch-process-20261022-01/functions.json.gz')if v['function']in names[1:]];assert len(peers)==2
catalogs={}
for label in ['three','four']:
 path=w/(label+'-catalog.json');path.write_text(json.dumps([versions[label],*peers]));catalogs[label]=path
callbacks=['__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min'];files={n:base['files'][n]for n in ['controller','manager.o','task-manager.o','observer.o']};files['directory']=str(w/'directory');files['controller']=str(w/'controller');offers=value(r/'functions.json.gz');objects=[]
for item in offers:
 if item['function']not in callbacks:continue
 assert item['status']=='emitted';item=dict(item)
 for field in ['object','fields']:
  key=item['function']+'-'+field;files[key]=item[field];item[field]='/'+key
 objects.append(item)
assert len(objects)==2
path=w/'directory-catalog.json';path.write_text(json.dumps(objects));files['directory-catalog.json']=str(path)
for key,functions in [('sample.json',names),('directory-sample.json',callbacks)]:
 path=w/key;path.write_text(json.dumps([dict(function=n,slot=i,result_bits=64,scalar_differential=False)for i,n in enumerate(functions)]));files[key]=str(path)
object_commands=[]
def stage(number,label):return dict(op='exec',argv=['/directory','--stage',str(number),label],stdout='/output/stage-'+label+'.csv')
def add(case,**command):object_commands.append(dict(case=case,**command))
def select(version):return {n:version for n in callbacks}
retire=a.phase=='retire'
assert a.phase in ['keep','retire']
add('initial',op='status',lifetimes=True)
add('first',op='link',functions=callbacks,require_all=True)
object_commands.append(dict(stage(1,'published'),case='stage1'))
add('second',op='link',functions=callbacks,catalog='/directory-catalog.json',require_all=True)
object_commands.append(dict(stage(2,'replaced'),case='stage2'))
add('before',op='status',lifetimes=True)
add('undo-protected-first',op='retire',functions=callbacks,candidates=select(1),expect_errno=-125)
add('accept',op='commit')
add('accepted',op='status',lifetimes=True)
if retire:add('retire-first',op='retire',functions=callbacks,candidates=select(1))
add('after-first-retire',op='status',lifetimes=True)
add('third',op='link',functions=callbacks,catalog='/directory-catalog.json',require_all=True)
object_commands.append(dict(stage(3,'after-accept'),case='stage3'))
add('before-rollback',op='status',lifetimes=True)
add('undo-protected-base',op='retire',functions=callbacks,candidates=select(2),expect_errno=-125)
add('invalid-accept',op='commit',lifetimes=True,expect_errno=-22)
add('rollback-new',op='rollback')
add('restored',op='status',lifetimes=True)
object_commands.append(dict(stage(4,'restored-accept'),case='stage4'))
add('no-older-undo',op='rollback',expect_errno=-2)
if retire:add('retire-third',op='retire',functions=callbacks,candidates=select(3))
add('unlink-base',op='unlink',functions=callbacks,require_all=True)
add('accept-native',op='commit')
if retire:add('retire-base',op='retire',functions=callbacks,candidates=select(2))
add('all-old',op='status',lifetimes=True)
object_commands.append(dict(stage(5,'accepted-native'),case='stage5'))
if retire:
 for version in [1,2,3]:add('stale-'+str(version),op='link',functions=callbacks,candidates=select(version),require_all=True,expect_errno=-125)
add('fourth',op='link',functions=callbacks,catalog='/directory-catalog.json',require_all=True)
if retire:add('stale-after-readmission',op='link',functions=callbacks,candidates={callbacks[0]:1,callbacks[1]:3},require_all=True,expect_errno=-125)
object_commands.append(dict(stage(6,'readmitted'),case='stage6'))
add('readmitted',op='status',lifetimes=True)
add('unlink-final',op='unlink',functions=callbacks,require_all=True)
add('accept-final',op='commit')
if retire:
 add('retire-final',op='retire',functions=callbacks,candidates=select(4))
 add('again',op='retire',functions=callbacks,candidates=select(1))
add('final',op='status',lifetimes=True)
path=w/'directory-commands.jsonl';path.write_text(''.join(json.dumps(v)+'\n'for v in object_commands));files['directory-commands.jsonl']=str(path)
commands=[dict(op='status',lifetimes=True),dict(op='link',functions=names,require_all=True),dict(op='link',functions=names,catalog=str(catalogs['four']),require_all=True),dict(op='spawn',argv=['/directory','--serve'],inherit_views=[1,2],ready=True,stdout='/output/server.csv'),dict(op='exec',argv=['/bin/busybox','mkdir','-p','/output/objects'],stdout='/output/object-directory.txt'),dict(op='exec',argv=['/bin/busybox','env','RT_LINK_COUNT_PLAN=/directory-sample.json','RT_LINK_COUNT_OBJECT=/observer.o','/controller','/directory-catalog.json','/manager.o','commands','/directory-commands.jsonl','/output/objects'],stdout='/output/object-session.jsonl'),dict(op='job_status'),dict(op='unlink',functions=names,require_all=True),dict(op='commit'),dict(op='retire',functions=names),dict(op='status',lifetimes=True),stage(7,'task-retired'),dict(op='exec',argv=['/directory','--stop'],native_stdout='stopped.csv',stdout='/output/stopped.csv'),dict(op='join'),dict(op='status',lifetimes=True,lifetime_wait_ms=5000)]
commands[11]['native_stdout']='stage-task-retired.csv'
path=w/'commands.jsonl';path.write_text(''.join(json.dumps(v)+'\n'for v in commands))
native='''/directory --serve > /output/server.csv &
worker=$!
while [ ! -e /output/directory-ready ]; do
 kill -0 "$worker" || exit 1
 /bin/busybox sleep 0.01
done
'''
for i,label in enumerate(['published','replaced','after-accept','restored-accept','accepted-native','readmitted','task-retired'],1):native+='/directory --stage '+str(i)+' '+label+' > /output/stage-'+label+'.csv || exit 1\n'
native+='/directory --stop > /output/stopped.csv || exit 1\nwait "$worker" || exit 1\n'
compare=[dict(native=n+'.csv',compiled=n+'.csv')for n in ['server','stopped',*['stage-'+v for v in ['published','replaced','after-accept','restored-accept','accepted-native','readmitted','task-retired']],*[f'fs-{stage}-{group}'for stage in range(1,8)for group in range(2)]]]
plan=dict(image=base['image'],controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,nested_sessions=[dict(scope='global',commands='directory-commands.jsonl',results='object-session.jsonl')],sessions=[dict(scope='task',catalog=str(catalogs['three']),commands=str(path),environment='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o')],native=native,compare=compare,timeout_seconds=300)
path=w/(a.phase+'-plan.json');path.write_text(json.dumps(plan));run(a.phase,['python3','tools/rt.py','run','--plan',path,'--work',w/(a.phase+'-guests'),'--out',r/a.phase,'--guest-jobs','1'])

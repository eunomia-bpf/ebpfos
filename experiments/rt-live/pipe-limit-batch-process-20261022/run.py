#!/usr/bin/env python3
"""Publish the pipe-limit read converter with retained callback and task versions."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--phase',default='final');p.add_argument('--replay-failure',action='store_true');a=p.parse_args();w=a.work.resolve();r=a.out.resolve();here=Path(__file__).resolve().parent

def value(path):return json.loads(gzip.decompress(Path(path).read_bytes()))
def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-600:],q.stderr[-900:],flush=True);q.check_returncode()
base=value('results/rt-directory-position-state-batch-process-20261022-01/matched/plan.json.gz');build=value('results/rt-directory-position-state-batch-process-20261022-01/controller-build-command.json.gz')['argv']
run(a.phase+'-build',['clang-18','-O2','-g','-Wall','-Wextra','-static','-pthread',*(['-DRT_REPLAY_PIPE_LIMIT_ERROR']if a.replay_failure else[]),*[v for v in build if v.startswith('-I')],here/'directory.c',Path('.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve(),'-lelf','-lz','-lzstd','-o',w/'directory'])
names=['__x64_sys_getgroups','__x64_sys_umask','__x64_sys_personality'];versions=value('results/rt-group-query-common-compiler-20261022-01/functions.json.gz');peers=[v for v in value('results/rt-directory-position-state-batch-process-20261022-01/functions.json.gz')if v['function']in names[1:]];assert len(peers)==2
catalogs={}
for label in ['three','four']:
 path=w/(label+'-catalog.json');path.write_text(json.dumps([versions[label],*peers]));catalogs[label]=path
callbacks=['proc_uint_k2u_conv','bpffs_obj_open','offset_dir_llseek','generic_read_dir'];files={n:base['files'][n]for n in ['controller','manager.o','task-manager.o','observer.o']};files['directory']=str(w/'directory');offers=value(r/'functions.json.gz')+[v for v in value('results/rt-pinned-object-batch-process-20261022-01/functions.json.gz')if v['function']=='bpffs_obj_open']+[v for v in value('results/rt-offset-directory-batch-process-20261022-01/functions.json.gz')if v['function']in ['offset_dir_llseek','generic_read_dir']];objects=[]
for item in offers:
 if item['function']not in callbacks:continue
 assert item['status']=='emitted';item=dict(item)
 for field in ['object','fields']:
  key=item['function']+'-'+field;files[key]=item[field];item[field]='/'+key
 objects.append(item)
assert len(objects)==4
path=w/'directory-catalog.json';path.write_text(json.dumps(objects));files['directory-catalog.json']=str(path)
for key,functions in [('sample.json',names),('directory-sample.json',callbacks)]:
 path=w/key;path.write_text(json.dumps([dict(function=n,slot=i,result_bits=64,scalar_differential=False)for i,n in enumerate(functions)]));files[key]=str(path)
object_commands=[]
def stage(number,label):return dict(op='exec',argv=['/directory','--stage',str(number),label],stdout='/output/stage-'+label+'.csv')
object_commands=[dict(op='status'),dict(op='link',functions=callbacks,require_all=True),stage(1,'published'),dict(op='link',functions=callbacks,catalog='/directory-catalog.json',require_all=True),stage(2,'replaced'),dict(op='rollback'),stage(3,'restored'),dict(op='unlink',functions=callbacks,require_all=True),stage(4,'unlinked'),dict(op='status')]
path=w/'directory-commands.jsonl';path.write_text(''.join(json.dumps(v)+'\n'for v in object_commands));files['directory-commands.jsonl']=str(path)
commands=[dict(op='status',lifetimes=True),dict(op='link',functions=names,require_all=True),dict(op='link',functions=names,catalog=str(catalogs['four']),require_all=True),dict(op='spawn',argv=['/directory','--serve'],inherit_views=[1,2],ready=True,stdout='/output/server.csv'),dict(op='exec',argv=['/bin/busybox','mkdir','-p','/output/objects'],stdout='/output/object-directory.txt'),dict(op='exec',argv=['/bin/busybox','env','RT_LINK_COUNT_PLAN=/directory-sample.json','RT_LINK_COUNT_OBJECT=/observer.o','/controller','/directory-catalog.json','/manager.o','commands','/directory-commands.jsonl','/output/objects'],stdout='/output/object-session.jsonl'),dict(op='job_status'),dict(op='unlink',functions=names,require_all=True),dict(op='commit'),dict(op='retire',functions=names),dict(op='status',lifetimes=True),stage(5,'task-retired'),dict(op='exec',argv=['/directory','--stop'],native_stdout='stopped.csv',stdout='/output/stopped.csv'),dict(op='join'),dict(op='status',lifetimes=True,lifetime_wait_ms=5000)]
commands[11]['native_stdout']='stage-task-retired.csv'
path=w/'commands.jsonl';path.write_text(''.join(json.dumps(v)+'\n'for v in commands))
native='''/directory --serve > /output/server.csv &
worker=$!
while [ ! -e /output/directory-ready ]; do
 kill -0 "$worker" || exit 1
 /bin/busybox sleep 0.01
done
'''
for i,label in enumerate(['published','replaced','restored','unlinked','task-retired'],1):native+='/directory --stage '+str(i)+' '+label+' > /output/stage-'+label+'.csv || exit 1\n'
native+='/directory --stop > /output/stopped.csv || exit 1\nwait "$worker" || exit 1\n'
compare=[dict(native=n+'.csv',compiled=n+'.csv')for n in ['server','stopped',*['stage-'+v for v in ['published','replaced','restored','unlinked','task-retired']]]]
plan=dict(image=base['image'],controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,sessions=[dict(scope='task',catalog=str(catalogs['three']),commands=str(path),environment='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o')],native=native,compare=compare,timeout_seconds=300)
path=w/(a.phase+'-plan.json');path.write_text(json.dumps(plan));run(a.phase,['python3','tools/rt.py','run','--plan',path,'--work',w/(a.phase+'-guests'),'--out',r/a.phase,'--guest-jobs','1'])

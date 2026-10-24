#!/usr/bin/env python3
"""Share one descriptor table across distinct process versions and callback batches."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--phase',default='matched');p.add_argument('--trace',action='store_true');p.add_argument('--priced',action='store_true');a=p.parse_args();w=a.work.resolve();r=a.out.resolve();here=Path(__file__).resolve().parent

def value(path):return json.loads(gzip.decompress(Path(path).read_bytes()))
def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-600:],q.stderr[-900:],flush=True);q.check_returncode()
base=value('results/rt-directory-position-state-batch-process-20261022-01/matched/plan.json.gz');build=value('results/rt-directory-position-state-batch-process-20261022-01/controller-build-command.json.gz')['argv']
run(a.phase+'-build',['clang-18','-O2','-g','-Wall','-Wextra','-static','-pthread',*[v for v in build if v.startswith('-I')],here/'directory.c',Path('.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve(),'-lelf','-lz','-lzstd','-o',w/'directory'])
bridge_build=[str(here/'bridge.cpp')if v.endswith('.cpp')else v for v in build if not v.endswith('.o')];bridge_build[bridge_build.index('-o')+1]=str(w/'bridge');run(a.phase+'-bridge-build',bridge_build)
names=['__x64_sys_getgroups','__x64_sys_umask','__x64_sys_personality'];versions=value('results/rt-group-query-common-compiler-20261022-01/functions.json.gz');peers=[v for v in value('results/rt-directory-position-state-batch-process-20261022-01/functions.json.gz')if v['function']in names[1:]];assert len(peers)==2
catalogs={}
for label in ['three','four']:
 path=w/(label+'-catalog.json');path.write_text(json.dumps([versions[label],*peers]));catalogs[label]=path
callbacks=['empty_dir_setattr','empty_dir_listxattr','offset_dir_llseek','generic_read_dir'];files={n:base['files'][n]for n in ['controller','manager.o','task-manager.o','observer.o']};files['controller']=str(w/'controller');files['directory']=str(w/'directory');files['bridge']=str(w/'bridge');offers=value(r/'functions.json.gz')+[v for v in value('results/rt-offset-directory-batch-process-20261022-01/functions.json.gz')if v['function']in ['offset_dir_llseek','generic_read_dir']];objects=[]
for item in offers:
 if item['function']not in callbacks:continue
 assert item['status']=='emitted';item=dict(item)
 for field in ['object','fields']:
  key=item['function']+'-'+field;files[key]=item[field];item[field]='/'+key
 objects.append(item)
assert len(objects)==4
path=w/'directory-catalog.json';path.write_text(json.dumps(objects));files['directory-catalog.json']=str(path)
refused=next(v for v in value(r/'functions.json.gz')if v['function']=='proc_apply_options');assert refused['status']=='native'
path=w/'refused-catalog.json';path.write_text(json.dumps([*objects,refused]));files['refused-catalog.json']=str(path)
for key,functions in [('sample.json',names),('directory-sample.json',callbacks)]:
 path=w/key;path.write_text(json.dumps([dict(function=n,slot=i,result_bits=64,scalar_differential=False)for i,n in enumerate(functions)]));files[key]=str(path)
object_commands=[]
def stage(number,label):return dict(op='exec',argv=['/directory','--stage',str(number),label],stdout='/output/stage-'+label+'.csv')
def control(mode):return dict(op='exec',argv=['/directory','--'+mode],stdout='/output/mount-'+mode+'.txt')
object_commands=[dict(op='status'),dict(op='link',functions=callbacks,candidates={n:1 for n in callbacks},require_all=True),control('cover'),stage(1,'covered'),control('detach'),dict(op='link',functions=callbacks,candidates={n:2 for n in callbacks},require_all=True),stage(2,'detached'),dict(op='link',functions=callbacks,candidates={n:1 for n in callbacks},require_all=True),control('cover'),stage(3,'resident-covered'),control('uncover'),dict(op='rollback'),stage(4,'restored-detached'),dict(op='unlink',functions=callbacks,require_all=True),stage(5,'unlinked'),dict(op='status')]
path=w/'directory-commands.jsonl';path.write_text(''.join(json.dumps(v)+'\n'for v in object_commands));files['directory-commands.jsonl']=str(path)
commands=[dict(op='status',lifetimes=True),dict(op='link',functions=names,require_all=True),dict(op='link',functions=names,catalog=str(catalogs['four']),require_all=True),dict(op='spawn',argv=['/directory','--serve'],inherit_views=[1,2],ready=True,stdout='/output/server.csv'),dict(op='exec',argv=['/bin/busybox','mkdir','-p','/output/objects'],stdout='/output/object-directory.txt'),dict(op='exec',argv=['/bin/busybox','env','RT_LINK_COUNT_PLAN=/directory-sample.json','RT_LINK_COUNT_OBJECT=/observer.o','/bridge','12'if a.priced else'6','1','1'if a.phase=='priced-b'else'0'],stdout='/output/object-session.jsonl'),dict(op='job_status'),dict(op='unlink',functions=names,require_all=True),dict(op='commit'),dict(op='retire',functions=names),dict(op='status',lifetimes=True),stage(6,'task-retired'),dict(op='exec',argv=['/directory','--stop'],native_stdout='stopped.csv',stdout='/output/stopped.csv'),dict(op='join'),dict(op='status',lifetimes=True,lifetime_wait_ms=5000)]
commands[11]['native_stdout']='stage-task-retired.csv'
if a.priced:commands[5]['argv']=['/bridge','12','1','1'if a.phase=='priced-b'else'0']
if a.trace:commands[5]['argv']=['/bin/busybox','env','RT_BENCH_TRACE=1',*commands[5]['argv']]
path=w/'commands.jsonl';path.write_text(''.join(json.dumps(v)+'\n'for v in commands))
native='''/directory --serve > /output/server.csv &
worker=$!
while [ ! -e /output/directory-ready ]; do
 kill -0 "$worker" || exit 1
 /bin/busybox sleep 0.01
done
/directory --probe > /output/probe-native.csv || exit 1
'''
for i,label in enumerate(['covered','detached','resident-covered','restored-detached','unlinked','task-retired'],1):
 if i in [1,3]:native+='/directory --cover || exit 1\n'
 if i==2:native+='/directory --detach || exit 1\n'
 if i==4:native+='/directory --uncover || exit 1\n'
 native+='/directory --stage '+str(i)+' '+label+' > /output/stage-'+label+'.csv || exit 1\n'
native+='/directory --stop > /output/stopped.csv || exit 1\nwait "$worker" || exit 1\n'
compare=[dict(native=n+'.csv',compiled=n+'.csv')for n in ['server','stopped',*['stage-'+v for v in ['covered','detached','resident-covered','restored-detached','unlinked','task-retired']]]]
compare.append(dict(native='probe-native.csv',compiled='probe-native.csv'))
plan=dict(image=base['image'],controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,sessions=[dict(scope='task',catalog=str(catalogs['three']),commands=str(path),environment=''if a.priced else'RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o')],native=native,compare=compare,timeout_seconds=300)
path=w/(a.phase+'-plan.json');path.write_text(json.dumps(plan));run(a.phase,['python3','tools/rt.py','run','--plan',path,'--work',w/(a.phase+'-guests'),'--out',r/a.phase,'--guest-jobs','1'])

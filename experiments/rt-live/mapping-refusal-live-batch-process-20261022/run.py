#!/usr/bin/env python3
"""Keep live groups and complete bindings intact after current-image mapping refusal."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--skip-build',action='store_true');p.add_argument('--phase',default='corrected');a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent;fixture=here.parent/'live-credential-batch-process-20261022'

def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-500:],q.stderr[-1200:],flush=True);q.check_returncode()

build=json.loads(gzip.decompress(Path('results/rt-distinct-components-20261018-01/groups-controller-build/controller.log.gz').read_bytes()).split(b'\n',1)[0])['argv'];inputs=json.loads(Path('.build/rt-credential-batches-20261020-01/runtime-inputs.json').read_text())
build=[('-I'+inputs['sdk']+v[v.index('/kernel-source/')+len('/kernel-source'):]if v.startswith('-I')and'/kernel-source/'in v else inputs['authority_load']if v.endswith('/field_authority_load.o')else inputs['authority']if v.endswith('/field_authority.o')else v)for v in build]
build[build.index('-o')+1]=str(w/'controller');build[build.index('-I/usr/lib/llvm-18/include')+1]=str(here.parent/'ondemand_switch.cpp')
if not a.skip_build:run('controller-build',build)
for name in ['groups-race','retained-race','live-race','object-first','object-preloaded','object-restored','object-refused-write','object-mixed-write','object-refused-read','object-mixed-read','object-restored-write','object-restored-final']:
 if a.skip_build:continue
 source=here.parent/'file-sync-state-batch-process-20261022/file_sync.c'
 flags=['-DLIVE_WORKLOAD','-DROUNDS=8192','-DOUTPUT_PREFIX="live-race"']if name=='live-race'else ['-DOUTPUT_PREFIX="'+name+'"']
 if name.startswith('object-'):flags+=['-DROUNDS=256']
 run(name+'-build',['clang-18','-O2','-g','-Wall','-Wextra','-static','-pthread',*[v for v in build if v.startswith('-I')],*flags,source,Path('.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve(),'-lelf','-lz','-lzstd','-o',w/name])
offers=json.loads(gzip.decompress((r/'functions.json.gz').read_bytes()));functions=['__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min','__x64_sys_umask','__x64_sys_personality','__x64_sys_getgid','__x64_sys_getegid','__x64_sys_getcpu','__x64_sys_getuid','__x64_sys_geteuid','__x64_sys_getresuid','__x64_sys_getresgid','__x64_sys_getgroups'];changed=['__x64_sys_getresuid','__x64_sys_getgroups']
assert len(offers)==20 and {v['function']for v in offers if v['status']=='emitted'}==set(functions)|{'read_null','write_null','null_lseek','read_iter_null','pipe_to_null','noop_llseek','write_full','noop_fsync'}
catalog=w/'catalog.json';catalog.write_text(json.dumps([v for v in offers if v['function']in functions]));newcatalog=w/'replacement.json';newcatalog.write_text(json.dumps([v for v in offers if v['function']in changed]));sample=w/'sample.json';sample.write_text(json.dumps([dict(function=n,slot=i,result_bits=64,scalar_differential=False)for i,n in enumerate(functions)]))
null_catalog=w/'null-catalog.json';object_files={};object_rows=[]
for row in offers:
 if row['function']not in ['read_null','write_null','null_lseek','read_iter_null','pipe_to_null','noop_llseek','write_full','noop_fsync']:continue
 row=dict(row)
 for field in ['object','fields']:
  guest='null-'+row['function']+'-'+field;object_files[guest]=row[field];row[field]='/'+guest
 object_rows.append(row)
null_catalog.write_text(json.dumps(object_rows))
null_sample=w/'null-sample.json';null_sample.write_text(json.dumps([dict(function=n,slot=i,result_bits=64,scalar_differential=False)for i,n in enumerate(['read_null','write_null','null_lseek','read_iter_null','pipe_to_null','noop_llseek','write_full','noop_fsync'])]))
null_commands=[dict(op='status'),dict(op='link',functions=['read_null','write_null','null_lseek','read_iter_null','pipe_to_null','noop_llseek','write_full','noop_fsync'],require_all=True)]
def object_stage(stage):
 null_commands.append(dict(op='exec',argv=['/object-'+stage],stdout='/output/object-'+stage+'.csv'))
 null_commands.append(dict(op='exec',argv=['/live-race','--snapshot','objects-'+stage],stdout='/output/snapshot-objects-'+stage+'.csv'))
def loads(stage):
 null_commands.append(dict(op='exec',argv=['/bin/busybox','sh','-c','/bin/busybox ls /output/objects/candidate*.load-attempts.csv | /bin/busybox wc -l'],stdout='/output/loads-'+stage+'.txt'))
object_stage('first');loads('after-first')
null_commands.append(dict(op='link',functions=['read_null','write_null','null_lseek','read_iter_null','pipe_to_null','noop_llseek','write_full','noop_fsync'],require_all=True,catalog='/null-catalog.json'));object_stage('preloaded')
null_commands.append(dict(op='rollback'));object_stage('restored')
loads('before-refusal')
null_commands.append(dict(op='link',functions=['read_null','write_null','null_lseek','read_iter_null','pipe_to_null','noop_llseek','write_full','noop_fsync'],require_all=True,candidates={'read_null':1,'write_null':99,'null_lseek':1,'read_iter_null':1,'pipe_to_null':1,'noop_llseek':1,'write_full':1,'noop_fsync':1}));object_stage('refused-write')
null_commands.append(dict(op='link',functions=['read_null','write_null','null_lseek','read_iter_null','pipe_to_null','noop_llseek','write_full','noop_fsync'],require_all=True,candidates={'read_null':1,'write_null':2,'null_lseek':1,'read_iter_null':1,'pipe_to_null':1,'noop_llseek':1,'write_full':2,'noop_fsync':2}));object_stage('mixed-write')
null_commands.append(dict(op='link',functions=['write_null','read_null','null_lseek','read_iter_null','pipe_to_null','noop_llseek','write_full','noop_fsync'],require_all=True,candidates={'read_null':99,'write_null':2,'null_lseek':1,'read_iter_null':1,'pipe_to_null':1,'noop_llseek':1,'write_full':2,'noop_fsync':2}));object_stage('refused-read')
loads('after-refusal')
null_commands.append(dict(op='link',functions=['read_null','write_null','null_lseek','read_iter_null','pipe_to_null','noop_llseek','write_full','noop_fsync'],require_all=True,candidates={'read_null':2,'write_null':1,'null_lseek':2,'read_iter_null':2,'pipe_to_null':2,'noop_llseek':2,'write_full':1,'noop_fsync':1}));object_stage('mixed-read')
null_commands.append(dict(op='rollback'));object_stage('restored-write')
null_commands.append(dict(op='rollback'));object_stage('restored-final');loads('after-resident')
null_commands.extend([dict(op='unlink',functions=['read_null','write_null','null_lseek','read_iter_null','pipe_to_null','noop_llseek','write_full','noop_fsync'],require_all=True),dict(op='status')])
null_path=w/'null-commands.jsonl';null_path.write_text(''.join(json.dumps(v)+'\n'for v in null_commands))
commands=[];positions={}
def command(label,**kw):positions[label]=len(commands);commands.append(kw)
def snapshot(tag):
 command('snapshot-'+tag,op='exec',argv=['/live-race','--snapshot',tag],native_stdout='snapshot-'+tag+'.csv',stdout='/output/snapshot-'+tag+'.csv')
 command('running-'+tag,op='job_status')
def retire(label,start,keep=False):command(label,op='retire',functions=functions,candidates={n:start+i for i,n in enumerate(functions)},keep_observer=keep)
command('empty',op='status',lifetimes=True)
command('first',op='link',functions=functions,require_all=True)
command('second',op='link',functions=functions,catalog=str(catalog),require_all=True)
command('background',op='spawn',argv=['/live-race'],inherit_views=[1,2],ready=True,stdout='/output/live.csv')
snapshot('before')
command('mapping-refusal',op='link',functions=changed+['__x64_sys_mmap','__x64_sys_munmap'],catalog=str(w/'bad-catalog.json'),require_all=True,expect_errno=-125)
command('cold-after-refusal',op='status',counts=True)
snapshot('mapping-refusal')
command('loads-after-refusal',op='exec',argv=['/bin/busybox','sh','-c','/bin/busybox ls /output/session-0/candidate*.load-attempts.csv | /bin/busybox wc -l'],stdout='/output/state-loads-after-refusal.txt')
command('object-directory',op='exec',argv=['/bin/busybox','mkdir','-p','/output/objects'],stdout='/output/object-directory.txt')
command('objects',op='exec',argv=['/bin/busybox','env','RT_LINK_COUNT_PLAN=/null-sample.json','RT_LINK_COUNT_OBJECT=/observer.o','/controller','/null-catalog.json','/manager.o','commands','/null-commands.jsonl','/output/objects'],stdout='/output/object-session.jsonl')
command('replacement-before',op='link',functions=changed,candidates={name:24+i for i,name in enumerate(changed)},require_all=True)
command('loads-after-resident',op='exec',argv=['/bin/busybox','sh','-c','/bin/busybox ls /output/session-0/candidate*.load-attempts.csv | /bin/busybox wc -l'],stdout='/output/state-loads-after-resident.txt')
command('foreground',op='exec',argv=['/groups-race'],inherit_views=[1,3],native_stdout='foreground.csv',stdout='/output/foreground.csv')
command('new-base',op='link',functions=functions,catalog=str(catalog),require_all=True)
command('loads-after-new-base',op='exec',argv=['/bin/busybox','sh','-c','/bin/busybox ls /output/session-0/candidate*.load-attempts.csv | /bin/busybox wc -l'],stdout='/output/state-loads-after-new-base.txt')
command('accept',op='commit')
retire('retire-first',0,True);retire('retire-second',12,True)
command('fork-start',op='exec',argv=['/live-race','--fork-start'],native_stdout='fork-start.csv',stdout='/output/fork-start.csv')
command('forked',op='status',lifetimes=True,counts=True)
snapshot('forked')
command('replacement-after',op='link',functions=changed,catalog=str(newcatalog),require_all=True)
command('loads-after-replacement-after',op='exec',argv=['/bin/busybox','sh','-c','/bin/busybox ls /output/session-0/candidate*.load-attempts.csv | /bin/busybox wc -l'],stdout='/output/state-loads-after-replacement-after.txt')
snapshot('republished')
retire('detach-first',0);retire('detach-second',12)
command('unobserved',op='status',lifetimes=True)
command('fork-release',op='exec',argv=['/live-race','--fork-release'],native_stdout='fork-release.csv',stdout='/output/fork-release.csv')
snapshot('children-done')
command('foreground-after',op='exec',argv=['/retained-race'],inherit_views=[1,1],native_stdout='foreground-after.csv',stdout='/output/foreground-after.csv')
command('unlink',op='unlink',functions=functions,require_all=True)
command('discard',op='commit')
command('retire-newer',op='retire',functions=functions)
command('newer-gone',op='status',lifetimes=True,lifetime_wait_ms=5000,lifetime_candidates=list(range(24,40)))
snapshot('all-retired')
command('joined',op='join')
command('final',op='status',lifetimes=True,lifetime_wait_ms=5000)
(r/'positions.json.gz').write_bytes(gzip.compress(json.dumps(positions).encode()))
path=w/'commands.jsonl';path.write_text(''.join(json.dumps(v)+'\n'for v in commands));base=json.loads(gzip.decompress(Path('results/rt-cpu-output-source-batches-20261022-01/shared/plan.json.gz').read_bytes()));files={name:base['files'][name]for name in ['manager.o','task-manager.o','observer.o']};files.update({name:str(w/name)for name in ['controller','live-race','groups-race','retained-race','object-first','object-preloaded','object-restored','object-refused-write','object-mixed-write','object-refused-read','object-mixed-read','object-restored-write','object-restored-final']});files.update(object_files);files['sample.json']=str(sample);files['null-catalog.json']=str(null_catalog);files['null-sample.json']=str(null_sample);files['null-commands.jsonl']=str(null_path)
tags=['before','mapping-refusal','forked','republished','children-done','all-retired']
native = """/live-race > /output/live.csv &
worker=$!
while [ ! -e /output/live-race-ready ]; do
 kill -0 "$worker" || exit 1
 /bin/busybox sleep 0.01
done
/live-race --snapshot before > /output/snapshot-before.csv || exit 1
/live-race --snapshot mapping-refusal > /output/snapshot-mapping-refusal.csv || exit 1
/object-first > /output/object-first.csv || exit 1
/live-race --snapshot objects-first > /output/snapshot-objects-first.csv || exit 1
/object-preloaded > /output/object-preloaded.csv || exit 1
/live-race --snapshot objects-preloaded > /output/snapshot-objects-preloaded.csv || exit 1
/object-restored > /output/object-restored.csv || exit 1
/live-race --snapshot objects-restored > /output/snapshot-objects-restored.csv || exit 1
/object-refused-write > /output/object-refused-write.csv || exit 1
/live-race --snapshot objects-refused-write > /output/snapshot-objects-refused-write.csv || exit 1
/object-mixed-write > /output/object-mixed-write.csv || exit 1
/live-race --snapshot objects-mixed-write > /output/snapshot-objects-mixed-write.csv || exit 1
/object-refused-read > /output/object-refused-read.csv || exit 1
/live-race --snapshot objects-refused-read > /output/snapshot-objects-refused-read.csv || exit 1
/object-mixed-read > /output/object-mixed-read.csv || exit 1
/live-race --snapshot objects-mixed-read > /output/snapshot-objects-mixed-read.csv || exit 1
/object-restored-write > /output/object-restored-write.csv || exit 1
/live-race --snapshot objects-restored-write > /output/snapshot-objects-restored-write.csv || exit 1
/object-restored-final > /output/object-restored-final.csv || exit 1
/live-race --snapshot objects-restored-final > /output/snapshot-objects-restored-final.csv || exit 1
/groups-race > /output/foreground.csv || exit 1
/live-race --fork-start > /output/fork-start.csv || exit 1
/live-race --snapshot forked > /output/snapshot-forked.csv || exit 1
/live-race --snapshot republished > /output/snapshot-republished.csv || exit 1
/live-race --fork-release > /output/fork-release.csv || exit 1
/live-race --snapshot children-done > /output/snapshot-children-done.csv || exit 1
/retained-race > /output/foreground-after.csv || exit 1
/live-race --snapshot all-retired > /output/snapshot-all-retired.csv || exit 1
wait "$worker" || exit 1
"""
plan=dict(image=base['image'],controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,sessions=[dict(scope='task',catalog=str(catalog),commands=str(path),environment='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o')],native=native,compare=[dict(native=n+'.csv',compiled=n+'.csv')for n in ['live','foreground','foreground-after','fork-start','fork-release']]+[dict(native='snapshot-'+n+'.csv',compiled='snapshot-'+n+'.csv')for n in tags]+[dict(native='object-'+n+'.csv',compiled='object-'+n+'.csv')for n in ['first', 'preloaded', 'restored', 'refused-write', 'mixed-write', 'refused-read', 'mixed-read', 'restored-write', 'restored-final']]+[dict(native='snapshot-objects-'+n+'.csv',compiled='snapshot-objects-'+n+'.csv')for n in ['first', 'preloaded', 'restored', 'refused-write', 'mixed-write', 'refused-read', 'mixed-read', 'restored-write', 'restored-final']])
path=w/'plan.json';path.write_text(json.dumps(plan,indent=2));run(a.phase,['python3','tools/rt.py','run','--plan',path,'--work',w/(a.phase+'-guests'),'--out',r/a.phase,'--guest-jobs','1'])

"""Check task-local fault revocation through the shared RT named service in KVM."""
import argparse,csv,gzip,io,json,statistics,subprocess,sys
from pathlib import Path
from runtime.link.pipeline import ROOT,run_plan


def main(arguments=None):
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['sdk','kernel-source','kernel-build','image','libbpf','work','out']:
  p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--pahole',required=True)
 p.add_argument('--csv',type=Path)
 p.add_argument('--bulk',type=Path,help='Optional separate native journal regression output')
 a=p.parse_args(arguments);w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 fixtures=ROOT/'tests/task-revocation';sdk=a.sdk.resolve();libbpf=a.libbpf.resolve()
 def run(label,argv,cwd=None):
  argv=list(map(str,argv));q=subprocess.run(argv,cwd=cwd,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
  if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-2500:])
  return q.stdout
 sys.path.insert(0,str(ROOT/'experiments/rt-live'))
 from entry_build import build,sdk_includes
 includes=sdk_includes(sdk,w,run)
 run('type-reader',['clang-18','-O2',*includes,ROOT/'tools/ownership/btf_header.c',libbpf,'-lelf','-lz','-o',w/'btf-header'])
 (w/'native.h').write_bytes(run('native-types',[w/'btf-header',a.kernel_build.resolve()/'vmlinux','__x64_sys_sched_get_priority_min']))
 for name,define in [('stable',[]),('fault',['-DRT_TEST_REVOKE']),('callback',['-DRT_TEST_CALLBACK'])]:
  run('version-'+name,['clang-18','-target','bpf','-mcpu=v3','-g','-O2',*define,*includes,'-I/usr/include/x86_64-linux-gnu','-I'+str(w),'-c',fixtures/'version.bpf.c','-o',w/(name+'.o')])
 (w/'fields.tsv').write_text('function\tbtf_id\toffset\tsize\n')
 catalogs={}
 for name in ['stable','fault','callback']:
  path=w/(name+'.json');path.write_text(json.dumps([dict(function='__x64_sys_sched_get_priority_min',status='emitted',object=str(w/(name+'.o')),fields=str(w/'fields.tsv'))]));catalogs[name]=path
 for name in ['field_authority','field_authority_load']:
  run(name,['clang-18','-O2',*includes,'-c',ROOT/'tools/componentizer/idioms'/(name+'.c'),'-o',w/(name+'.o')])
 build(catalogs['stable'],sdk,libbpf,w/'field_authority.o',w/'field_authority_load.o',w/'rt',out/'rt-build',independent=True)
 run('workload',['cc','-static','-O2',fixtures/'workload.c','-o',w/'task-workload'])
 modules=w/'modules';modules.mkdir(exist_ok=True);(modules/'hold.c').write_bytes((fixtures/'hold.c').read_bytes())
 (modules/'Makefile').write_text('obj-m += rt_revoke_hold.o\nrt_revoke_hold-y := hold.o\n')
 make=['make','-s','-C',a.kernel_source.resolve(),'O='+str(a.kernel_build.resolve()),'LLVM=-18','PAHOLE='+a.pahole,'M='+str(modules)]
 run('module-clean',make+['clean']);run('hold-module',make+['modules'])
 function='__x64_sys_sched_get_priority_min'
 def execute(mode,stdout,session=0,**extra):return dict(op='exec',argv=['/task-workload',mode],stdout='/output/session-'+str(session)+'/'+stdout,**extra)
 commands=[execute('1','native-before.csv'),dict(op='link',functions=[function],require_all=True),execute('2','stable.csv'),
  dict(op='link',functions=[function],require_all=True,catalog=str(catalogs['fault'])),
  dict(op='spawn',argv=['/task-workload','hold'],stdout='/output/session-0/fault.csv',ready=True),execute('entered','entered.csv'),
  dict(op='unlink',functions=[function],require_all=True),dict(op='commit'),dict(op='retire',functions=[function]),
  dict(op='status',lifetimes=True),execute('pinned','pinned.csv'),execute('1','native-during.csv'),dict(op='join'),
  dict(op='status',lifetimes=True,lifetime_wait_ms=5000),execute('unload','unload.csv'),execute('1','native-after.csv'),dict(op='link',functions=[function],require_all=True,catalog=str(catalogs['callback']),expect_errno=-125)]
 refused=[dict(op='link',functions=[function],require_all=True),execute('unrevocable','refused.csv',session=2),dict(op='unlink',functions=[function],require_all=True),dict(op='commit'),dict(op='retire',functions=[function]),dict(op='link',functions=[function],require_all=True,catalog=str(catalogs['callback'])),execute('2','callback.csv',session=2),dict(op='unlink',functions=[function],require_all=True),dict(op='commit'),dict(op='retire',functions=[function])]
 sessions=[]
 for name,rows,catalog,environment in [('selected',commands,catalogs['stable'],'RT_TASK_REVOCABLE=1'),('unselected',[execute('global','global.csv',session=1)],catalogs['stable'],''),('ordinary',refused,catalogs['fault'],'')]:
  path=w/(name+'.jsonl');path.write_text(''.join(json.dumps(row)+'\n' for row in rows));sessions.append(dict(scope='task',catalog=str(catalog),commands=str(path),environment=environment))
 plan=dict(image=str(a.image.resolve()),controller='controller',task_manager='task-manager.o',manager='manager.o',
  files={'controller':str(w/'rt/controller'),'task-manager.o':str(w/'rt/task_views.bpf.o'),'manager.o':str(w/'rt/function_entries.bpf.o'),
   'task-workload':str(w/'task-workload'),'rt_revoke_hold.ko':str(modules/'rt_revoke_hold.ko'),'launch.sh':str(fixtures/'launch.sh')},
  native='/task-workload 1 > /output/native.csv',sessions=sessions,launch_prefix=['/bin/busybox','sh','/launch.sh'],memory_mib=2048,timeout_seconds=180)
 path=w/'plan.json';path.write_text(json.dumps(plan,indent=2)+'\n')
 run_plan(['--plan',str(path),'--work',str(w/'guests'),'--out',str(out/'run'),'--guest-jobs','1'])
 if a.csv:report(out/'run',a.csv,a.bulk)
 print(json.dumps(dict(run=str(out/'run'),scope='task binding revocation; source-effect admission and compiler guards are separate')))


def report(directory,destination,bulk=None):
 """Check task revocation, concurrent native calls and actual code leases."""
 directory=Path(directory);destination=Path(destination);destination.parent.mkdir(parents=True,exist_ok=True)
 def read(path):return gzip.decompress((directory/(str(path)+'.gz')).read_bytes()).decode()
 for arm in ['native','compiled']:
  assert read(arm+'/launch.rc').strip()=='0'
  assert read(arm+'/clock-before').strip()==read(arm+'/clock-after').strip()=='tsc'
 sessions=[[json.loads(line) for line in read('compiled/session-'+str(i)+'/commands.jsonl').splitlines()] for i in range(3)]
 selected,peer,ordinary=sessions
 assert len(selected)==17 and len(peer)==1 and len(ordinary)==10
 assert all(not row['errno'] for row in selected[:-1]+peer+ordinary)
 assert selected[-1]['errno']==-125 and selected[-1]['functions'][0]['errno']==-95 and not selected[-1]['active']
 assert selected[1]['functions'][0]['stage']==selected[3]['functions'][0]['stage']=='current_image_verified'
 assert len(selected[8]['retired'])==2
 held={row['candidate']:row for row in selected[9]['programs']}
 gone={row['candidate']:row for row in selected[13]['programs']}
 assert held[1]['resident'] is False and held[1]['lookup_errno']==0
 assert all(row['resident'] is False and row['lookup_errno']==-2 for row in gone.values())
 fault=read('compiled/session-0/fault.csv').strip().split(',');fault=dict(zip(fault[::2],fault[1::2]))
 assert (int(fault['fault_result']),int(fault['errno']),int(fault['next_result']))==(-1,34,1)
 pinned=read('compiled/session-0/pinned.csv').strip().split(',');pinned=dict(zip(pinned[::2],pinned[1::2]))
 assert int(pinned['result'])==-11
 assert int(fault['begin_ns'])<int(pinned['observed_ns'])<int(fault['end_ns'])
 assert int(fault['end_ns'])-int(fault['begin_ns'])>=1500000000
 assert int(pinned['observed_ns'])-int(fault['begin_ns'])<1000000000
 assert read('compiled/session-2/refused.csv').splitlines()==['refused_result,-1,errno,95']*2
 unload=[]
 for line in read('compiled/session-0/unload.csv').splitlines():
  fields=line.split(',');unload.append(dict(zip(fields[::2],fields[1::2])))
 assert unload and int(unload[-1]['result'])==0 and all(int(row['result'])==-11 for row in unload[:-1])
 prices={};intervals={};calls={}
 for label,path,expected in [('native_separate','native/native.csv',1),('native_before','compiled/session-0/native-before.csv',1),('changed','compiled/session-0/stable.csv',2),('native_during','compiled/session-0/native-during.csv',1),('native_after','compiled/session-0/native-after.csv',1),('unselected_peer','compiled/session-1/global.csv',1),('ordinary_callback','compiled/session-2/callback.csv',2)]:
  rows=[list(map(int,row)) for row in csv.reader(io.StringIO(read(path)))];assert rows and all(row[0]==expected and row[2]>0 and row[4]>=row[3] for row in rows)
  prices[label]=[(row[4]-row[3])/row[2] for row in rows];calls[label]=sum(row[2] for row in rows);intervals[label]=(min(row[3] for row in rows),max(row[4] for row in rows))
 assert intervals['unselected_peer'][0]<int(fault['end_ns']) and intervals['unselected_peer'][1]>int(fault['begin_ns'])
 assert intervals['unselected_peer'][0]<intervals['changed'][1] and intervals['unselected_peer'][1]>intervals['changed'][0]
 rows=[]
 def add(metric,value,unit,scope):rows.append([metric,value,unit,scope])
 add('canonical_image_functions',20965,'functions','fixed denominator; whole-image relinkability remains unmeasured')
 add('whole_image_relinkable','','functions','unchanged code remains trusted native; no whole-image execution claim')
 add('revocable_Linux_entries',1,'functions','one actual syscall entry; directly verified diagnostic replacement')
 add('stock_verified_replacement_versions',3,'versions','constant-return body; explicit revocation body; synchronous callback body')
 add('compiler_inserted_guard_versions',0,'versions','fault operation called explicitly in this diagnostic; compiler integration pending')
 add('source_effect_admission',0,'guarantees','shared U effects tool owns analysis; not a full changed-code admission here')
 add('selected_revocable_calls',calls['changed']+1,'calls','successful changed calls plus one fault; no invocation policy on success')
 add('unselected_native_calls',calls['unselected_peer'],'calls','separate RT process overlaps changed execution and fault interval')
 add('benchmark_calls',sum(calls.values()),'calls','all actual batch calls; excludes four fault/refusal calls')
 add('automatic_task_revocations',1,'operations','unprivileged child returns ERANGE; next syscall uses native original without a control request')
 add('ordinary_view_revocation_refusals',2,'operations','EOPNOTSUPP propagated by diagnostic body; binding stays selected')
 add('callback_graph_refusals',1,'batches','complete revocable selection refuses before publication; ordinary callback binding executes')
 add('retired_program_ids',len(gone),'programs','controller FDs close while faulted child retains a frame; IDs disappear after return and grace/stack audit')
 add('post_join_lifetime_polls',selected[13]['lifetime_polls'],'polls','bounded cold read; no forced reference drop')
 add('held_module_probe_after_begin',int(pinned['observed_ns'])-int(fault['begin_ns']),'ns','probe during the native helper uninterruptible 1500ms hold')
 add('held_module_unload_errno',pinned['result'],'errno','real EWOULDBLOCK within faulted invocation after controller retirement')
 add('module_unload_attempts',len(unload),'attempts','all attempts retained; final ordinary delete_module succeeds')
 add('shared_write_undo',0,'guarantees','binding revocation does not undo shared writes already performed')
 for label,values in prices.items():
  add('call_median_'+label,statistics.median(values),'ns/call','median of batch syscall+loop means; no per-call observer')
  add('call_batches_'+label,len(values),'batches','actual retained batch timings')
 if bulk:
  from runtime.native.native_report import generations_report
  extract=Path(destination).with_name('.bulk-extract.csv');generations_report(bulk,extract)
  for row in csv.DictReader(extract.open()):add('native_regression_'+row['metric'],row['value'],row['unit'],'separate native-comparison fixture: '+row['scope'])
  extract.unlink()
 Path(destination).parent.mkdir(parents=True,exist_ok=True)
 with Path(destination).open('w') as stream:
  writer=csv.writer(stream,lineterminator='\n');writer.writerow(['metric','value','unit','scope']);writer.writerows(rows)
 print(json.dumps(dict(benchmark_calls=sum(calls.values()),private_calls=calls['changed']+1,native_peer_calls=calls['unselected_peer'],median_ns={name:statistics.median(values) for name,values in prices.items()})))


if __name__=='__main__':main()

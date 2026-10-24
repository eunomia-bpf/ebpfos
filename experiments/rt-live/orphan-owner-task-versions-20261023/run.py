#!/usr/bin/env python3
"""Retain an inherited component version in an orphan outside the parent process group."""
import argparse,gzip,json,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--phase',choices=['frozen-retire','frozen-keep','write-only-retire','write-only-keep'],default='frozen-retire');a=p.parse_args();w=a.work.resolve();r=a.out.resolve();here=Path(__file__).resolve().parent

def value(path):return json.loads(gzip.decompress(Path(path).read_bytes()))
def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-600:],q.stderr[-900:],flush=True);q.check_returncode()
base=value('results/rt-directory-position-state-batch-process-20261022-01/matched/plan.json.gz');build=value('results/rt-directory-position-state-batch-process-20261022-01/controller-build-command.json.gz')['argv']
run(a.phase+'-build',['clang-18','-O2','-g','-Wall','-Wextra','-static','-pthread',*[v for v in build if v.startswith('-I')],here/'directory.c',Path('.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve(),'-lelf','-lz','-lzstd','-o',w/'directory'])
names=['__x64_sys_getgroups','__x64_sys_umask','__x64_sys_personality'];fresh=['__x64_sys_getgid','__x64_sys_getegid','__x64_sys_getuid','__x64_sys_geteuid','__x64_sys_getresuid','__x64_sys_getresgid','__x64_sys_getcpu','__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min'];width=len(fresh);versions=value('results/rt-group-query-common-compiler-20261022-01/functions.json.gz');peers=[v for v in value('results/rt-directory-position-state-batch-process-20261022-01/functions.json.gz')if v['function']in names[1:]];assert len(peers)==2
catalogs={}
for label in ['three','four']:
 path=w/(label+'-catalog.json');path.write_text(json.dumps([versions[label],*peers]));catalogs[label]=path
files={n:base['files'][n]for n in ['controller','manager.o','task-manager.o','observer.o']};files.update(directory=str(w/'directory'),controller=str(w/'controller'));objects=[]
for item in value(r/'functions.json.gz'):
 assert item['function']in fresh and item['status']=='emitted';item=dict(item)
 for field in ['object','fields']:
  key=item['function']+'-'+field;files[key]=item[field];item[field]='/'+key
 objects.append(item)
assert len(objects)==width
path=w/'output-catalog.json';path.write_text(json.dumps(objects));files['output-catalog.json']=str(path)
blocked=[v for v in value('results/rt-process-identity-batch-process-20261023-01/refused-process-identity-functions.json.gz')if v['function']=='__x64_sys_getpid'];assert len(blocked)==1 and blocked[0]['status']=='native'
(r/'offered-getpid.json.gz').write_bytes(gzip.compress(json.dumps(blocked).encode()));path=w/'mixed-catalog.json';path.write_text(json.dumps([*objects,*blocked]));files['mixed-catalog.json']=str(path)
for key,functions in [('sample.json',names),('output-sample.json',fresh)]:
 path=w/key;path.write_text(json.dumps([dict(function=n,slot=i,result_bits=64,scalar_differential=False)for i,n in enumerate(functions)]));files[key]=str(path)
inner=[];retire=a.phase.endswith('-retire');mode=a.phase.rsplit('-',1)[0];other='write-only'if mode=='frozen'else'frozen';labels=['first','replaced','restored','readmitted','accepted','gid-removed']
def add(case,**command):inner.append(dict(case=case,**command))
def hold_pause(label):
 add('pause-'+label,op='exec',argv=['/directory','--survivor-hold','pause',label],stdout='/output/survivor-pause-'+label+'.csv')
 add('blocked-'+label+'-before',op='status',lifetimes=True,counts=True)
 add('blocked-'+label+'-job',op='job_status')
def hold_resume(label):
 add('check-'+label,op='exec',argv=['/directory','--survivor-hold','check',label],stdout='/output/survivor-check-'+label+'.csv')
 add('blocked-'+label+'-after',op='status',lifetimes=True,counts=label!='ownership'or not retire,**(dict(lifetime_wait_ms=5000,lifetime_candidates=[*range(width),*range(2*width,3*width)])if label=='ownership'else{}))
 add('resume-'+label,op='exec',argv=['/directory','--survivor-hold','resume',label],stdout='/output/survivor-resume-'+label+'.csv')
def stage(number,label):return dict(op='exec',argv=['/directory','--stage',str(number),label],stdout='/output/stage-'+label+'.csv')
def callers(number):
 label=labels[number-1];inner.append(dict(stage(number,label),case='stage'+str(number)))
 for g in range(2):add('probe-'+label+'-'+str(g),op='exec',argv=['/directory','--thread-exec',str(g),label],stdout='/output/probe-'+label+'-'+str(g)+'.csv')
def retire_candidates(case,offset,functions=fresh,**options):add(case,op='retire',functions=functions,candidates={n:offset+fresh.index(n)for n in functions},**options)
add('initial',op='status',lifetimes=True)
add('first',op='link',functions=fresh[:2],require_all=True);callers(1)
add('accept-base',op='commit');add('accepted-base',op='status',lifetimes=True)
add('partial-refused',op='link',functions=[*fresh[2:],'__x64_sys_getpid'],catalog='/mixed-catalog.json',require_all=True,expect_errno=-125)
add('after-partial',op='status',lifetimes=True)
for g in range(2):add('probe-refused-growth-'+str(g),op='exec',argv=['/directory','--thread-exec',str(g),'refused-growth'],stdout='/output/probe-refused-growth-'+str(g)+'.csv')
add('grow',op='link',functions=fresh[2:],candidates={n:2+i for i,n in enumerate(fresh[2:])},require_all=True)
add('after-reuse',op='status',lifetimes=True)
for g in range(2):add('probe-extended-'+str(g),op='exec',argv=['/directory','--thread-exec',str(g),'extended'],stdout='/output/probe-extended-'+str(g)+'.csv')
add('accept-growth',op='commit');add('accepted-growth',op='status',lifetimes=True)
add('replace',op='link',functions=fresh,catalog='/output-catalog.json',require_all=True);callers(2)
add('survivor-start',op='spawn',argv=['/directory','--survivor'],ready=True,stdout='/output/survivor.csv')
add('before-rollback',op='status',lifetimes=True)
add('protected',op='retire',functions=fresh,candidates={n:i for i,n in enumerate(fresh)},expect_errno=-125)
add('invalid-accept',op='commit',lifetimes=True,expect_errno=-22)
add('failed-exec',op='exec',argv=['/directory','--thread-exec-fail','0','auto-failed'],stdout='/output/probe-auto-failed-0.csv',rollback_on_failure=True,selection_transport=mode,expect_errno=-10,expect_failure_rollback_errno=-1,expect_recovery_pending=True)
add('pending',op='status',lifetimes=True,counts=True,expect_recovery_pending=True)
add('survivor-pending',op='job_status')
add('blocked-exec',op='exec',argv=['/directory','--check-failure-effect'],stdout='/output/blocked-effect.csv',expect_errno=-130,expect_recovery_pending=True)
add('blocked-commit',op='commit',expect_errno=-130,expect_recovery_pending=True)
add('blocked-link',op='link',functions=fresh,catalog='/output-catalog.json',require_all=True,expect_errno=-130,expect_recovery_pending=True)
add('blocked-unlink',op='unlink',functions=fresh,require_all=True,expect_errno=-130,expect_recovery_pending=True)
add('blocked-retire',op='retire',functions=fresh,expect_errno=-130,expect_recovery_pending=True)
add('retry-other',op='rollback',selection_transport=other,expect_errno=-1,expect_recovery_pending=True)
add('survivor-still-pending',op='job_status')
add('still-pending',op='status',lifetimes=True,counts=True,expect_recovery_pending=True)
add('recover-barrier',op='rollback')
add('recovered',op='status',lifetimes=True)
add('probe-barrier',op='exec',argv=['/directory','--thread-exec','1','barrier-recovered'],stdout='/output/probe-barrier-recovered-1.csv')
add('undo-after-recovery',op='rollback')
add('effect-after-rollback',op='exec',argv=['/directory','--check-failure-effect'],stdout='/output/effect-after-rollback.csv')
add('restored',op='status',lifetimes=True);callers(3)
add('no-older-undo',op='rollback',expect_errno=-2)
if retire:
 add('retire-rolled-back',op='retire',functions=fresh,candidates={n:width+i for i,n in enumerate(fresh)},keep_observer=True)
 add('stale',op='link',functions=fresh,candidates={n:width+i for i,n in enumerate(fresh)},require_all=True,expect_errno=-125)
add('survivor-after-loader',op='exec',argv=['/directory','--survivor-progress','after-loader'],stdout='/output/survivor-after-loader.csv')
add('survivor-owned',op='status',lifetimes=True)
add('after-rollback-retirement',op='status',lifetimes=True,counts=True)
hold_pause('publication')
add('readmit',op='link',functions=fresh,catalog='/output-catalog.json',require_all=True);callers(4)
add('accept-new',op='commit');add('accepted-new',op='status',lifetimes=True)
if retire:retire_candidates('retire-old-base',0)
callers(5)
hold_resume('publication')
add('survivor-after-new',op='exec',argv=['/directory','--survivor-progress','after-new'],stdout='/output/survivor-after-new.csv')
add('coexisting',op='status',lifetimes=True,counts=True)
add('remove-gid',op='unlink',functions=fresh[:1],require_all=True);add('accept-without-gid',op='commit')
if retire:retire_candidates('retire-gid',2*width,fresh[:1],keep_observer=True)
add('without-gid',op='status',lifetimes=True,lifetime_wait_ms=5000,lifetime_candidates=list(range(width)));callers(6)
hold_pause('unlink')
add('unlink-remaining',op='unlink',functions=fresh[1:],require_all=True);add('accept-native',op='commit')
if retire:
 retire_candidates('retire-final',2*width,fresh[1:],keep_observer=True)
add('controller-empty',op='status',lifetimes=True,counts=True,lifetime_wait_ms=5000,lifetime_candidates=list(range(width)))
hold_resume('unlink')
for g in range(2):add('probe-default-unlinked-'+str(g),op='exec',argv=['/directory','--thread-exec',str(g),'default-unlinked'],stdout='/output/probe-default-unlinked-'+str(g)+'.csv')
add('fork-before-detach',op='exec',argv=['/directory','--survivor-fork','before-detach'],stdout='/output/fork-before-detach-summary.csv')
add('survivor-after-unlink',op='exec',argv=['/directory','--survivor-progress','after-unlink'],stdout='/output/survivor-after-unlink.csv')
add('native-only',op='status',lifetimes=True,counts=True)
hold_pause('ownership')
if retire:add('detach-survivor',op='retire',functions=fresh,candidates={n:width+i for i,n in enumerate(fresh)})
if retire:
 retire_candidates('detach-newest',2*width)
 retire_candidates('again',width)
hold_resume('ownership')
add('survivor-after-observer',op='exec',argv=['/directory','--survivor-progress','after-observer'],stdout='/output/survivor-after-observer.csv')
add('after-all-observers',op='status',lifetimes=True,lifetime_wait_ms=5000,lifetime_candidates=[*range(width),*range(2*width,3*width)])
add('probe-default-detached-1',op='exec',argv=['/directory','--thread-exec','1','default-detached'],stdout='/output/probe-default-detached-1.csv')
add('fork-after-detach',op='exec',argv=['/directory','--survivor-fork','after-detach'],stdout='/output/fork-after-detach-summary.csv')
add('after-descendant',op='status',lifetimes=True)
hold_pause('termination')
add('check-termination',op='exec',argv=['/directory','--survivor-hold','check','termination'],stdout='/output/survivor-check-termination.csv')
add('blocked-termination-after',op='status',lifetimes=True,counts=not retire)
add('survivor-before-stop',op='job_status')
add('orphan-before-kill',op='exec',argv=['/directory','--orphan-check','before-kill'],stdout='/output/orphan-before-kill-summary.csv')
add('survivor-kill',op='exec',argv=['/directory','--survivor-kill'],stdout='/output/survivor-kill.csv')
add('orphan-after-kill',op='exec',argv=['/directory','--orphan-check','after-kill'],stdout='/output/orphan-after-kill-summary.csv')
add('orphan-owned',op='status',lifetimes=True,counts=not retire)
add('orphan-release',op='exec',argv=['/directory','--orphan-release'],stdout='/output/orphan-release.csv')
add('survivor-joined',op='join',expect_errno=-10)
add('orphan-finish',op='exec',argv=['/directory','--orphan-finish'],stdout='/output/orphan-finish.csv')
add('effect-after-retirement',op='exec',argv=['/directory','--check-failure-effect'],stdout='/output/effect-after-retirement.csv')
add('final',op='status',lifetimes=True,lifetime_wait_ms=5000)
path=w/'output-commands.jsonl';path.write_text(''.join(json.dumps(v)+'\n'for v in inner));files['output-commands.jsonl']=str(path)
commands=[dict(op='status',lifetimes=True),dict(op='link',functions=names,require_all=True),dict(op='link',functions=names,catalog=str(catalogs['four']),require_all=True),dict(op='spawn',argv=['/directory','--serve'],inherit_views=[1,2],ready=True,stdout='/output/server.csv'),dict(op='exec',argv=['/bin/busybox','mkdir','-p','/output/objects'],stdout='/output/object-directory.txt'),dict(op='exec',argv=['/bin/busybox','env','RT_LINK_COUNT_PLAN=/output-sample.json','RT_LINK_COUNT_OBJECT=/observer.o','/controller','/output-catalog.json','/task-manager.o','commands','/output-commands.jsonl','/output/objects','task'],stdout='/output/object-session.jsonl'),dict(op='job_status'),dict(op='unlink',functions=names,require_all=True),dict(op='commit'),dict(op='retire',functions=names),dict(op='status',lifetimes=True),stage(7,'task-retired'),dict(op='exec',argv=['/directory','--stop'],native_stdout='stopped.csv',stdout='/output/stopped.csv'),dict(op='join'),dict(op='status',lifetimes=True,lifetime_wait_ms=5000)]
commands[11]['native_stdout']='stage-task-retired.csv';path=w/'commands.jsonl';path.write_text(''.join(json.dumps(v)+'\n'for v in commands))
native='/directory --serve > /output/server.csv &\nworker=$!\nwhile [ ! -e /output/directory-ready ]; do\n kill -0 "$worker" || exit 1\n /bin/busybox sleep 0.01\ndone\n'
def native_hold(action,label):return '/directory --survivor-hold '+action+' '+label+' > /output/survivor-'+action+'-'+label+'.csv || exit 1\n'
for i,label in enumerate(labels,1):
 if i==3:native+='/directory --survivor > /output/survivor.csv &\nsurvivor=$!\nwhile [ ! -s /output/survivor-ready ]; do\n kill -0 "$survivor" || exit 1\n /bin/busybox sleep 0.01\ndone\n'
 if i==3:native+='failed_status=0\n/directory --thread-exec-fail 0 auto-failed > /output/probe-auto-failed-0.csv || failed_status=$?\n[ "$failed_status" = 7 ] || exit 1\n/directory --thread-exec 1 barrier-recovered > /output/probe-barrier-recovered-1.csv || exit 1\n/directory --check-failure-effect > /output/effect-after-rollback.csv || exit 1\n'
 if i==4:native+='/directory --survivor-progress after-loader > /output/survivor-after-loader.csv || exit 1\n'+native_hold('pause','publication')
 native+='/directory --stage '+str(i)+' '+label+' > /output/stage-'+label+'.csv || exit 1\n'
 for g in range(2):native+='/directory --thread-exec '+str(g)+' '+label+' > /output/probe-'+label+'-'+str(g)+'.csv || exit 1\n'
 if i==1:
  for g in range(2):native+='/directory --thread-exec '+str(g)+' refused-growth > /output/probe-refused-growth-'+str(g)+'.csv || exit 1\n'
  for g in range(2):native+='/directory --thread-exec '+str(g)+' extended > /output/probe-extended-'+str(g)+'.csv || exit 1\n'
 if i==5:native+=native_hold('check','publication')+native_hold('resume','publication')+'/directory --survivor-progress after-new > /output/survivor-after-new.csv || exit 1\n'
native+=native_hold('pause','unlink')+native_hold('check','unlink')+native_hold('resume','unlink')
native+='/directory --thread-exec 0 default-unlinked > /output/probe-default-unlinked-0.csv || exit 1\n/directory --thread-exec 1 default-unlinked > /output/probe-default-unlinked-1.csv || exit 1\n/directory --survivor-fork before-detach > /output/fork-before-detach-summary.csv || exit 1\n/directory --survivor-progress after-unlink > /output/survivor-after-unlink.csv || exit 1\n'+native_hold('pause','ownership')+native_hold('check','ownership')+native_hold('resume','ownership')+'/directory --survivor-progress after-observer > /output/survivor-after-observer.csv || exit 1\n/directory --thread-exec 1 default-detached > /output/probe-default-detached-1.csv || exit 1\n/directory --survivor-fork after-detach > /output/fork-after-detach-summary.csv || exit 1\n'+native_hold('pause','termination')+native_hold('check','termination')+'/directory --orphan-check before-kill > /output/orphan-before-kill-summary.csv || exit 1\n/directory --survivor-kill > /output/survivor-kill.csv || exit 1\n/directory --orphan-check after-kill > /output/orphan-after-kill-summary.csv || exit 1\n/directory --orphan-release > /output/orphan-release.csv || exit 1\nkilled_status=0\nwait "$survivor" || killed_status=$?\n[ "$killed_status" = 137 ] || exit 1\n/bin/busybox printf "shell_status,errors\\n%s,0\\n" "$killed_status" > /output/survivor-wait.csv\n/directory --orphan-finish > /output/orphan-finish.csv || exit 1\n/directory --check-failure-effect > /output/effect-after-retirement.csv || exit 1\n/directory --stage 7 task-retired > /output/stage-task-retired.csv || exit 1\n/directory --stop > /output/stopped.csv || exit 1\nwait "$worker" || exit 1\n'
compare=[dict(native=n+'.csv',compiled=n+'.csv')for n in ['server','stopped','survivor','survivor-after-loader','survivor-after-new','survivor-after-unlink','survivor-after-observer','survivor-kill','probe-auto-failed-0','probe-barrier-recovered-1','effect-after-rollback','effect-after-retirement','probe-default-unlinked-0','probe-default-unlinked-1','probe-default-detached-1','fork-before-detach-summary','fork-after-detach-summary','probe-inherited-before-detach-1','probe-inherited-after-detach-1','probe-extended-0','probe-extended-1','probe-refused-growth-0','probe-refused-growth-1',*['stage-'+v for v in labels+['task-retired']],*[f'fs-{s}-{g}'for s in range(1,8)for g in range(2)],*[f'probe-{label}-{g}'for label in labels for g in range(2)]]]
compare += [dict(native='survivor-'+action+'-'+label+'.csv',compiled='survivor-'+action+'-'+label+'.csv')for label in ['publication','unlink','ownership']for action in ['pause','check','resume']]
compare += [dict(native='survivor-'+action+'-termination.csv',compiled='survivor-'+action+'-termination.csv')for action in ['pause','check']]
compare += [dict(native=n+'.csv',compiled=n+'.csv')for n in ['orphan-before-kill-summary','orphan-after-kill-summary','orphan-release','orphan-finish','orphan-queries']]
plan=dict(image=base['image'],controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,nested_sessions=[dict(scope='task',commands='output-commands.jsonl',results='object-session.jsonl')],sessions=[dict(scope='task',catalog=str(catalogs['three']),commands=str(path),environment='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o')],native=native,compare=compare,timeout_seconds=300)
path=w/(a.phase+'-task-plan.json');path.write_text(json.dumps(plan));run(a.phase,['python3','tools/rt.py','run','--plan',path,'--work',w/(a.phase+'-task-guests'),'--out',r/a.phase,'--guest-jobs','1'])

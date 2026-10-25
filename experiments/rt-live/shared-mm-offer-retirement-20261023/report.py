#!/usr/bin/env python3
"""Check distinct process versions and credentials while memory and descriptors are shared."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-shared-mm-offer-retirement-20261023-01'));p.add_argument('--out',type=Path,default=here/'results.csv');p.add_argument('--runs',default='frozen-retire,frozen-keep,write-only-retire,write-only-keep');a=p.parse_args();r=a.raw;runs=a.runs.split(',');assert runs and set(runs)<={'frozen-retire','frozen-keep','write-only-retire','write-only-keep'}
columns=['kind','run','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(path):return json.loads(gzip.decompress(Path(path).read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(Path(path).read_bytes()).decode().splitlines()))
def replies(path):return [json.loads(v)for v in gzip.decompress(Path(path).read_bytes()).splitlines()]
added={'__x64_sys_getgid','__x64_sys_getegid','__x64_sys_getuid','__x64_sys_geteuid','__x64_sys_getresuid','__x64_sys_getresgid','__x64_sys_getcpu','__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min'};tasks={'__x64_sys_getgroups','__x64_sys_umask','__x64_sys_personality'}
assert value(r/'pipeline/summary.json.gz')==dict(selected=9,compiled=9,admitted=9)
assert len(list((r/'pipeline/verify/kvm').glob('*.serial.gz')))==1
for item in value(r/'pipeline/verified.json.gz'):
 verdict=item['verdict'];assert item['function']in added and item['ready']and item['component_closure']and verdict['rc']==0 and verdict['global_root_verified']and verdict['stock_verifier_attempted']and verdict['own_body_verdict']=='admitted'
 instructions=re.findall(r'processed (\d+) insns \(limit 1000000\)',verdict['verifier_log']);assert instructions
 add(kind='fresh original source',function=item['function'],metric='processed_instructions',value=instructions[-1],detail='unchanged source scheduler, CPU and credential queries; independently admitted and then checked again in the actual sleepable task publication context')
add(kind='compiler identity',metric='version',value=gzip.decompress((r/'compiler-identity.txt.gz').read_bytes()).decode().splitlines()[0])
checks=background=credential_sets=credential_reads=output_calls=output_faults=probe_checks=probe_calls=probe_faults=target_calls=survivor_calls=survivor_rounds=survivor_checks=pending_calls=coexisting_calls=unlinked_calls=0;remaining={};sampled={};labels=['first','replaced','restored','readmitted','accepted','gid-removed','task-retired'];fresh=['__x64_sys_getgid','__x64_sys_getegid','__x64_sys_getuid','__x64_sys_geteuid','__x64_sys_getresuid','__x64_sys_getresgid','__x64_sys_getcpu','__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min'];width=len(fresh)
def expected_calls(function):return 591 if function==fresh[7]else 585 if function==fresh[8]else 520 if function==fresh[6]else 1171 if function in fresh[4:6]else 130+int(function in [fresh[1],fresh[3]])
shared_graph_calls=0
peer_clone_calls=peer_clone_cpu_calls=peer_clone_scheduler_calls=0
filesystem_transitions=0
exec_closed=exec_retained=0;refusal_observed=0;exec_observed=0;thread_overlap=0;thread_min_overlap=32;thread_zero_overlap=0
for run in runs:
 raw=r/run;plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==68 and len(plan['nested_sessions'])==1 and plan['nested_sessions'][0]['scope']=='task'and value(raw/'nested-0-transactions.json.gz')['active']=={}
 requests=replies(raw/'nested-0-requests.jsonl.gz');responses=replies(raw/'compiled/object-session.jsonl.gz');assert len(requests)==len(responses);cases={q['case']:v for q,v in zip(requests,responses)};assert len(cases)==len(requests)
 def binding(reply):return {v['function']:v['candidate']for v in reply['bindings']}
 def pair(offset):return {n:offset+i for i,n in enumerate(fresh)}
 assert binding(cases['first'])==binding(cases['accepted-base'])=={n:i for i,n in enumerate(fresh[:2])}and cases['accepted-base']['history_depth']==0
 refused=cases['partial-refused'];before=cases['accepted-base'];after=cases['after-partial'];assert refused['errno']==-125 and refused['bindings']==before['bindings']==after['bindings']and refused['history_depth']==after['history_depth']==0
 outcomes={v['function']:v for v in refused['functions']};assert set(outcomes)==set(fresh[2:])|{'__x64_sys_getpid','__x64_sys_setfsuid','__x64_sys_setfsgid'}
 for i,n in enumerate(fresh[2:]):assert outcomes[n]['errno']==-125 and outcomes[n]['reason']=='component_incomplete'and outcomes[n]['stage']=='current_image_verified'and outcomes[n]['candidate']==i+2 and not outcomes[n]['applied']
 blocked=outcomes['__x64_sys_getpid'];offered=value(r/'offered-getpid.json.gz');assert len(offered)==1 and offered[0]['status']=='native'and blocked['errno']==-2 and blocked['reason']=='not_verified_current_image'and blocked['stage']=='catalog'and not blocked['applied']and blocked['preparation_reason']==offered[0]['reason']and blocked['preparation_stage']==offered[0]['stage']and '__task_pid_nr_ns'in blocked['preparation_reason']
 for offered in value(Path('results/rt-credential-intake-batches-20261023-01/intake/prepared.json.gz')):
  blocked_intake=outcomes[offered['function']];assert offered['status']=='native'and blocked_intake['errno']==-2 and blocked_intake['reason']=='not_verified_current_image'and blocked_intake['stage']=='catalog'and not blocked_intake['applied']and blocked_intake['preparation_reason']==offered['reason']and blocked_intake['preparation_stage']==offered['stage']and 'prepare_creds'in offered['reason']
  add(kind='unadmitted credential offer',run=run,function=offered['function'],metric='framework_errno',value=-2,detail='catalog refusal before publication; libbpf unresolved prepare_creds; accepted GID bindings and prepared verified IDs preserved; no verifier or execution credit')
 assert len(after['programs'])==width and before['programs']==after['programs'][:2]and all(v['resident']and v['lookup_errno']==0 for v in after['programs'])and after['programs']==cases['after-reuse']['programs']
 add(kind='partial batch refusal',run=run,metric='prepared_candidates_not_published',value=width-2,detail='seven UID/output/CPU/scheduler bodies actually admit before unadmitted getpid and filesystem UID/GID setters refuse the whole offer; accepted GID bindings/history remain unchanged; later resident selection reuses all seven exact program IDs, with no reload or version increment; blocked preparation='+blocked['preparation_reason'])
 assert binding(cases['grow'])==pair(0)and cases['grow']['history_depth']==1 and len(cases['grow']['functions'])==width-2 and all(v['applied']and v['stage']=='resident'for v in cases['grow']['functions'])
 assert binding(cases['accept-growth'])==binding(cases['accepted-growth'])==pair(0)and cases['accepted-growth']['history_depth']==0
 for n in fresh[:2]:assert next(v for v in cases['accepted-base']['bindings']if v['function']==n)==next(v for v in cases['accepted-growth']['bindings']if v['function']==n)
 add(kind='new task exports',run=run,metric='exports_added_without_rebinding_GID',value=width-2,detail='fresh UID/output/CPU/scheduler functions checked by the actual entry loader during the refused mixed batch, then explicitly selected as resident candidates; original GID candidate/program/type/version bindings remain identical; all nine accepted together before replacement')
 for case,offset in [('replace',width),('readmit',2*width)]:
  reply=cases[case];assert binding(reply)==pair(offset)and reply['history_depth']==1 and len(reply['functions'])==width and all(v['applied']and v['stage']=='current_image_verified'for v in reply['functions'])
 assert cases['protected']['errno']==-125 and not cases['protected']['retired']and binding(cases['protected'])==pair(width)and all(v['errno']==-16 for v in cases['protected']['functions'])
 assert cases['invalid-accept']['errno']==-22 and cases['invalid-accept']['history_depth']==1 and cases['invalid-accept']['bindings']==cases['before-rollback']['bindings']
 failed=cases['failed-exec'];undo=failed['failure_rollback'];assert failed['errno']==-10 and failed['wait_status']==7<<8 and failed['children_drained']and undo['errno']==-1 and undo['history_depth']==1 and undo['recovery_pending']and not undo['selection_known']and binding(undo)==pair(width)
 for case in ['pending','still-pending']:
  reply=cases[case];assert reply['errno']==0 and reply['recovery_pending']and not reply['selection_known']and reply['history_depth']==1 and binding(reply)==pair(width)and len(reply['programs'])==2*width and all(v['resident']and v['lookup_errno']==0 for v in reply['programs'])
 for case in ['blocked-exec','blocked-commit','blocked-link','blocked-unlink','blocked-retire']:
  reply=cases[case];assert reply['errno']==-130 and reply['recovery_pending']and not reply['selection_known']
  if case!='blocked-exec':assert binding(reply)==pair(width)and reply['history_depth']==1
 assert 'pid'not in cases['blocked-exec']and not(raw/'compiled/blocked-effect.csv.gz').exists()
 survivor=cases['survivor-start'];assert survivor['ready']and survivor['errno']==0
 for case in ['survivor-pending','survivor-still-pending','survivor-before-stop']:assert cases[case]['running']and cases[case]['pid']==survivor['pid']
 def totals(reply):return {v['function']:v['calls']for v in reply['counts']if v['version']==2}
 first_counts=totals(cases['pending']);later_counts=totals(cases['still-pending']);assert set(first_counts)==set(later_counts)==added and all(later_counts[n]>first_counts[n]for n in added)
 for n in added:
  pending_calls+=later_counts[n]-first_counts[n]
  add(kind='selected version during pending recovery',run=run,function=n,version=2,metric='observed_call_delta',value=later_counts[n]-first_counts[n],detail='aggregate version2 calls between sequential pending status reads; failed synchronous subtree already drained and new exec refused; exact background PID totals checked separately; not an atomic snapshot or a quiescence detector')
 joined=cases['survivor-joined'];assert joined['errno']==-10 and joined['children_drained']and joined['wait_status']==9 and joined['pid']==survivor['pid']
 add(kind='killed worker drain',run=run,arm='compiled',metric='framework_wait_status',value=joined['wait_status'],detail='errno=-10 reports signal termination; children_drained=true; completed snapshot is not successful worker exit')
 owned=cases['survivor-owned'];held=[v for v in owned['programs']if v['candidate']in range(width,2*width)];assert len(held)==width and all(v['lookup_errno']==0 for v in held)
 if run.endswith('-retire'):
  assert all(not v['resident']for v in held)and cases['retire-rolled-back']['detached_observers']==0
  detached=cases['detach-survivor'];assert not detached['retired']and detached['detached_observers']==width
 else:assert all(v['resident']for v in held)
 for label in ['publication','unlink','ownership']:
  assert cases['blocked-'+label+'-job']['running']and cases['blocked-'+label+'-job']['pid']==survivor['pid']
  before=cases['blocked-'+label+'-before'];after=cases['blocked-'+label+'-after'];begin={v['candidate']:v for v in before['programs']if width<=v['candidate']<2*width};end={v['candidate']:v for v in after['programs']if width<=v['candidate']<2*width};assert begin==end and set(begin)==set(range(width,2*width))and all(v['lookup_errno']==0 and v['resident']==run.endswith('-keep')and v['version']==2 for v in end.values())
  observed=label!='ownership'or run.endswith('-keep')
  if observed:assert totals(before)==totals(after)and set(totals(after))==added
  if label=='ownership':
   assert not after['bindings']and after['history_depth']==0
   if run.endswith('-retire'):assert all(not v['resident']for v in after['programs'])and all(v['lookup_errno']==-2 for v in after['programs']if not width<=v['candidate']<2*width)
  for entry in end.values():add(kind='blocked task ownership',run=run,function=entry['function'],version=2,metric=label+'_program_id',value=entry['program_id'],detail='same ID before/after control window; blocked worker checked separately; loader handle '+('retained'if entry['resident']else'released')+'; '+('version2 counter delta0 with observers attached'if observed else'observers released and bindings empty; counter delta unavailable; no new execution credit')+'; blocked tasks still own code; no quiescence or reclamation permission')
 before=cases['blocked-termination-before'];after=cases['blocked-termination-after'];assert cases['blocked-termination-job']['running']and cases['blocked-termination-job']['pid']==survivor['pid']
 held_before={v['candidate']:v for v in before['programs']if width<=v['candidate']<2*width};held_after={v['candidate']:v for v in after['programs']if width<=v['candidate']<2*width};assert held_before==held_after and len(held_after)==width and all(v['lookup_errno']==0 and v['resident']==run.endswith('-keep')for v in held_after.values())and not before['bindings']and not after['bindings']and after['history_depth']==0
 if run.endswith('-keep'):assert totals(before)==totals(after)and set(totals(after))==added
 else:assert all(not v['resident']for v in after['programs'])and all(v['lookup_errno']==-2 for v in after['programs']if not width<=v['candidate']<2*width)
 for v in held_after.values():add(kind='blocked owner before kill',run=run,function=v['function'],version=2,metric='program_id',value=v['program_id'],detail='same ID across blocked read checks; bindings empty; '+('loader and observer handles retained, counter delta0'if run.endswith('-keep')else'loader and observer handles released; no execution credit')+'; final lookup checked after signal9 and complete drain')
 for case in ['after-rollback-retirement','coexisting','controller-empty','native-only','after-all-observers','after-descendant']:
  held=[v for v in cases[case]['programs']if v['candidate']in range(width,2*width)];assert len(held)==width and all(v['lookup_errno']==0 and v['resident']==run.endswith('-keep')for v in held)
 assert binding(cases['coexisting'])==pair(2*width)and cases['coexisting']['history_depth']==0
 for case in ['controller-empty','native-only','after-all-observers','after-descendant']:assert not cases[case]['bindings']and cases[case]['history_depth']==0
 for before,after,metric in [('after-rollback-retirement','coexisting','calls_across_version3_publication'),('controller-empty','native-only','calls_after_controller_unlink')]:
  begin=totals(cases[before]);end=totals(cases[after]);assert set(begin)==set(end)==added and all(end[n]>begin[n]for n in added)
  for n in added:
   delta=end[n]-begin[n]
   if after=='coexisting':coexisting_calls+=delta
   else:unlinked_calls+=delta
   add(kind='retained process version',run=run,function=n,version=2,metric=metric,value=delta,detail='actual observer delta while existing immutable task view remains selected; fresh version3 callers checked separately; after unlink controller bindings/history are empty and the delta includes the inherited fork/exec child; sequential counts, not quiescence')
 retry=cases['retry-other'];assert retry['errno']==-1 and retry['recovery_pending']and not retry['selection_known']and retry['history_depth']==1 and binding(retry)==pair(width)
 recovered=cases['recover-barrier'];assert recovered['errno']==0 and recovered['recovered_pending']and recovered['selection_known']and not recovered['recovery_pending']and recovered['history_depth']==1 and binding(recovered)==pair(width)and cases['recovered']['bindings']==recovered['bindings']
 undo=cases['undo-after-recovery'];assert undo['errno']==0 and not undo['recovered_pending']and undo['history_depth']==0 and undo['bindings']==cases['accepted-growth']['bindings']==cases['restored']['bindings']
 modes=[]
 for path in(raw/'compiled/objects').glob('*.transport.csv.gz'):
  rows_read=table(path);assert len(rows_read)==1 and rows_read[0]['prepare_errno']=='0'and rows_read[0]['map_flags']==('0'if rows_read[0]['mode']=='frozen'else'16');modes.append(rows_read[0]['mode'])
 assert sorted(modes)==['frozen','write-only']
 timing_rows=table(raw/'compiled/objects/selection-kernel-times.csv.gz')
 add(kind='measurement limit',run=run,metric='kernel_selection_timing_rows',value=len(timing_rows),detail='borrowed manager may omit the optional task_sel_times map; header-only timing output is unavailable, not a zero-duration selection or evidence of dispatch; recovery verdicts use actual replies, map flags, held program IDs and caller counters')
 add(kind='failed caller restoration',run=run,metric='permission_refusals',value=2,detail='exit7 caller drains; first restoration and opposite-mode retry get real EPERM; pending execution/publication/acceptance/retirement refuse; healthy barrier recovery keeps replacement bindings/history, then ordinary rollback restores accepted base')

 assert cases['no-older-undo']['errno']==-2 and binding(cases['no-older-undo'])==pair(0)
 assert cases['accept-new']['history_depth']==cases['accepted-new']['history_depth']==0 and binding(cases['accepted-new'])==pair(2*width)
 assert binding(cases['remove-gid'])==binding(cases['accept-without-gid'])==binding(cases['without-gid'])=={n:2*width+i for i,n in enumerate(fresh)if i>0}and cases['accept-without-gid']['history_depth']==0
 assert cases['unlink-remaining']['bindings']==cases['accept-native']['bindings']==cases['final']['bindings']==[]and cases['accept-native']['history_depth']==0
 snapshots={case:reply['programs']for case,reply in cases.items()if 'programs'in reply};final=snapshots['final'];assert len(final)==3*width
 identities={v['candidate']:v['program_id']for v in final};assert set(identities)==set(range(3*width))and len(set(identities.values()))==3*width and all(v>0 for v in identities.values())
 for case,entries in snapshots.items():
  for v in entries:
   assert identities[v['candidate']]==v['program_id']and v['function']==fresh[v['candidate']%width]and v['version']==v['candidate']//width+1 and v['lookup_errno']in [0,-2]
   add(kind='task lifetime readback',run=run,function=v['function'],version=v['version'],metric='loader_resident',value=int(v['resident']),detail='case='+case+'; candidate='+str(v['candidate'])+'; program ID='+str(v['program_id'])+'; lookup errno='+str(v['lookup_errno']))
 remaining[run]=sum(v['resident']for v in final);sampled[run]=max(sum(v['resident']for v in entries)for entries in snapshots.values())
 if run.endswith('-retire'):
  expected={'retire-rolled-back':pair(width),'retire-old-base':pair(0),'retire-gid':{fresh[0]:2*width},'retire-final':{n:2*width+i for i,n in enumerate(fresh)if i>0}}
  for case,targets in expected.items():
   reply=cases[case];assert reply['errno']==0 and {v['function']:v['candidate']for v in reply['retired']}==targets and all(v['program_id']==identities[v['candidate']]for v in reply['retired'])
  assert sum(v['resident']for v in snapshots['after-rollback-retirement'])==width and sum(v['resident']for v in snapshots['without-gid'])==width-1 and remaining[run]==0 and sampled[run]==2*width and all(v['lookup_errno']==-2 for v in final)
  assert all(v['lookup_errno']==-2 for v in snapshots['after-all-observers']if v['candidate']in [*range(width),*range(2*width,3*width)])
  assert all(v['lookup_errno']==0 and not v['resident']for v in snapshots['controller-empty']if v['candidate']in range(2*width,3*width))
  assert cases['retire-gid']['detached_observers']==cases['retire-final']['detached_observers']==0
  assert not cases['detach-newest']['retired']and cases['detach-newest']['detached_observers']==width
  assert cases['stale']['errno']==-125 and binding(cases['stale'])==pair(0)and all(v['errno']==-22 and not v['applied']for v in cases['stale']['functions'])
  assert cases['again']['errno']==0 and not cases['again']['retired']and cases['again']['detached_observers']==0
 else:assert remaining[run]==sampled[run]==3*width and all(v['lookup_errno']==0 for v in final)
 add(kind='loader resources',run=run,metric='final_program_handles_before_exit',value=remaining[run],detail='twenty-seven scalar, credential-output, CPU and scheduler programs; explicit retirement versus retention')
 add(kind='loader resources',run=run,metric='maximum_sampled_resident_program_handles',value=sampled[run],detail='named boundary samples, not an instantaneous descriptor high-water mark; program ID lookups are sequential, not a stack detector')
 add(kind='task program availability',run=run,metric='IDs_absent_before_controller_exit',value=sum(v['lookup_errno']==-2 for v in final),detail='all synchronous and background callers already drained; immutable task graphs keep their owners independently; no global tracing quiescence inference')
 commands=replies(raw/'compiled/session-0/commands.jsonl.gz');assert len(commands)==16 and all(v['errno']==0 for v in commands)
 for i in [1,2]:assert {v['function']for v in commands[i]['bindings']}==tasks and all(v['version']==i for v in commands[i]['bindings'])
 inherited=[dict(history=i,bindings=commands[i]['bindings'])for i in [1,2]]
 assert commands[3]['ready']and commands[3]['inherited_views']==inherited and commands[7]['running']
 assert commands[4]['inherited_views']==inherited
 for i in [4,5,6,12,13,14]:assert commands[i]['children_drained']and commands[i]['wait_status']==0
 assert commands[8]['bindings']==commands[9]['bindings']==[]and commands[9]['history_depth']==0
 assert len(commands[10]['retired'])==commands[10]['detached_observers']==6
 assert len(commands[11]['programs'])==6 and all(not v['resident']and v['lookup_errno']==0 for v in commands[11]['programs'])
 assert len(commands[15]['programs'])==6 and all(not v['resident']and v['lookup_errno']==-2 for v in commands[15]['programs'])
 records={};probes={};forks={}
 for arm in ['native','compiled']:
  identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',run=run,arm=arm,metric='version',value=identity)
  assert table(raw/arm/'server.csv.gz')==[dict(groups='2',stages='7',errors='0')]
  pids=None;previous=[0,0];inode=None;last_idle=[0,0]
  for stage,label in enumerate(labels,1):
   sample=table(raw/arm/f'directory-{stage}.csv.gz');assert len(sample)==2;records[arm,stage]=sample
   current=[v['pid']for v in sample]
   if pids is None:pids=current
   assert pids==current and len(set(current))==2
   for g,v in enumerate(sample):
    assert v['pid']==v['pgrp']and v['group']==str(g)and v['version']==str(g+1)and v['errors']=='0'
    assert table(raw/arm/f'fs-{stage}-{g}.csv.gz')==[dict(group=str(g),stage=str(stage),link_reads='192',syncs='96',stats='64',link_checks='4960',errors='0')]
    assert int(v['checks'])==4960+(1954+2080 if g==0 else 1922+2048)and v['seeks']=='385'and v['reads']=='96'and v['queries']=='64'
    assert int(v['credential_checks'])==(2080 if g==0 else 2048)and v['credential_sets']=='128'and v['credential_reads']=='384'
    assert v['credential_outputs']=='320'and v['credential_faults']=='192';output_calls+=320;output_faults+=192
    if inode is None:inode=v['inode']
    assert v['inode']==inode and previous[g]<int(v['begin_ns'])<int(v['end_ns']);previous[g]=int(v['end_ns']);checks+=int(v['checks']);credential_sets+=128;credential_reads+=384
    idle=int(v['idle_queries']);assert idle>=last_idle[g]
    if stage==7:assert idle==last_idle[g]
    last_idle[g]=idle
    add(kind='live state',run=run,arm=arm,group=g,version=g+1,metric='stage_assertions',value=v['checks'],detail='stage='+label+'; stable PID/PGRP='+v['pid']+'; shared descriptors, positions, masks and detached symlink/ramfs state; private group list/personality and concurrent effective GIDs4101/4102 and UIDs3101/3102 with real GID0; group payload/guards and ordered credential output stores checked during credential replacement; valid and invalid scheduler policies')
    add(kind='checked background progress',run=run,arm=arm,group=g,version=g+1,metric='cumulative_query_rounds',value=idle,detail='stage='+label+'; getgroups payload and guard words plus private personality checked between control operations; final-stage wait deliberately stops these queries before observer retirement')
   assert max(int(v['begin_ns'])for v in sample)<min(int(v['end_ns'])for v in sample)
  assert all(v>0 for v in last_idle);background+=sum(last_idle)
  for label,g in [(label,g)for label in labels[:-1]for g in range(2)]+[('auto-failed',0),('barrier-recovered',1),('default-unlinked',0),('default-unlinked',1),('default-detached',1),('inherited-before-detach',1),('inherited-after-detach',1),('extended',0),('extended',1),('refused-growth',0),('refused-growth',1)]:
   v=table(raw/arm/f'identity-{label}-{g}.csv.gz');assert len(v)==1;v=v[0];probes[arm,label,g]=v
   launch=table(raw/arm/f'thread-exec-{label}-{g}.csv.gz');assert len(launch)==1;launch=launch[0]
   assert launch['pid']==launch['pgrp']==v['pid']==v['entry_tid']and int(launch['exec_tid'])>0 and launch['exec_tid']!=v['entry_tid']and launch['leader_state']=='S'and launch['before_threads']=='3'and v['entry_threads']=='1'and int(launch['peer_tid'])>0 and launch['peer_tid']not in [launch['pid'],launch['exec_tid']]and launch['mode']==('fail'if label=='auto-failed'else'normal')and launch['errors']=='0'
   assert launch['method']=='execveat'and int(launch['exec_fd'])>=200 and launch['exec_fd']==v['exec_fd']and launch['descriptor_flags']==str(int(g==0))and v['exec_fd_flags']==('-1'if g==0 else'0')and v['exec_close_errno']==('9'if g==0 else'0')and launch['exec_device']==v['exec_device']and launch['exec_inode']==v['exec_inode']and int(v['exec_inode'])>0
   exec_closed+=int(g==0);exec_retained+=int(g==1)
   assert v['joined_pgrp']==pids[1-g]and v['joined_pgrp']!=v['pid']and v['queries_pgrp']==v['new_session']==v['pid']and int(v['session'])>=0 and v['session']!=v['new_session']and v['transition_threads']=='2'and v['session_rounds_before']=='32'and v['session_rounds_after']=='33'
   assert table(raw/arm/f'session-transition-{label}-{g}.csv.gz')==[dict(pid=v['pid'],tid=v['pid'],old_pgrp=v['joined_pgrp'],old_session=v['session'],result=v['pid'],errno='0',new_pgrp=v['pid'],new_session=v['pid'],threads='2',errors='0')]
   assert table(raw/arm/f'group-entry-{label}-{g}.csv.gz')==[dict(pid=v['pid'],pgrp=v['pid'],target_pgrp=v['joined_pgrp'],session=v['session'],target_session=v['session'],errors='0')]
   refused=table(raw/arm/f'exec-refusal-{label}-{g}.csv.gz');assert refused==[dict(case=case,rc='-1',errno=str(error),pid=v['pid'],tid=launch['exec_tid'],threads='3',leader_state='S',limit_before='99',limit_after='99',errors='0')for case,error in [('missing',2),('format',8),('permission',13)]]
   assert v['group']==str(g)and v['pid']==v['pgrp']and v['pid']not in pids and v['real_uid']==str(121001+g)and v['real_gid']==str(122001+g)and v['saved_uid']==str(151001+g)and v['saved_gid']==str(152001+g)and v['uid_restore_errno']==v['gid_restore_errno']=='1'and v['effective_uid']==str(131001+g)and v['effective_gid']==str(141001+g)and v['cpu0_rounds']==str(32+int(g==0))and v['cpu1_rounds']==str(32+int(g==1))and v['cpu_moves']=='64'and int(v['worker_tid'])>0 and v['worker_tid']!=v['pid']and 0<=int(v['overlapped_rounds'])<=32 and v['checks']=='16640'and v['output_calls']=='5200'and v['fault_calls']=='1885'and v['filesystem_id_queries']=='260'and v['errors']=='0'
   assert table(raw/arm/f'probe-{label}-{g}.csv.gz')==[dict(group=str(g),rounds='65',cpu0_rounds=str(32+int(g==0)),cpu1_rounds=str(32+int(g==1)),cpu_moves='64',checks='16640',output_calls='5200',fault_calls='1885',filesystem_id_queries='260',peer_clones='1',peer_clone_checks='268',errors='0')]
   trace=table(raw/arm/f'fsid-{label}-{g}.csv.gz');assert len(trace)==4
   expected=[dict(pid=v['pid'],tid=v['pid'],old_uid=str(131001+g),old_gid=str(141001+g),requested_uid=str(121001+g),requested_gid=str(122001+g),actual_uid=str(121001+g),actual_gid=str(122001+g),errors='0'),dict(pid=v['pid'],tid=v['worker_tid'],old_uid=str(121001+g),old_gid=str(122001+g),requested_uid=str(151001+g),requested_gid=str(152001+g),actual_uid=str(151001+g),actual_gid=str(152001+g),errors='0')]
   assert trace[:2]==expected
   swaps=[dict(pid=v['pid'],tid=tid,old_uid=str(old_uid+g),old_gid=str(old_gid+g),requested_uid=str(uid+g),requested_gid=str(gid+g),actual_uid=str(uid+g),actual_gid=str(gid+g),errors='0')for tid,old_uid,old_gid,uid,gid in [(v['pid'],121001,122001,151001,152001),(v['worker_tid'],151001,152001,121001,122001)]]
   assert sorted(trace[2:],key=lambda row:int(row['tid']))==sorted(swaps,key=lambda row:int(row['tid']));filesystem_transitions+=4
   add(kind='swapped thread filesystem IDs',run=run,arm=arm,group=g,metric='checked_transitions',value=4,detail='stage='+label+'; main/peer TIDs='+v['pid']+'/'+v['worker_tid']+'; main real to saved FSIDs, peer saved to real at round16; barrier precedes later queries; effective IDs and selected versions unchanged; helper queries260; setters native and unadmitted')
   fork=table(raw/arm/f'peer-clone-{label}-{g}.csv.gz');assert len(fork)==1;fork=fork[0];forks[arm,label,g]=fork
   assert fork==dict(parent_pid=v['pid'],parent_tid=v['worker_tid'],child_pid=fork['child_pid'],child_tid=fork['child_pid'],pgrp=v['pid'],session=v['new_session'],old_uid=str(121001+g),old_gid=str(122001+g),filesystem_uid=str(151001+g),filesystem_gid=str(152001+g),parent_uid=str(121001+g),parent_gid=str(122001+g),child_effective_uid=str(151001+g),child_effective_gid=str(152001+g),clone_flags='1809',shared_fd_flags='1',child_byte='A',parent_byte='B',cpu=str(g),checks='268',output_calls='84',fault_calls='29',filesystem_id_queries='4',wait_status='0',errors='0')and int(fork['child_pid'])>0 and fork['child_pid']not in [v['pid'],v['worker_tid']]
   filesystem_transitions+=1
   add(kind='shared memory process inheritance',run=run,arm=arm,group=g,metric='child_output_checks',value=268,detail='stage='+label+'; parent PID/TID='+v['pid']+'/'+v['worker_tid']+'; child PID/TID='+fork['child_pid']+'; shared mm/files; child FSIDs/effective IDs become saved; parent retains identities; cursor A/B and CLOEXEC; wait0')
   probe_checks+=16908;probe_calls+=5284;probe_faults+=1914;thread_overlap+=int(v['overlapped_rounds']);thread_zero_overlap+=int(v['overlapped_rounds']=='0');thread_min_overlap=min(thread_min_overlap,int(v['overlapped_rounds']))
   add(kind='unprivileged wide credentials',run=run,arm=arm,group=g,metric='output_checks',value=16640,detail='stage='+label+'; PID='+v['pid']+'; UID real/effective/saved='+v['real_uid']+'/'+v['effective_uid']+'/'+v['saved_uid']+'; GID='+v['real_gid']+'/'+v['effective_gid']+'/'+v['saved_gid']+'; worker TID='+v['worker_tid']+'; session='+v['session']+' becomes '+v['new_session']+' across checked32/33 rounds; CPU moves64; filesystem IDs and compiled counts recorded separately')
  for case,error in [('missing',2),('format',8),('permission',13)]:add(kind='refused exec',run=run,arm=arm,function='execve',metric=case,value=23,detail='errno='+str(error)+'; three threads and original PID/TID survive each refusal; scheduler maximum99 before and after; selected compiled calls checked separately in process counters')
  final_survivor=table(raw/arm/'survivor-before-kill.csv.gz');assert len(final_survivor)==1;final_survivor=final_survivor[0];completed=int(final_survivor['rounds']);assert completed>0 and final_survivor['pid']==final_survivor['pgrp']and final_survivor['errors']=='0'and int(final_survivor['checks'])==completed*256 and int(final_survivor['output_calls'])==completed*80 and int(final_survivor['fault_calls'])==completed*29 and int(final_survivor['filesystem_id_queries'])==completed*4
  assert int(final_survivor['worker_tid'])>0 and final_survivor['worker_tid']!=final_survivor['pid']and final_survivor['leader_state']=='Z'
  assert int(final_survivor['cpu0_rounds'])==(completed+1)//2 and int(final_survivor['cpu1_rounds'])==completed//2 and int(final_survivor['cpu_moves'])==completed
  assert all(final_survivor[k]==str(v)for k,v in dict(real_uid=2102,effective_uid=3102,saved_uid=0,real_gid=2202,effective_gid=4102,saved_gid=0).items())
  if arm=='compiled':assert int(final_survivor['pid'])==survivor['pid']
  previous_resume=0
  for label in ['publication','unlink','ownership']:
   states=[]
   for action,word in [('pause','paused'),('check','held'),('resume','resumed')]:
    sample=table(raw/arm/('owner-state-'+label+'-'+action+'.csv.gz'));assert len(sample)==1;sample=sample[0];assert sample['pid']==final_survivor['pid']and sample['worker_tid']==final_survivor['worker_tid']and sample['leader_state']=='Z'and sample['errors']=='0'and int(sample['at_ns'])>0
    assert table(raw/arm/('survivor-'+action+'-'+label+'.csv.gz'))==[dict(survivor='1',**{word:'1'},errors='0')];states.append(sample)
   paused,checked,resumed=states;assert paused['worker_state']==checked['worker_state']=='S'and paused['blocked_syscall']==checked['blocked_syscall']=='0'and resumed['blocked_syscall']=='-1'and paused['rounds']==checked['rounds']and previous_resume<=int(paused['rounds'])and int(resumed['rounds'])>=int(paused['rounds'])+2 and resumed['worker_state']not in ['T','Z']and int(paused['at_ns'])<int(checked['at_ns'])<int(resumed['at_ns']);previous_resume=int(resumed['rounds'])
   add(kind='blocked worker',run=run,arm=arm,metric=label+'_blocked_window_ns',value=int(checked['at_ns'])-int(paused['at_ns']),detail='PID='+paused['pid']+'; worker TID='+paused['worker_tid']+'; leader Z, worker S at both boundaries; blocked syscall='+paused['blocked_syscall']+' (read); completed rounds fixed at'+paused['rounds']+'; resumed checked rounds='+resumed['rounds']+'; test window duration includes control work, not switch latency or call cost')
  previous_rounds=0
  for point in ['after-loader','after-new','after-unlink','after-observer']:
   sample=table(raw/arm/('survivor-progress-'+point+'.csv.gz'));assert len(sample)==1;sample=sample[0];rounds_done=int(sample['rounds']);assert sample['pid']==final_survivor['pid']and sample['worker_tid']==final_survivor['worker_tid']and sample['leader_state']=='Z'and sample['errors']=='0'and int(sample['checks'])==rounds_done*256 and previous_rounds<rounds_done<=completed;previous_rounds=rounds_done
   assert table(raw/arm/('survivor-'+point+'.csv.gz'))==[dict(survivor='1',progress='1',errors='0')]
   add(kind='existing caller progress',run=run,arm=arm,version=2 if arm=='compiled'else'',metric=point,value=rounds_done,detail='completed checked rounds alternating CPUs0/1; each progress command waits for at least two further completed rounds; after-observer sample follows loader/observer release in retirement arm, while a worker survives its exited leader; control retains both')
  for point in ['before-detach','after-detach']:
   receipt=table(raw/arm/('fork-'+point+'.csv.gz'));assert len(receipt)==1;receipt=receipt[0];child=probes[arm,'inherited-'+point,1]['pid'];assert receipt['parent']==final_survivor['pid']and receipt['child']==child and child!=receipt['parent']and receipt['wait_status']=='0'and receipt['errors']=='0'
   assert table(raw/arm/('fork-'+point+'-summary.csv.gz'))==[dict(fork='1',errors='0')]
   add(kind='fork exec inheritance',run=run,arm=arm,version=2 if arm=='compiled'else'',metric=point,value=16640,detail='parent PID='+receipt['parent']+'; fork child PID='+child+'; exec runs the checked UID/GID and CPU/group output workload then parent waits it; no explicit version selection in either child')
  assert table(raw/arm/'survivor.csv.gz')==[dict(survivor='1',snapshot='1',errors='0')]and table(raw/arm/'survivor-kill.csv.gz')==[dict(survivor='1',killed='1',errors='0')]
  terminal=[]
  for action,word in [('pause','paused'),('check','held')]:
   v=table(raw/arm/('owner-state-termination-'+action+'.csv.gz'));assert len(v)==1;v=v[0];assert v['pid']==final_survivor['pid']and v['worker_tid']==final_survivor['worker_tid']and v['leader_state']=='Z'and v['worker_state']=='S'and v['blocked_syscall']=='0'and int(v['rounds'])==completed and v['errors']=='0';terminal.append(v)
   assert table(raw/arm/('survivor-'+action+'-termination.csv.gz'))==[dict(survivor='1',**{word:'1'},errors='0')]
  assert int(terminal[1]['at_ns'])>int(terminal[0]['at_ns'])
  receipt=table(raw/arm/'survivor-kill-receipt.csv.gz');assert receipt==[dict(pid=final_survivor['pid'],worker_tid=final_survivor['worker_tid'],leader_state='Z',worker_state='S',blocked_syscall='0',rounds=str(completed),signal='9',result='0',errno='0',errors='0')]
  if arm=='native':assert table(raw/arm/'survivor-wait.csv.gz')==[dict(shell_status='137',errors='0')];add(kind='killed worker drain',run=run,arm=arm,metric='shell_wait_status',value=137,detail='actual shell wait status from separate native Linux guest;128+signal9')
  add(kind='killed blocked worker',run=run,arm=arm,metric='signal',value=9,detail='PID='+final_survivor['pid']+'; worker TID='+final_survivor['worker_tid']+'; leader Z, worker S in read; completed rounds='+str(completed)+' fixed before signal; snapshot records completed work, not successful worker exit; native shell wait137 and compiled framework wait_status9 checked separately')
  trace=table(raw/arm/'fsid-survivor-1.csv.gz');assert trace==[dict(pid=final_survivor['pid'],tid=final_survivor['worker_tid'],old_uid='3102',old_gid='4102',requested_uid='2102',requested_gid='2202',actual_uid='2102',actual_gid='2202',errors='0')for _ in range(3)];filesystem_transitions+=3
  add(kind='background filesystem IDs',run=run,arm=arm,metric='checked_transitions',value=3,detail='initial FSUID/FSGID2102/2202 differs from effective3102/4102; restored after both root fork/exec windows; all later helper reads use real IDs; no compiled setter credit')
  survivor_rounds+=completed;survivor_checks+=completed*256
  add(kind='existing caller total',run=run,arm=arm,version=2 if arm=='compiled'else'',metric='checked_rounds',value=completed,detail='PID/PGRP='+final_survivor['pid']+'; surviving worker TID='+final_survivor['worker_tid']+'; leader state='+final_survivor['leader_state']+'; real/effective/saved UID='+final_survivor['real_uid']+'/'+final_survivor['effective_uid']+'/'+final_survivor['saved_uid']+'; real/effective/saved GID='+final_survivor['real_gid']+'/'+final_survivor['effective_gid']+'/'+final_survivor['saved_gid']+'; checked CPU migrations='+final_survivor['cpu_moves']+'; completed rounds CPU0/CPU1='+final_survivor['cpu0_rounds']+'/'+final_survivor['cpu1_rounds']+'; every round checks two calls to each real/effective UID/GID query, eighteen calls to each credential-output function plus eight CPU calls, eighteen scheduler queries and six group queries, including faults and guards; extra asynchronous work recorded separately from deterministic probes')
  for point in ['after-rollback','after-retirement']:
   effect=table(raw/arm/('effect-'+point+'.csv.gz'));assert effect==[dict(caller_effect='1',bytes='42',errors='0')]
   add(kind='caller file effect',run=run,arm=arm,metric=point,value=1,detail='file write remains visible after failed-caller binding rollback and later program retirement; arbitrary caller effects are not undone')
 sharing={}
 for arm in ['native','compiled']:
  assert table(raw/arm/'shared-selection.csv.gz')==[dict(groups='2',rounds='96',shared_histories='96',checks='5568',errors='0')]
  ownership=table(raw/arm/'shared-selection-ownership.csv.gz')
  if arm=='native':assert ownership==[]
  else:
   assert len(ownership)==1;pin=ownership[0];assert pin==dict(offers_closed='2',parent_closed_windows='2',pins_after_close='2',rollback_live='1',trial_closed='1',final_pin_closed='1',previous_pin=pin['previous_pin'],trial_pin=pin['trial_pin'],rollback_pin=pin['previous_pin'],errors='0')and int(pin['previous_pin'])>=0 and int(pin['trial_pin'])>=0
   add(kind='shared descriptor retirement',run=run,arm=arm,metric='closed_offers',value=2,detail='both shared offers close after child trial begins; parent sees EBADF in trial and rollback windows; private pins='+pin['previous_pin']+'/'+pin['trial_pin']+' stay live, rollback restores previous pin then final close releases it; no last-global-owner claim')
  sharing[arm]=table(raw/arm/'shared-selection-details.csv.gz');assert len(sharing[arm])==2
  parent,child=sharing[arm];assert parent['pid']==parent['tid']==parent['pgrp']and child['pid']==child['tid']==child['pgrp']and child['pid']not in [parent['pid'],parent['peer_tid']]and parent['peer_tid']==child['peer_tid']and child['parent']==parent['pid']and parent['parent']==parent['pid']
  for g,v in enumerate([child,parent]):
   assert v['group']==str(g)and v['rounds']=='96'and v['checks']=='2784'and v['group_queries']=='576'and v['personality_calls']=='97'and v['umask_calls']==('96'if g==0 else'288')and v['clone_flags']=='1809'and v['errors']=='0'
   add(kind='shared mm distinct process graphs',run=run,arm=arm,group=g,metric='checked_rounds',value=96,detail='PID/PGRP='+v['pid']+'; peer TID='+v['peer_tid']+'; child version 1/2/1, parent version 2; shared umask histories96 and guarded group lists; native arm has no graph selection')
 counts=table(raw/'compiled/session-0/call-counts-pid.csv.gz');targets=table(raw/'compiled/objects/call-counts-pid.csv.gz')
 exec_observed+=sum(any(t['tgid']==v['pid']and int(t['calls'])>0 for t in targets)for (arm,label,g),v in probes.items()if arm=='compiled')
 refusal_observed+=sum(any(t['tgid']==v['pid']and t['function']==fresh[7]and int(t['calls'])>0 for t in targets)for (arm,label,g),v in probes.items()if arm=='compiled')
 for role,v in enumerate(sharing['compiled']):
  for function,total in [('__x64_sys_getgroups',576),('__x64_sys_umask',288 if role==0 else 96),('__x64_sys_personality',97)]:
   expected={2:total}if role==0 else({1:384,2:192}if function=='__x64_sys_getgroups'else{1:64,2:32}if function=='__x64_sys_umask'else{1:65,2:32})
   chosen=[t for t in counts if t['tgid']==v['pid']and t['function']==function];actual={}
   for t in chosen:actual[int(t['version'])]=actual.get(int(t['version']),0)+int(t['calls'])
   assert actual==expected
   for version,calls in expected.items():
    shared_graph_calls+=calls
    add(kind='observed shared mm graph choice',run=run,function=function,version=version,metric='calls',value=calls,detail='PID='+v['pid']+'; '+('parent version 2 throughout'if role==0 else'child version 1, trial version 2, rollback version 1')+'; real component entries, distinct TGIDs in one mm')
 for g,v in enumerate(records['compiled',1]):
  pid=v['pid'];version=g+1;idle=int(records['compiled',6][g]['idle_queries'])
  for function,expected in [('__x64_sys_getgroups',385+idle),('__x64_sys_personality',385+idle),('__x64_sys_umask',576 if g==0 else 192)]:
   chosen=[t for t in counts if t['tgid']==pid and t['function']==function];assert {int(t['version'])for t in chosen}=={version}and sum(int(t['calls'])for t in chosen)==expected
   add(kind='observed process version',run=run,group=g,function=function,version=version,metric='calls',value=expected,detail='stage/background counts include group and personality checks while effective UID differs; only this process version executes; final checked stage follows loader/observer retirement')
  assert not any(v['tgid']==pid for v in targets), 'sleepable additions must not silently replace the original workers immutable views'
 for label,version in [('first',1),('replaced',2),('restored',1),('readmitted',3),('accepted',3),('gid-removed',3),('auto-failed',2),('barrier-recovered',2),('extended',1),('refused-growth',1)]:
  for g in ([0]if label=='auto-failed'else [1]if label=='barrier-recovered'else range(2)):
   pid=probes['compiled',label,g]['pid']
   for function in fresh:
    wanted=0 if (label=='gid-removed'and function==fresh[0])or(label in ['first','refused-growth']and function in fresh[2:])else expected_calls(function);chosen=[v for v in targets if v['tgid']==pid and v['function']==function]
    assert sum(int(v['calls'])for v in chosen)==wanted and {int(v['version'])for v in chosen}==({version}if wanted else set());target_calls+=wanted
    add(kind='observed added export',run=run,group=g,function=function,version=version if wanted else 0,metric='calls',value=wanted,detail='stage='+label+'; parent PID='+pid+'; exact parent totals; child PID counts separate')
 for label in ['inherited-before-detach','inherited-after-detach']:
  pid=probes['compiled',label,1]['pid']
  for function in fresh:
   chosen=[v for v in targets if v['tgid']==pid and v['function']==function];wanted=expected_calls(function)if label=='inherited-before-detach'or run.endswith('-keep')else 0
   assert sum(int(v['calls'])for v in chosen)==wanted and {int(v['version'])for v in chosen}==({2}if wanted else set());target_calls+=wanted
   add(kind='observed fork exec version',run=run,function=function,version=2,metric='calls',value=wanted,detail='stage='+label+'; PID/PGRP='+pid+'; retirement arm has no observers for the second child, so zero carries no execution credit; the first child and retention controls must execute only inherited version2')
 for label,g in [('default-unlinked',0),('default-unlinked',1),('default-detached',1)]:
  pid=probes['compiled',label,g]['pid'];assert not any(v['tgid']==pid for v in targets)
  for function in fresh:
   add(kind='default caller after unlink',run=run,group=g,function=function,version=0,metric='observed_compiled_calls',value=0,detail='stage='+label+'; PID/PGRP='+pid+'; checked outputs match separate native guest; default-unlinked runs while version2/3 observers remain attached, default-detached runs after their explicit release in retirement arm; no compiled execution credit for default entries')
 for (arm,label,g),fork in forks.items():
  if arm!='compiled':continue
  version=1 if label in ['first','restored','extended','refused-growth']else 2 if label in ['replaced','auto-failed','barrier-recovered','inherited-before-detach','inherited-after-detach']else 3
  observed=label not in ['default-unlinked','default-detached','task-retired']and not(label=='inherited-after-detach'and run.endswith('-retire'))
  values=[]
  for index,function in enumerate(fresh):
   wanted=(9 if index>=7 else 8 if index==6 else 18 if index>=4 else 2)if observed else 0
   if(label in ['first','refused-growth']and index>=2)or(label=='gid-removed'and index==0):wanted=0
   if wanted and index in [1,3,4,5]:wanted+=1
   chosen=[v for v in targets if v['tgid']==fork['child_pid']and v['function']==function];assert sum(int(v['calls'])for v in chosen)==wanted and {int(v['version'])for v in chosen}==({version}if wanted else set());values.append(wanted);peer_clone_calls+=wanted
   if index==6:peer_clone_cpu_calls+=wanted
   if index>=7:peer_clone_scheduler_calls+=wanted
  add(kind='observed shared memory process version',run=run,group=g,version=version if observed else 0,metric='compiled_calls',value=sum(values),detail='stage='+label+'; child PID='+fork['child_pid']+'; counts in fresh export order='+','.join(map(str,values))+'; zero means default or observers absent, no execution credit')
 for function in fresh:
  chosen=[v for v in targets if int(v['tgid'])==survivor['pid']and v['function']==function];assert {int(v['version'])for v in chosen}=={2};counted=sum(int(v['calls'])for v in chosen);assert counted>0;survivor_calls+=counted
  completed=int(table(raw/'compiled/survivor-before-kill.csv.gz')[0]['rounds']);per_round=9 if function in fresh[7:]else 8 if function==fresh[6]else 18 if function in fresh[4:6]else 2;metadata=int(function in fresh[4:6])
  if run.endswith('-keep'):assert counted==completed*per_round+metadata
  else:assert counted<=completed*per_round+metadata
  add(kind='observed existing caller',run=run,function=function,version=2,metric='calls',value=counted,detail='background PID/PGRP='+str(survivor['pid'])+'; retirement arm detaches observers before last checked rounds, so this count is a prefix, never proof that calls ceased')
 for scope in ['session-0','objects']:
  exports=list((raw/'compiled'/scope).glob('candidate*.exports.csv.gz'));assert len(exports)==(6 if scope=='session-0'else 3*width)
  for path in exports:
   log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert processed
   add(kind='actual runtime admission',run=run,arm=scope,metric='processed_instructions',value=processed[-1],detail=str(log)+'; task syscall entry context')
for mode in ['frozen','write-only']:
 kept=mode+'-keep';retired=mode+'-retire'
 if {kept,retired}<=set(runs):
  assert remaining[kept]-remaining[retired]==3*width and sampled[kept]-sampled[retired]==width
  add(kind='measured loader resource benefit',run=mode,metric='handles_released_before_controller_exit',value=3*width,detail='matched permission-failure and recovery sequence; twenty-seven retained handles versus zero, all twenty-seven retired task IDs absent before controller exit; background progress recorded separately; no timing or global tracing reclamation claim')
prior=Path('experiments/rt-live/group-query-common-compiler-20261022/results.csv')
for v in csv.DictReader(prior.open()):
 if v['arm']=='compiled'and v['metric']=='aggregate_loop_ns_gain_percent'and v['kind']in ['current per-process benefit','earlier choice set comparison']:add(kind='prior timing only',run=v['run'],metric=v['kind'],value=v['value'],low=v['low'],high=v['high'],detail=str(prior)+'; narrower-choice benefit does not beat combined uniform version; no new timing claim')
cpu_calls=sum(int(v['value'])for v in rows if v['function']=='__x64_sys_getcpu'and v['kind']in ['observed added export','observed fork exec version','observed existing caller'])
cpu_calls+=peer_clone_cpu_calls
scheduler_calls=sum(int(v['value'])for v in rows if v['function']in fresh[7:]and v['kind']in ['observed added export','observed fork exec version','observed existing caller'])
scheduler_calls+=peer_clone_scheduler_calls
native_overlap_failures=int('write-only-keep'in runs and(r/'native-overlap-gate/failure.json.gz').is_file())
if native_overlap_failures:
 failed=value(r/'native-overlap-gate/failure.json.gz');assert failed['arm']=='native'and not failed['compiled_guest_started']and failed['kvm_boots']==1 and failed['launch_rc']==1 and not failed['runtime_failure']
 bad=r/'native-overlap-gate/write-only-keep';assert gzip.decompress((bad/'native/launch.rc.gz').read_bytes()).decode().strip()=='1'and not(bad/'compiled-command.json.gz').exists();failed_guests=value(bad/'guest-throughput.json.gz')['arms'];assert failed_guests[0]['arm']=='native'and failed_guests[0]['ok']and failed_guests[1]['arm']=='compiled'and not failed_guests[1]['ok']and'native oracle launch failed'in failed_guests[1]['error']
if native_overlap_failures:add(kind='native fixture counterexample',run='initial write-only-keep',arm='native',metric='launch_rc',value=1,detail='native-overlap-gate retains the original C fixture and failed native output; compiled guest never launched; the failed source line combines interval ordering and positive overlap, so the exact predicate is unknown; final native probes include valid zero-overlap cases')
native_session_failures=int('frozen-retire'in runs and(r/'native-positive-session-gate/failure.json.gz').is_file())
if native_session_failures:
 failed=value(r/'native-positive-session-gate/failure.json.gz');assert failed['arm']=='native'and not failed['compiled_guest_started']and failed['kvm_boots']==1 and failed['launch_rc']==1 and not failed['runtime_failure']
 bad=r/'native-positive-session-gate/frozen-retire';assert gzip.decompress((bad/'native/launch.rc.gz').read_bytes()).decode().strip()=='1'and not(bad/'compiled-command.json.gz').exists();failed_guests=value(bad/'guest-throughput.json.gz')['arms'];assert failed_guests[0]['arm']=='native'and failed_guests[0]['ok']and failed_guests[1]['arm']=='compiled'and not failed_guests[1]['ok']and'native oracle launch failed'in failed_guests[1]['error']
 assert all(v['session']=='0'for arm in ['native','compiled']for v in table(r/'frozen-retire'/arm/'group-entry-first-0.csv.gz'))
 add(kind='native fixture counterexample',run='initial frozen-retire',arm='native',metric='launch_rc',value=1,detail='initial compound setup rejected before compiled guest; exact predicate not exported; corrected first callers export matching session0, accepted by nonnegative-ID checks; original source and failed native output retained')
intake=value(Path('results/rt-credential-intake-batches-20261023-01/intake/summary.json.gz'));assert intake==dict(selected=2,compiled=2,admitted=0);intake_verified=value(Path('results/rt-credential-intake-batches-20261023-01/intake/verified.json.gz'));assert len(intake_verified)==2
for v in intake_verified:
 verdict=v['verdict'];assert not verdict['admitted']and verdict['rc']==-2 and verdict['stage']=='open'and not verdict['stock_verifier_attempted']and verdict['own_body_verdict']=='not_checked'and 'prepare_creds'in verdict['libbpf_log']
 add(kind='credential body intake',function=v['function'],metric='admitted',value=0,detail='prior intake: original body compiled but libbpf missing prepare_creds BTF before verifier; no new admission or boot credit; raw in results/rt-credential-intake-batches-20261023-01/intake')
wk=value(Path('results/rt-credential-intake-batches-20261023-01/wk-intake-rows.json.gz'));selected=[v for v in wk['rows']if v['function']in ['__x64_sys_setfsuid','__x64_sys_setfsgid']];assert len(selected)==2 and all(v['compiled']and not v['own_body_admitted']and not v['closure_complete']for v in selected)
for v in selected:add(kind='WK target selection',function=v['function'],metric='closure_complete',value=0,detail=wk['source']+'; compiled but own body not admitted; focused current intake required before any runtime publication')
intake_boots=0;add(kind='prior admission boundary',metric='new_KVM_boot_credit',value=0,detail='results/rt-credential-intake-batches-20261023-01/intake; reuse refused metadata only; no new compiler/admission credit for setters')
for metric,n in [('KVM_boots',1+2*len(runs)+native_overlap_failures+native_session_failures+intake_boots),('credential_intake_KVM_boots',intake_boots),('unadmitted_filesystem_setter_offers',2*len(runs)),('unadmitted_filesystem_setter_execution_credit',0),('helper_filesystem_ID_queries_both_guests',4*66*46*len(runs)+4*survivor_rounds),('peer_clone_children_both_guests',46*len(runs)),('peer_clone_assertions_both_guests',268*46*len(runs)),('post_change_credential_outputs_both_guests',4*46*len(runs)),('native_child_credential_changes_both_guests',2*46*len(runs)),('parent_filesystem_ID_rechecks_both_guests',2*46*len(runs)),('observed_peer_clone_calls',peer_clone_calls),('filesystem_ID_transitions_both_guests',filesystem_transitions),('filesystem_ID_transition_calls_both_guests',4*filesystem_transitions),('native_positive_session_gate_failures',native_session_failures),('native_thread_timing_gate_failures',native_overlap_failures),('native_comparisons',68*len(runs)),('compiled_callers_exiting7',len(runs)),('restoration_permission_refusals',2*len(runs)),('healthy_pending_recoveries',len(runs)),('pending_operations_refused',5*len(runs)),('fork_exec_assertions_both_guests',2*16640*2*len(runs)),('fork_exec_children_checked_both_guests',4*len(runs)),('default_caller_assertions_both_guests',3*16640*2*len(runs)),('default_callers_checked_both_guests',6*len(runs)),('version2_IDs_held_after_all_observers_close',width*sum(v.endswith('-retire')for v in runs)),('version2_IDs_absent_after_task_exit',width*sum(v.endswith('-retire')for v in runs)),('exports_added_without_rebinding_GID',(width-2)*len(runs)),('mixed_batches_refused',len(runs)),('prepared_candidates_reused',(width-2)*len(runs)),('unadmitted_getpid_execution_credit',0),('unprivileged_wide_credential_probes_both_guests',46*len(runs)),('unprivileged_root_restore_refusals_both_guests',92*len(runs)),('new_function_names',0),('pointer_output_exports_added_to_previous_batch',0),('crossing_credential_fault_cases_per_round',18),('unaligned_and_page_end_successes_per_round',8),('crossing_fault_calls_in_synchronous_probes',18*66*46*len(runs)),('unaligned_and_page_end_calls_in_synchronous_probes',8*66*46*len(runs)),('fresh_body_admissions',width),('CPU_export_added_to_previous_batch',0),('scheduler_exports_added_to_previous_batch',0),('nonleader_execs_checked_both_guests',46*len(runs)),('process_group_joins_both_guests',46*len(runs)),('session_changes_both_guests',46*len(runs)),('blocked_owner_windows_both_guests',8*len(runs)),('killed_blocked_workers_both_guests',2*len(runs)),('compiled_killed_owners_drained',len(runs)),('blocked_version2_ID_hold_windows_compiled',4*len(runs)),('blocked_owner_windows_without_loaders_or_observers',2*sum(v.endswith('-retire')for v in runs)),('checked_rounds_before_session_change_both_guests',32*46*len(runs)),('checked_rounds_after_session_change_both_guests',33*46*len(runs)),('observed_compiled_calls_across_session_change',target_calls-6*refusal_observed),('execveat_entries_both_guests',exec_closed+exec_retained),('closed_executable_descriptors_both_guests',exec_closed),('retained_executable_descriptors_checked_and_closed_both_guests',exec_retained),('refused_exec_attempts_both_guests',138*len(runs)),('callers_with_observed_compiled_refusal_queries',refusal_observed),('compiled_refusal_scheduler_queries',6*refusal_observed),('scheduler_queries_around_refused_execs_both_guests',276*len(runs)),('sibling_removals_by_exec_both_guests',92*len(runs)),('single_thread_entries_after_exec_both_guests',46*len(runs)),('nonleader_execs_with_observed_compiled_calls',exec_observed),('worker_threads_checked_both_guests',46*len(runs)),('workers_surviving_leader_exit_both_guests',2*len(runs)),('leader_Z_progress_snapshots_both_guests',8*len(runs)),('overlapping_thread_round_pairs_both_guests',thread_overlap),('minimum_overlapped_rounds_per_probe',thread_min_overlap),('zero_overlap_probes_both_guests',thread_zero_overlap),('post_worker_exit_rounds_both_guests',46*len(runs)),('observed_scheduler_calls',scheduler_calls),('checked_migrations_in_synchronous_probes_both_guests',64*46*len(runs)),('checked_migrations_in_survivors_both_guests',survivor_rounds),('checked_migrations_both_guests',64*46*len(runs)+survivor_rounds),('observed_CPU_calls',cpu_calls),('actual_added_target_loads',3*width*len(runs)),('actual_original_target_loads',6*len(runs)),('observed_calls_during_pending_recovery',pending_calls),('observed_version2_calls_across_version3_publication',coexisting_calls),('observed_version2_calls_after_controller_unlink',unlinked_calls),('observed_probe_calls',target_calls),('observed_survivor_calls',survivor_calls),('observed_added_calls',target_calls+survivor_calls+peer_clone_calls),('survivor_checked_rounds_both_guests',survivor_rounds),('survivor_assertions_both_guests',survivor_checks),('original_stage_assertions',checks),('new_caller_assertions',probe_checks),('deterministic_assertions',checks+probe_checks),('total_assertions',checks+probe_checks+survivor_checks+11136*len(runs)),('shared_mm_graph_assertions_both_guests',11136*len(runs)),('shared_mm_graph_histories_both_guests',192*len(runs)),('shared_offer_descriptors_closed',2*len(runs)),('parent_closed_offer_windows',2*len(runs)),('private_version_pins_alive_after_offer_close',2*len(runs)),('observed_shared_mm_graph_calls',shared_graph_calls),('checked_background_rounds',background),('credential_transition_syscalls_in_originals',credential_sets),('original_output_calls_both_guests',output_calls),('original_fault_calls_both_guests',output_faults),('new_caller_output_calls_both_guests',probe_calls),('new_caller_fault_calls_both_guests',probe_faults),('original_task_IDs_reclaimed_after_exit',6*len(runs))]:add(kind='summary',metric=metric,value=n,detail='Checked guest output; asynchronous work counted separately; scope and limits in analysis.md')
if (r/'write-only-keep/interrupted-compiled-command.json.gz').exists():
 add(kind='resumed interrupted arm',run='write-only-keep',metric='reused_completed_native_boots',value=1,detail='resume.py replays the preserved framework launch inputs and completes the compiled arm; the native transcript and comparison outputs stay unchanged')
 add(kind='interrupted launch limit',run='write-only-keep',metric='earlier_compiled_execution',value='unknown',detail='interrupted-compiled-command.json.gz records a request, with no earlier compiled serial output; nine completed boots are evidenced, and the earlier request receives no additional execution credit')
with a.out.open('w')as f:
 writer=csv.DictWriter(f,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps({v['metric']:v['value']for v in rows if v['kind']=='summary'}))

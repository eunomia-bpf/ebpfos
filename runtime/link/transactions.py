"""Shared readback of named global/task transactions; no admission claim."""
import json

def check_replies(commands,replies,*,require_bindings=False,scope="global"):
 if len(replies)!=len(commands):raise RuntimeError('missing named command reply')
 selected={};history=[];pending=False;recoveries=0;job=None;versions={};job_channel=False;job_views=0;retired=set();offer_leases=None;uncertain_views=[]
 def check_view(position,view):
  if type(position)is not int or position<0 or position>len(history)or view.get('history')!=position:
   raise RuntimeError('invalid inherited view history')
  expected_view=selected if position==len(history)else history[position]
  exports=view.get('bindings',[])
  if not isinstance(exports,list)or {r['function']:r['candidate']for r in exports}!=expected_view or len(exports)!=len(expected_view):
   raise RuntimeError('inherited view differs from checked history')
  if any(versions.get((r['function'],r['candidate']))!=r.get('version')for r in exports):
   raise RuntimeError('inherited view version differs')
 for command,reply in zip(commands,replies):
  expected=command.get('expect_errno',0)
  if 'allow_empty_history'in command:
   if command['op']!='rollback'or command['allow_empty_history']is not True or 'expect_errno'in command:
    raise RuntimeError('invalid conditional rollback expectation')
   # A fully refused cut creates no journal. Preserve its real -ENOENT,
   # but never accept a lost rollback after an actual recorded transition.
   expected=-2 if not history and not pending else 0
  if reply.get('op')!=command['op']or reply.get('errno')!=expected:
   raise RuntimeError('named transition failed: '+json.dumps(reply))
  op=command['op']
  guarded_exec=(op=='exec'and pending and reply.get('errno')==-130
                and reply.get('recovery_pending')is True and reply.get('selection_known')is False
                and reply.get('pid')is None and reply.get('supervisor_pid')is None)
  isolated_exec=op=='exec'and job is not None and reply.get('errno')!=-16 and not guarded_exec
  if isolated_exec:
   supervisor=reply.get('supervisor_pid');pid=reply.get('pid')
   if (type(supervisor)is not int or supervisor<=0 or supervisor==job
       or (pid is not None and (type(pid)is not int or pid<=0 or pid in [job,supervisor]))
       or (not reply.get('errno')and pid is None)or reply.get('children_drained')is not True):
    raise RuntimeError('exec overlapped owned background process tree without a drained supervisor')
  if op=='commit'and scope!='task'and reply.get('errno')==-95:
   # Archived global controllers refused acceptance before supporting it.
   continue
  if op=='retire'and scope!='task'and reply.get('errno')==-95:
   if reply.get('retired')or reply.get('detached_observers',0):raise RuntimeError('refused retirement dropped references')
   continue
  if command.get('require_all') is True and not reply.get('errno'):
   if reply.get('partial') or any(r.get('errno') for r in reply.get('functions',[])):
    raise RuntimeError('complete component accepted with refused members')
   requested=set(command.get('functions',[]))
   active=set(reply.get('active',[]))
   if (op=='link' and not requested<=active) or (op=='unlink' and requested&active):
    raise RuntimeError('complete component selection is incomplete')
  if op in ['exec','spawn']:
   inherited=reply.get('inherited_views')
   if inherited is not None:
    positions=command.get('inherit_views')
    if scope!='task'or not reply.get('pid')or not isinstance(positions,list)or not positions or not isinstance(inherited,list)or len(inherited)!=len(positions):
     raise RuntimeError('invalid inherited view receipt')
    for position,view in zip(positions,inherited):
     check_view(position,view)
   elif 'inherit_views'in command and reply.get('pid'):
    raise RuntimeError('missing inherited view receipt')
  if 'retained_offer_leases'in reply:
   count=reply['retained_offer_leases']
   if type(count)is not int or count<0:raise RuntimeError('invalid retained offer lease count')
   if isolated_exec:
    if count or reply.get('released_offer_leases')!=0:raise RuntimeError('isolated exec changed background source leases')
   elif op=='offer_view':
    before_leases=offer_leases or 0
    if not before_leases<=count<=before_leases+1:raise RuntimeError('offer lost an unacknowledged source lease')
    position=command.get('history')
    if reply.get('delivered')and reply.get('errno')and type(position)is int and 0<=position<=len(history):
     bound=selected if position==len(history)else history[position]
     if bound and count!=before_leases+1:raise RuntimeError('failed delivered offer lost source lease')
    if not reply.get('errno')and count!=before_leases:raise RuntimeError('acknowledged offer retained source lease')
   elif op in ['join','exec','spawn']and reply.get('children_drained')is True:
    if count or reply.get('released_offer_leases')!=(offer_leases or 0):raise RuntimeError('drained workload did not release source leases')
   elif offer_leases is not None and count!=offer_leases:raise RuntimeError('source lease changed before workload drain')
   if not isolated_exec:offer_leases=count
  elif offer_leases is not None and op in ['offer_view','join','job_status']and reply.get('pid'):
   raise RuntimeError('missing offer lease receipt')
  if op=='offer_view':
   if scope!='task':
    if reply.get('errno')!=-95:raise RuntimeError('view handoff allowed outside task scope')
    continue
   if not reply.get('errno'):
    if pending or not job_channel or job!=reply.get('pid') or reply.get('delivered')is not True or reply.get('acknowledged')is not True:
     raise RuntimeError('unacknowledged worker view handoff')
    if type(reply.get('view_index'))is not int or reply['view_index']!=job_views:raise RuntimeError('worker view index differs')
    check_view(command.get('history'),reply.get('offered_view',{}));job_views+=1
   elif reply.get('acknowledged')or 'offered_view'in reply:raise RuntimeError('failed handoff claimed ownership')
   elif reply.get('delivered'):
    position=command.get('history')
    if pending or job!=reply.get('pid')or type(position)is not int or not 0<=position<=len(history):raise RuntimeError('invalid uncertain offer history')
    bound=selected if position==len(history)else history[position]
    uncertain_views.append(dict(pid=job,bindings=[dict(function=n,candidate=c,version=versions[(n,c)])for n,c in bound.items()]))
   continue
  if op in ['spawn','join','job_status']:
   if scope!='task':
    if reply.get('errno')!=-95:raise RuntimeError('background workload allowed outside task scope')
    continue
   if reply.get('errno') and reply.get('pid'):
    if reply.get('children_drained')is not True:raise RuntimeError('failed workload retained an undrained tree')
    if op=='join':
     if job!=reply['pid']:raise RuntimeError('failed join reaped another workload')
     job=None
   if not reply.get('errno'):
    if op=='spawn':
     if pending or job is not None or int(reply.get('pid',0))<=0 or reply.get('children_drained')is not False:raise RuntimeError('invalid background workload start')
     job=reply['pid']
     job_channel=command.get('view_channel')is True;job_views=len(command.get('inherit_views',[]))
     if reply.get('view_channel',False)!=job_channel:raise RuntimeError('worker channel receipt differs')
    elif op=='join':
     if job!=reply.get('pid')or reply.get('children_drained')is not True:raise RuntimeError('background workload not drained')
     job=None
    elif job!=reply.get('pid')or not isinstance(reply.get('running'),bool):raise RuntimeError('invalid background workload status')
   continue
  if op=='exec':
   if pending and (reply.get('errno')!=-130 or reply.get('recovery_pending')is not True or reply.get('selection_known')is not False):raise RuntimeError('pending recovery permitted workload execution')
   if pending and (reply.get('pid')is not None or reply.get('supervisor_pid')is not None):raise RuntimeError('pending recovery permitted workload execution')
   if not reply.get('errno')and reply.get('children_drained')is not True:raise RuntimeError('workload children not drained')
   if 'expected_stdout'in command and reply.get('pid') and reply.get('children_drained')is True:
    differential=reply.get('differential')
    if not isinstance(differential,dict)or differential.get('checked')is not True:
     raise RuntimeError('missing completed workload differential')
    if differential.get('equal')is not True and reply.get('errno')==0:
     raise RuntimeError('mismatched workload acknowledged success')
    if reply.get('errno')==-74 and (differential.get('equal')is not False or reply.get('workload_errno')!=0):
     raise RuntimeError('invalid output-only differential failure')
   undo=reply.get('failure_rollback')
   if undo is None:
    if scope=='task'and command.get('rollback_on_failure')is True and reply.get('errno') and reply.get('errno')!=-130:
     raise RuntimeError('failed workload omitted requested rollback')
    continue
   if scope!='task'or command.get('rollback_on_failure')is not True or not reply.get('errno'):
    raise RuntimeError('unexpected workload rollback')
   if reply.get('pid')and reply.get('children_drained')is not True:
    raise RuntimeError('workload rollback before descendant drain')
   expected_undo=command.get('expect_failure_rollback_errno',0)
   if undo.get('op')!='rollback'or undo.get('errno')!=expected_undo:
    raise RuntimeError('workload rollback did not restore selection: '+json.dumps(undo))
   command={'op':'rollback','expect_recovery_pending':command.get('expect_recovery_pending',False)};reply=undo;op='rollback'
  recovery=reply.get('recovery_errno')if scope=='global'else reply.get('recovery_errno',0)
  after_pending=reply.get('recovery_pending')
  expected_pending=command.get('expect_recovery_pending',False)
  if recovery!=0 or not isinstance(after_pending,bool)or after_pending!=expected_pending:raise RuntimeError('named recovery incomplete or unexpected')
  if after_pending and scope!='task':raise RuntimeError('global pending history is not established')
  if after_pending and reply.get('selection_known')is not False:raise RuntimeError('uncertain selection reported known')
  if pending and op not in ['status','rollback']and reply.get('errno')!=-130:raise RuntimeError('pending recovery permitted mutation')
  if after_pending and not pending and (not reply.get('errno')or op not in ['link','link_all','unlink','rollback']):raise RuntimeError('pending state without failed selection')
  before=dict(selected)
  if reply.get('errno'):
   if any(row.get('applied')for row in reply.get('functions',[])):raise RuntimeError('refused command reported applied changes')
  elif op=='commit':
   history.clear()
  elif op=='rollback':
   if pending:
    if after_pending or reply.get('recovered_pending')is not True:raise RuntimeError('pending recovery not acknowledged')
    recoveries+=1
   else:
    if not history:raise RuntimeError('rollback acknowledged without a recorded transition')
    selected=history.pop()
  elif op in ['link','link_all','unlink']:
   for outcome in reply.get('functions',[]):
    if outcome.get('applied'):
     if outcome.get('errno')!=0:raise RuntimeError('failed function reported applied')
     if op=='unlink':selected.pop(outcome['function'],None)
     else:selected[outcome['function']]=outcome.get('candidate')
   if before!=selected:history.append(before)
  if op=='retire':
   released=reply.get('retired',[])
   if reply.get('errno')and(released or reply.get('detached_observers',0)):
    raise RuntimeError('refused retirement dropped references')
   for row in released:
    name=row.get('function');candidate=row.get('candidate');key=(name,candidate)
    if name not in command.get('functions',[])or type(candidate)is not int or candidate<(0 if scope=='task'else 1) or key in retired:
     raise RuntimeError('invalid retired resident candidate')
    if 'candidates'in command and command['candidates'].get(name)!=candidate:
     raise RuntimeError('retired a different resident candidate')
    if any(view.get(name)==candidate for view in [selected,*history]):
     raise RuntimeError('retired a candidate required by selection or rollback')
    retired.add(key)
  if any((name,candidate)in retired for name,candidate in selected.items()):
   raise RuntimeError('selected a retired resident candidate')
  if not after_pending and reply.get('selection_known',True)is not True:raise RuntimeError('settled selection reported unknown')
  if 'history_depth'in reply and reply['history_depth']!=len(history):raise RuntimeError('rollback history depth differs')
  pending=after_pending
  if len(reply.get('active',[]))!=len(set(reply.get('active',[]))):raise RuntimeError('duplicate active name')
  if set(reply.get('active',[]))!=set(selected):raise RuntimeError('named active set differs from applied transition history')
  if require_bindings and 'bindings'not in reply:raise RuntimeError('missing selected bindings')
  if 'bindings'in reply:
   declared={row['function']:row['candidate']for row in reply['bindings']}
   if len(declared)!=len(reply['bindings']):raise RuntimeError('duplicate selected binding')
   if declared!=selected:raise RuntimeError('named versions differ from applied transition history')
   for row in reply['bindings']:
    if 'version'in row:
     key=(row['function'],row['candidate'])
     if key in versions and versions[key]!=row['version']:raise RuntimeError('unstable candidate version')
     versions[key]=row['version']
  if not reply.get('errno')and 'candidates'in command:
   choices=command['candidates']
   if op not in ['link','retire']or not isinstance(choices,dict):raise RuntimeError('unsupported resident selector acknowledged')
   if op=='retire':
    if set(choices)!=set(command.get('functions',[]))or any(type(v)is not int or v<(0 if scope=='task'else 1)for v in choices.values()):
     raise RuntimeError('invalid resident retirement selector acknowledged')
    continue
   for name in set(command.get('functions',[])):
    outcomes=[r for r in reply.get('functions',[])if r.get('function')==name and r.get('reason')!='duplicate_request']
    if not outcomes:raise RuntimeError('missing resident selection outcome')
    if any(r.get('errno')==0 for r in outcomes):
     actual={r['function']:r['candidate']for r in reply.get('bindings',[])}
     if name not in choices or actual.get(name)!=choices[name]:raise RuntimeError('requested resident candidate was not selected')
 if job is not None:raise RuntimeError("run ends with unjoined workload")
 if pending:raise RuntimeError("run ends with pending recovery")
 return dict(commands=len(replies),history_depth=len(history),active=selected,pending_recoveries=recoveries,uncertain_workload_views=uncertain_views)

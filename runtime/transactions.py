"""Shared readback of named global/task transactions; no admission claim."""
import json

def check_replies(commands,replies,*,require_bindings=False,scope="global"):
 if len(replies)!=len(commands):raise RuntimeError('missing named command reply')
 selected={};history=[]
 for command,reply in zip(commands,replies):
  if reply.get('op')!=command['op']or reply.get('errno')!=command.get('expect_errno',0):
   raise RuntimeError('named transition failed: '+json.dumps(reply))
  op=command['op']
  if op=='exec':
   if not reply.get('errno')and reply.get('children_drained')is not True:raise RuntimeError('workload children not drained')
   continue
  recovery=reply.get('recovery_errno')if scope=='global'else reply.get('recovery_errno',0)
  if recovery!=0 or reply.get('recovery_pending')is not False:raise RuntimeError('named recovery incomplete')
  before=dict(selected)
  if reply.get('errno'):
   if any(row.get('applied')for row in reply.get('functions',[])):raise RuntimeError('refused command reported applied changes')
  elif op=='rollback':
   if not history:raise RuntimeError('rollback acknowledged without a recorded transition')
   selected=history.pop()
  elif op in ['link','link_all','unlink']:
   for outcome in reply.get('functions',[]):
    if outcome.get('applied'):
     if outcome.get('errno')!=0:raise RuntimeError('failed function reported applied')
     if op=='unlink':selected.pop(outcome['function'],None)
     else:selected[outcome['function']]=outcome.get('candidate')
   if before!=selected:history.append(before)
  if len(reply.get('active',[]))!=len(set(reply.get('active',[]))):raise RuntimeError('duplicate active name')
  if set(reply.get('active',[]))!=set(selected):raise RuntimeError('named active set differs from applied transition history')
  if require_bindings and 'bindings'not in reply:raise RuntimeError('missing selected bindings')
  if 'bindings'in reply:
   declared={row['function']:row['candidate']for row in reply['bindings']}
   if len(declared)!=len(reply['bindings']):raise RuntimeError('duplicate selected binding')
   if declared!=selected:raise RuntimeError('named versions differ from applied transition history')
 return dict(commands=len(replies),history_depth=len(history),active=selected)

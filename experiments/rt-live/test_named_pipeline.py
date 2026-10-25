#!/usr/bin/env python3
"""Host controls for named protocol readback; KVM evidence stays separate."""
from pathlib import Path
import sys,tempfile,json,gzip,contextlib,io
sys.path.insert(0,str(Path(__file__).resolve().parent))
import ondemand_run as runner
if not hasattr(runner,"check_named"):
 from runtime.link import batch as runner
check_named,packed=runner.check_named,runner.packed
with tempfile.TemporaryDirectory()as temporary:
 root=Path(temporary);commands=[dict(op='link_all'),dict(op='unlink',functions=['body']),dict(op='rollback'),dict(op='rollback')]
 for arm in ['native','compiled']:
  packed(root/arm/'controller.rc.gz',b'0')
  count=1 if arm=='native'else 5
  packed(root/arm/'workload-status.csv.gz',('phase,rc\n'+''.join(f'{i},0\n'for i in range(count))).encode())
  for i in range(count):packed(root/arm/f'workload-{i}.log.gz',b'equal\n')
 replies=[dict(op=c['op'],errno=0,recovery_errno=0,recovery_pending=False,active=['body']if i in [0,2]else[],functions=[dict(function='body',applied=True,errno=0)]if i<2 else[])for i,c in enumerate(commands)]
 def write():packed(root/'compiled/command-replies.jsonl.gz',''.join(json.dumps(x)+'\n'for x in replies).encode())
 write();packed(root/'compiled/entry-bytes.csv.gz',b'matched\n1\n')
 def test():
  with contextlib.redirect_stdout(io.StringIO()):check_named(root,'compiled',commands)
 test();checks=1
 for field,value in [('errno',-1),('recovery_pending',True),('active',[])]:
  old=replies[0][field];replies[0][field]=value;write()
  try:test()
  except RuntimeError:checks+=1
  else:raise AssertionError(field)
  replies[0][field]=old
 write()
 for file,bad in [('workload-2.log.gz',b'different\n'),('entry-bytes.csv.gz',b'matched\n0\n'),('workload-status.csv.gz',b'phase,rc\n0,0\n')]:
  path=root/'compiled'/file;old=path.read_bytes();packed(path,bad)
  try:test()
  except RuntimeError:checks+=1
  else:raise AssertionError(file)
  path.write_bytes(old)
 print('Protocol/differential controls passed:',checks)

# Same-name updates are transactions even while the active name set is fixed.
# Physical slots may change when restoring a retained logical version.
with tempfile.TemporaryDirectory()as temporary:
 root=Path(temporary);commands=[dict(op='link_all'),dict(op='link',functions=['body']),dict(op='rollback'),dict(op='rollback')]
 for arm in ['native','compiled']:
  packed(root/arm/'controller.rc.gz',b'0');count=1 if arm=='native'else 5
  packed(root/arm/'workload-status.csv.gz',('phase,rc\n'+''.join(f'{i},0\n'for i in range(count))).encode())
  for i in range(count):packed(root/arm/f'workload-{i}.log.gz',b'equal\n')
 replies=[]
 for i,(command,version)in enumerate(zip(commands,[1,2,1,0])):
  replies.append(dict(op=command['op'],errno=0,recovery_errno=0,recovery_pending=False,active=['body']if version else[],bindings=[dict(function='body',candidate=version,physical=2)]if version else[],functions=[dict(function='body',candidate=version,applied=True,errno=0)]if i<2 else[]))
 packed(root/'compiled/entry-bytes.csv.gz',b'matched\n1\n')
 def verify():
  packed(root/'compiled/command-replies.jsonl.gz',''.join(json.dumps(r)+'\n'for r in replies).encode())
  with contextlib.redirect_stdout(io.StringIO()):check_named(root,'compiled',commands)
 verify()
 replies[2]['bindings'][0]['candidate']=2
 try:verify()
 except RuntimeError:pass
 else:raise AssertionError('wrong restored version accepted')
 print('Same-name version history controls passed: 2')

# Task and global runners consume the same transaction reader. Exercise task
# candidate index zero, synchronous child drain and exact request/reply length.
from runtime.link.transactions import check_replies
import copy
commands=[dict(op='link',functions=['body']),dict(op='exec'),dict(op='status'),dict(op='rollback')]
linked=dict(errno=0,recovery_pending=False,active=['body'],bindings=[dict(function='body',candidate=0)])
replies=[dict(op='link',functions=[dict(function='body',candidate=0,errno=0,applied=True)],**linked),dict(op='exec',errno=0,children_drained=True),dict(op='status',**linked),dict(op='rollback',errno=0,recovery_pending=False,active=[],bindings=[])]
check_replies(commands,replies,require_bindings=True,scope="task")
mutations=[]
bad=copy.deepcopy(replies);bad[1]['children_drained']=False;mutations.append(bad)
bad=copy.deepcopy(replies);bad[2]['bindings'].append(dict(function='body',candidate=0));mutations.append(bad)
bad=copy.deepcopy(replies);bad[2]['active'].append('body');mutations.append(bad)
bad=copy.deepcopy(replies);bad[2]['bindings'][0]['candidate']=1;mutations.append(bad)
mutations.append(replies[:-1])
for bad in mutations:
 try:check_replies(commands,bad,require_bindings=True,scope="task")
 except RuntimeError:pass
 else:raise AssertionError('incomplete or changed task transcript accepted')
print('Shared task transcript controls passed:',len(mutations)+1)

# Recovery reverses the unacknowledged attempt. It must not consume the last
# successful transaction, even when that failed attempt was itself a rollback.
linked=dict(active=['body'],bindings=[dict(function='body',candidate=0)])
commands=[dict(op='link'),dict(op='rollback',expect_errno=-1,expect_recovery_pending=True),dict(op='exec',expect_errno=-130,expect_recovery_pending=True),dict(op='status',expect_recovery_pending=True),dict(op='rollback'),dict(op='rollback')]
replies=[dict(op='link',errno=0,recovery_pending=False,functions=[dict(function='body',candidate=0,errno=0,applied=True)],**linked),dict(op='rollback',errno=-1,recovery_pending=True,selection_known=False,**linked),dict(op='exec',errno=-130,recovery_pending=True,selection_known=False),dict(op='status',errno=0,recovery_pending=True,selection_known=False,**linked),dict(op='rollback',errno=0,recovery_pending=False,recovered_pending=True,history_depth=1,**linked),dict(op='rollback',errno=0,recovery_pending=False,history_depth=0,active=[],bindings=[])]
check_replies(commands,replies,scope='task',require_bindings=True)
mutations=[]
bad=copy.deepcopy(replies);bad[2]=dict(op='exec',errno=0,children_drained=True);mutations.append(bad)
bad=copy.deepcopy(replies);bad[1]['selection_known']=True;mutations.append(bad)
bad=copy.deepcopy(replies);bad[4]['history_depth']=0;mutations.append(bad)
bad=copy.deepcopy(replies);bad[4]['recovered_pending']=False;mutations.append(bad)
bad=copy.deepcopy(replies);bad[4]['bindings'][0]['candidate']=7;mutations.append(bad)
for bad in mutations:
 try:check_replies(commands,bad,scope='task',require_bindings=True)
 except RuntimeError:pass
 else:raise AssertionError('invalid pending recovery accepted')
try:check_replies(commands[:4],replies[:4],scope='task',require_bindings=True)
except RuntimeError:pass
else:raise AssertionError('pending end-of-run accepted')
print('Pending task recovery controls passed:',len(mutations)+2)

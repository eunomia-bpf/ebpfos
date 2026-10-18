#!/usr/bin/env python3
"""Host controls for named protocol readback; KVM evidence stays separate."""
from pathlib import Path
import sys,tempfile,json,gzip,contextlib,io
sys.path.insert(0,str(Path(__file__).resolve().parent))
import ondemand_run as runner
if not hasattr(runner,"check_named"):
 from runtime import batch as runner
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

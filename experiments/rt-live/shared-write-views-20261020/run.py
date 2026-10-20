#!/usr/bin/env python3
"""Extend retained non-root view plans with a writable shared mapping."""
import argparse,gzip,json,subprocess
from pathlib import Path
SOURCE=Path(__file__).resolve().parent
ROOT=SOURCE.parents[2]

def prepare(work,raw,base,application_build,application_source):
 work.mkdir(parents=True,exist_ok=True);raw.mkdir(parents=True,exist_ok=True)
 argv=list(map(str,['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static',SOURCE/'shared_test.c','-o',work/'shared-test']))
 result=subprocess.run(argv,capture_output=True)
 (raw/'build-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=result.returncode,stdout=result.stdout.decode(),stderr=result.stderr.decode())).encode()));result.check_returncode()
 argv=json.loads(gzip.decompress(application_build.read_bytes()))['argv']
 argv=[str(SOURCE/'application_trace.c')if value.endswith('/application.c')else value for value in argv]
 argv[argv.index('-o')+1]=str(work/'application-pinned')
 argv+=['-DRT_RETAINED_APPLICATION="'+str(application_source)+'"']
 result=subprocess.run(argv,cwd=ROOT,capture_output=True)
 (raw/'application-pinned-build.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=result.returncode,stdout=result.stdout.decode(),stderr=result.stderr.decode())).encode()));result.check_returncode()
 setup='/bin/busybox dd if=/dev/zero of=/shared-writes bs=16384 count=1 2>/dev/null && /bin/busybox chgrp 603 /shared-writes && /bin/busybox chmod 0660 /shared-writes && echo sequence,slot,pid,pgrp,uid,observed,errors > /output/shared-writes.csv && /bin/busybox chgrp 603 /output/shared-writes.csv && /bin/busybox chmod 0620 /output/shared-writes.csv'
 for label in ['observed','priced-1','priced-2']:
  plan=json.loads((base/(label+'-plan.json')).read_bytes());plan['files']['sqlite3']=str(work/'shared-test');plan['files']['shared-test']=str(work/'shared-test');plan['files']['sqlite-app']=str(work/'application-pinned')
  lines=plan['native'].splitlines();lines.insert(1,setup);lines[-1]+=' 2>/output/sqlite-errors.log && /shared-test --audit > /output/shared-audit.csv';plan['native']='\n'.join(lines)+'\n'
  commands=[json.loads(line)for line in Path(plan['sessions'][0]['commands']).read_text().splitlines()];commands[0]['argv'][-1]+=' && '+setup
  spawn=next(c for c in commands if c['op']=='spawn');spawn['argv']=['/bin/busybox','sh','-c','exec '+' '.join(spawn['argv'])+' 2>/output/sqlite-errors.log']
  commands.insert(next(i for i,c in enumerate(commands)if c['op']=='join')+1,dict(op='exec',argv=['/shared-test','--audit'],stdout='/output/shared-audit.csv'))
  path=work/(label+'-commands.jsonl');path.write_text(''.join(json.dumps(c)+'\n'for c in commands));plan['sessions'][0]['commands']=str(path);plan['compare'].append(dict(native='shared-audit.csv',compiled='shared-audit.csv'))
  (work/(label+'-plan.json')).write_text(json.dumps(plan,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['work','raw','base','application-build','application-source']:p.add_argument('--'+name,type=lambda value:Path(value).resolve(),required=True)
 p.add_argument('--prepare-only',action='store_true');a=p.parse_args();prepare(a.work,a.raw,a.base,a.application_build,a.application_source)
 if not a.prepare_only:
  for label,out in [('observed','receipt-observed'),('priced-1','priced-1'),('priced-2','priced-2')]:
   subprocess.run(['python3','tools/rt.py','run','--plan',str(a.work/(label+'-plan.json')),'--work',str(a.work/label),'--out',str(a.raw/out),'--guest-jobs','1'],check=True)

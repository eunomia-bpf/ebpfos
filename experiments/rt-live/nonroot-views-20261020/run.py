#!/usr/bin/env python3
"""Prepare the unprivileged SQLite differential from the retained live-view plans."""
import argparse,gzip,json,subprocess
from pathlib import Path
SOURCE=Path(__file__).resolve().parent
ROOT=SOURCE.parents[2]

def prepare(work,raw,base,sdk,libbpf):
 work.mkdir(parents=True,exist_ok=True);raw.mkdir(parents=True,exist_ok=True)
 def build(label,argv):
  argv=list(map(str,argv));result=subprocess.run(argv,capture_output=True,cwd=ROOT)
  (raw/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=result.returncode,stdout=result.stdout.decode(errors='replace'),stderr=result.stderr.decode(errors='replace'))).encode()))
  result.check_returncode()
 flags=['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static']
 build('user-build',flags+[SOURCE/'sqlite_user.c','-o',work/'sqlite-user'])
 build('dump-build',flags+['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',SOURCE/'dump_uids.c',libbpf,'-lelf','-lz','-lzstd','-o',work/'dump-uids'])
 build('observer-build',['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-I',sdk/'include/uapi','-I',sdk/'tools/include','-I',sdk/'tools/lib','-I','/usr/include/x86_64-linux-gnu','-c',SOURCE/'uid_counts.bpf.c','-o',work/'uid-observer.o'])
 setup='/bin/busybox chgrp 603 /shared.db && /bin/busybox chmod 0440 /shared.db && echo pid,parent,pgrp,uid,fsgid,device,inode,errors > /output/cli-credentials.csv && /bin/busybox chgrp 603 /output/cli-credentials.csv && /bin/busybox chmod 0620 /output/cli-credentials.csv'
 for label in ['observed','priced-1','priced-2']:
  plan=json.loads((base/(label+'-fixed-plan.json')).read_bytes())
  plan['files']['sqlite3-real']=plan['files']['sqlite3'];plan['files']['sqlite3']=str(work/'sqlite-user');plan['files']['dump-uids']=str(work/'dump-uids')
  if label=='observed':plan['files']['observer.o']=str(work/'uid-observer.o')
  plan['native']=setup+'\n'+plan['native']
  commands=[json.loads(line)for line in Path(plan['sessions'][0]['commands']).read_text().splitlines()]
  commands.insert(0,dict(op='exec',argv=['/bin/busybox','sh','-c',setup],stdout='/output/setup.stdout'))
  if label=='observed':commands.insert(next(i for i,c in enumerate(commands)if c['op']=='join')+1,dict(op='exec',argv=['/dump-uids','/output/session-0/sample-maps.csv'],stdout='/output/uid-counts.csv'))
  path=work/(label+'-commands.jsonl');path.write_text(''.join(json.dumps(c)+'\n'for c in commands));plan['sessions'][0]['commands']=str(path)
  (work/(label+'-plan.json')).write_text(json.dumps(plan,indent=2))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['work','raw','base','sdk','libbpf']:p.add_argument('--'+name,type=lambda value:Path(value).resolve(),required=True)
 p.add_argument('--prepare-only',action='store_true');a=p.parse_args();prepare(a.work,a.raw,a.base,a.sdk,a.libbpf)
 if not a.prepare_only:
  for label,out in [('observed','receipt-observed'),('priced-1','priced-1'),('priced-2','priced-2')]:
   subprocess.run(['python3',str(ROOT/'tools/rt.py'),'run','--plan',str(a.work/(label+'-plan.json')),'--work',str(a.work/out),'--out',str(a.raw/out),'--guest-jobs','1'],cwd=ROOT,check=True)

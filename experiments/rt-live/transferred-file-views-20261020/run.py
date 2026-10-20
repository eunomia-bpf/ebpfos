#!/usr/bin/env python3
"""Run freshly transferred file state under retained process versions."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--base',type=Path,default=Path('results/rt-orphan-views-20261020-01'))
p.add_argument('--work',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--runs',nargs='+',choices=['receipt-observed','priced-1','priced-2'],default=['receipt-observed','priced-1','priced-2'])
p.add_argument('--tag',default='')
a=p.parse_args();w,r=a.work.resolve(),a.out.resolve()
w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
here=Path(__file__).resolve().parent

def run(label,argv):
    argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True)
    (r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()))
    print(label,q.returncode,q.stdout[-800:],q.stderr[-1800:],flush=True);q.check_returncode()

build=json.loads(gzip.decompress(Path('results/rt-page-reader-views-20261020-01/application-build-command.json.gz').read_bytes()))['argv']
build[build.index('-o')+1]=str(w/'application')
build += [str(here/'application.c'),'-Wl,--wrap=main']
run('application-build',build)
retained=list(build);retained[retained.index('-o')+1]=str(w/'retained-application');retained[retained.index(str(here/'application.c'))]=str(here.parent/'orphan-views-20261020/application.c')
run('retained-application-build',retained)
run('reader-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static',here/'reader.c','-Wl,--wrap=execv','-Wl,--wrap=main','-o',w/'reader'])
run('retained-reader-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static',here.parent/'orphan-views-20261020/reader.c','-Wl,--wrap=execv','-Wl,--wrap=main','-o',w/'retained-reader'])
for previous,label in [('sealed-file-views-20261020','seal'),('resized-file-views-20261020','resize'),('punched-file-views-20261020','punch'),('forked-file-views-20261020','fork'),('exec-file-views-20261020','exec'),('permission-file-views-20261020','permission'),('detached-views-20261020','detached'),('orphan-views-20261020','orphan')]:
    extract=w/('retained-'+label+'-report.csv')
    run('retained-'+label+'-report',['python3',here.parent/previous/'report.py','--out',extract])
    same=extract.read_bytes()==(here.parent/previous/'results.csv').read_bytes()
    receipt=r/('retained-'+label+'-report-command.json.gz')
    value=json.loads(gzip.decompress(receipt.read_bytes()));value['equal']=same
    receipt.write_bytes(gzip.compress(json.dumps(value).encode()));assert same
setup='/bin/busybox mkdir /transfer-files && /bin/busybox chgrp 603 /transfer-files && /bin/busybox chmod 2770 /transfer-files && /bin/busybox dd if=/dev/zero of=/transfer-stages bs=8192 count=1 2>/dev/null && /bin/busybox chgrp 603 /transfer-stages && /bin/busybox chmod 0660 /transfer-stages'
setup+=' && echo sequence,slot,pid,pgrp,uid,creator,device,inode,checks,errors > /output/transfer-participants.csv && /bin/busybox chgrp 603 /output/transfer-participants.csv && /bin/busybox chmod 0620 /output/transfer-participants.csv'
for label in a.runs:
    name=label+a.tag
    plan=json.loads(gzip.decompress((a.base/label/'plan.json.gz').read_bytes()))
    plan['files']['sqlite-app']=str(w/'application')
    plan['files']['sqlite3']=plan['files']['shared-test']=str(w/'reader')
    plan['native']=setup+'\n'+plan['native'].rstrip()+' && /shared-test --transfer-audit > /output/transfer-audit.csv\n'
    commands=[json.loads(line)for line in Path(plan['sessions'][0]['commands']).read_text().splitlines()]
    commands[0]['argv'][-1]+=' && '+setup
    i=next(i for i,c in enumerate(commands)if c.get('argv')==['/shared-test','--orphan-audit'])
    commands.insert(i+1,dict(op='exec',argv=['/shared-test','--transfer-audit'],stdout='/output/transfer-audit.csv'))
    path=w/(name+'-commands.jsonl');path.write_text(''.join(json.dumps(v)+'\n'for v in commands))
    (r/(name+'-commands.jsonl.gz')).write_bytes(gzip.compress(path.read_bytes()))
    plan['sessions'][0]['commands']=str(path)
    plan['compare'] += [dict(native=n,compiled=n)for n in ['transfer-audit.csv']]
    path=w/(name+'-plan.json');path.write_text(json.dumps(plan,indent=2))
    run(name,['python3','tools/rt.py','run','--plan',path,'--work',w/name,'--out',r/name,'--guest-jobs','1'])

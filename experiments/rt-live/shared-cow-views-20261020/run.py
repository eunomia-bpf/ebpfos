#!/usr/bin/env python3
"""Extend retained two-view plans with shared private-copy checks."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess


def main():
    p=argparse.ArgumentParser()
    for name in ('base','work','out'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();w,r=a.work.resolve(),a.out.resolve()
    w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
    here=Path(__file__).resolve().parent
    def run(label,argv):
        argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True)
        (r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(
            argv=argv,rc=q.returncode,stdout=q.stdout.decode(errors='replace'),
            stderr=q.stderr.decode(errors='replace'))).encode()))
        print(label,q.returncode,q.stdout.decode(errors='replace'),q.stderr.decode(errors='replace')[-1800:],flush=True)
        q.check_returncode()
    run('reader-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static',
        here/'reader.c','-Wl,--wrap=execv','-Wl,--wrap=main','-o',w/'reader'])
    setup='echo sequence,slot,pid,pgrp,uid,checks,errors > /output/cow-writes.csv && /bin/busybox chgrp 603 /output/cow-writes.csv && /bin/busybox chmod 0620 /output/cow-writes.csv'
    for label in ('receipt-observed','priced-1','priced-2'):
        plan=json.loads(gzip.decompress((a.base/label/'plan.json.gz').read_bytes()))
        plan['files']['sqlite3']=plan['files']['shared-test']=str(w/'reader')
        plan['native']=setup+'\n'+plan['native'].rstrip()+' && /shared-test --cow-audit > /output/cow-audit.csv\n'
        commands=[json.loads(line)for line in Path(plan['sessions'][0]['commands']).read_text().splitlines()]
        commands[0]['argv'][-1]+=' && '+setup
        i=next(i for i,c in enumerate(commands)if c.get('argv')==['/shared-test','--hole-audit'])
        commands.insert(i+1,dict(op='exec',argv=['/shared-test','--cow-audit'],stdout='/output/cow-audit.csv'))
        path=w/(label+'-commands.jsonl');path.write_text(''.join(json.dumps(v)+'\n'for v in commands))
        plan['sessions'][0]['commands']=str(path)
        plan['compare'].append(dict(native='cow-audit.csv',compiled='cow-audit.csv'))
        path=w/(label+'-plan.json');path.write_text(json.dumps(plan,indent=2))
        run(label,['python3','tools/rt.py','run','--plan',path,'--work',w/(label+'-refill'),'--out',r/(label+'-refill'),'--guest-jobs','1'])

    final=r/'final';final.mkdir(exist_ok=True)
    for label in ('receipt-observed','priced-1','priced-2'):
        path=final/label
        if not path.exists():path.symlink_to('../'+label+'-refill',target_is_directory=True)
    run('advice-diagnostic',['python3',here/'advice_run.py','--base',a.base,'--work',w/'advice','--out',r/'advice'])

if __name__=='__main__':main()

#!/usr/bin/env python3
"""Diagnose the observed advice failure after all pricing boots finish."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
for name in ('base','work','out'):p.add_argument('--'+name,type=Path,required=True)
a=p.parse_args();w,r=a.work.resolve(),a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True)
 (r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout.decode(errors='replace'),stderr=q.stderr.decode(errors='replace'))).encode()))
 print(label,q.returncode,q.stdout.decode(errors='replace'),q.stderr.decode(errors='replace')[-1200:],flush=True);q.check_returncode()
run('build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static',Path(__file__).with_name('advice.c'),'-o',w/'advice-check'])
base=json.loads(gzip.decompress((a.base/'receipt-observed/plan.json.gz').read_bytes()))
commands=w/'commands.jsonl';commands.write_text(json.dumps(dict(op='exec',argv=['/advice-check'],native_stdout='advice.csv',stdout='/output/advice.csv'))+'\n')
session=dict(base['sessions'][0]);session.pop('environment',None);session.pop('_guest_catalog',None);session['commands']=str(commands)
plan={k:base[k]for k in ('image','controller','manager','task_manager')}
plan.update(files={k:base['files'][k]for k in ('controller','manager.o','task-manager.o')},sessions=[session],native='/advice-check > /output/advice.csv',compare=[dict(native='advice.csv',compiled='advice.csv')],memory_mib=2048)
plan['files']['advice-check']=str(w/'advice-check');path=w/'plan.json';path.write_text(json.dumps(plan,indent=2))
run('run',['python3','tools/rt.py','run','--plan',path,'--work',w/'guest','--out',r/'guest','--guest-jobs','1'])

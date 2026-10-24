#!/usr/bin/env python3
"""Retain component versions through successful exec after failed attempts."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
p.add_argument('--build-only',action='store_true');p.add_argument('--reuse-build',action='store_true');p.add_argument('--watch',action='store_true');p.add_argument('--prepared',type=Path);p.add_argument('--image',type=Path)
p.add_argument('--base',type=Path,default=Path('results/rt-pipe-pinned-pages-views-20261021-01'))
p.add_argument('--guest-work',type=Path,default=Path('/var/tmp/rt-credential-outputs-source-batches-20261022-01/guests'))
p.add_argument('--runs',nargs='+',choices=['receipt-observed','priced-1','priced-2'],default=['receipt-observed','priced-1','priced-2'])
a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent
def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True)
 (r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()))
 print(label,q.returncode,q.stdout[-200:],q.stderr[-400:],flush=True);q.check_returncode()
build=json.loads(gzip.decompress(Path('results/rt-distinct-components-20261018-01/groups-controller-build/controller.log.gz').read_bytes()).split(b'\n',1)[0])['argv']
inputs=json.loads(Path('.build/rt-credential-batches-20261020-01/runtime-inputs.json').read_text())
build=[('-I'+inputs['sdk']+v[v.index('/kernel-source/')+len('/kernel-source'):]if v.startswith('-I')and'/kernel-source/'in v else inputs['authority_load']if v.endswith('/field_authority_load.o')else inputs['authority']if v.endswith('/field_authority.o')else v)for v in build]
build[build.index('-o')+1]=str(w/'controller');build[build.index('-I/usr/lib/llvm-18/include')+1]=str(here.parent/'ondemand_switch.cpp')
if not a.reuse_build:run('controller-build',build)
if not a.reuse_build:run('probe-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-pthread',here/'probe.c','-o',w/'credential-probe'])
if a.build_only:raise SystemExit(0)
frozen=Path('.build/rt-recovery-retry-live-views-20261021-01').resolve()
getters=json.loads(Path('.build/rt-unicode-batches-20261020-01/credential-regression/functions.json').read_text());assert len(getters)==4 and all(row['status']=='emitted'for row in getters)
refused=json.loads(gzip.decompress((a.prepared or r/'functions.json.gz').read_bytes()));assert len(refused)==8 and all(row['status']!='emitted'for row in refused)
uid=['__x64_sys_getuid','__x64_sys_geteuid'];gid=['__x64_sys_getgid','__x64_sys_getegid'];names=uid+gid
catalog=w/'credential-arrivals.json';catalog.write_text(json.dumps(getters+refused))
for label in a.runs:
 plan=json.loads(gzip.decompress((a.base/label/'plan.json.gz').read_bytes()));plan['files']['controller']=str(w/'controller')
 if a.image:plan['image']=str(a.image.resolve())
 plan['files']['sqlite-app']=str(frozen/'application');plan['files']['sqlite3']=plan['files']['shared-test']=str(frozen/'reader');plan['files']['credential-probe']=str(w/'credential-probe')
 if a.watch:
  wrapper=w/'controller-watch';wrapper.write_text('#!/bin/sh\n/controller-real "$@" &\npid=$!\nwhile kill -0 "$pid" 2>/dev/null; do grep \'"errno":-\' /output/session-0/commands.jsonl > /dev/console; tail -n 1 /output/session-0/commands.jsonl > /dev/console; sleep 2; done\nwait "$pid"\n')
  wrapper.chmod(0o755);plan['controller']='controller-watch';plan['files']['controller-watch']=str(wrapper);plan['files']['controller-real']=str(w/'controller')
 original=[json.loads(v)for v in Path(plan['sessions'][0]['commands']).read_text().splitlines()];commands=[];positions={}
 for index,command in enumerate(original):
  commands.append(command)
  if index==6:
   stages=[('job_before',dict(op='job_status')),('uid',dict(op='link',functions=uid,catalog=str(catalog),require_all=True)),('probe_uid',dict(op='exec',argv=['/credential-probe'],native_stdout='credential-probe.csv',stdout='/output/credential-uid.csv')),('gid',dict(op='link',functions=gid+[v['function']for v in refused],catalog=str(catalog),require_all=False)),('probe_all',dict(op='exec',argv=['/credential-probe'],native_stdout='credential-probe.csv',stdout='/output/credential-all.csv')),('live',dict(op='status',lifetimes=True)),('unlink',dict(op='unlink',functions=names,require_all=True)),('rollback',dict(op='rollback')),('probe_restored',dict(op='exec',argv=['/credential-probe'],native_stdout='credential-probe.csv',stdout='/output/credential-restored.csv')),('job_after',dict(op='job_status')),('remove',dict(op='unlink',functions=names,require_all=True))]
   positions['before']=len(commands)-1
   for key,item in stages:positions[key]=len(commands);commands.append(item)
  if a.watch and index==11:commands.extend([dict(op='offer_view',history=0),dict(op='offer_view',history=0)])
  if index==10:positions['retire']=len(commands);commands.append(dict(op='retire',functions=names))
 path=w/(label+'-commands.jsonl');path.write_text(''.join(json.dumps(v)+'\n'for v in commands));plan['sessions'][0]['commands']=str(path)
 plan['native']+='\n/credential-probe > /output/credential-probe.csv\n'
 plan['compare'] += [dict(native='credential-probe.csv',compiled='credential-'+phase+'.csv')for phase in ['uid','all','restored']]
 (r/(label+'-insertions.json.gz')).write_bytes(gzip.compress(json.dumps(positions).encode()));(r/(label+'-commands.jsonl.gz')).write_bytes(gzip.compress(path.read_bytes()))
 path=w/(label+'-plan.json');path.write_text(json.dumps(plan,indent=2))
 run(label,['python3','tools/rt.py','run','--plan',path,'--work',a.guest_work.resolve()/label,'--out',r/label,'--guest-jobs','1'])

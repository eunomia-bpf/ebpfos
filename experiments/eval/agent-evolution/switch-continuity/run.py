#!/usr/bin/env python3
"""Measure unselected ordinary-call progress during real entry publication."""
from pathlib import Path
import argparse,datetime,gzip,json,shutil,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiments/rt-live'))
from component_run import guest
def packed(p,data):p.write_bytes(gzip.compress(data))
def prepare(dense=False):
 stem='switch-continuity'+('-dense'if dense else'');name='wk-'+stem+'-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build/wk-whole-kernel'/name;r=ROOT/'results'/name;w.mkdir();r.mkdir()
 s={'build':str(w),'raw':str(r),'dense':dense};state=ROOT/'.build/wk-whole-kernel'/(stem+'-current.json');state.write_text(json.dumps(s))
 packed(r/'plan.json.gz',json.dumps(dict(question='Does unselected ordinary mprotect progress continue during synchronous cold/hot/native-restoration requests?',clock='CLOCK_MONOTONIC',cpus=4,memory_mib=2048,worker_cpu=1,controller_cpu=0,worker_sleep_ns=0 if dense else 200000,requested_dense_period_ns=20000 if dense else 0,yield_every_pairs=32 if dense else 0,dense=dense,boots=2,copies=3,rounds=2,whole_image_credit=0,canonical_copies=0,verifier_changes=0)).encode())
 foundation=ROOT/'results/wk-agent-evolution-20261017T072943Z'
 for name in ['prepared-inputs.tar.gz','controller-source.tar.gz']:
  with tarfile.open(foundation/name)as archive:archive.extractall(w,filter='data')
 # Freeze the current parent controller (only its helpers are used).
 shutil.copyfile(HERE.parent/'controller.cpp',w/'source/experiments/eval/controller.cpp')
 src=w/'source/experiments/eval/switch-continuity';src.mkdir();shutil.copyfile(HERE/'controller.cpp',src/'controller.cpp')
 old=json.loads(gzip.decompress((foundation/'controller-final-build.json.gz').read_bytes()));old_root=str(foundation).replace('/results/','/.build/wk-whole-kernel/')
 argv=[x.replace(old_root,str(w))for x in old['argv']];argv[argv.index(str(w/'source/experiments/eval/controller.cpp'))]=str(src/'controller.cpp')
 result=subprocess.run(argv,capture_output=True,text=True);packed(r/'controller-build.json.gz',json.dumps(dict(argv=argv,rc=result.returncode,stdout=result.stdout,stderr=result.stderr)).encode());result.check_returncode()
 with tarfile.open(r/'prepared-inputs.tar.gz','w:gz')as archive:
  for name in ['controller','manager.o','inactive.o','active.o','original-fields.tsv','sites.json','export-results','field_authority.o','field_authority_load.o','libbpf.a']:archive.add(w/name,arcname=name)
 with tarfile.open(r/'controller-source.tar.gz','w:gz')as archive:
  for p in sorted((w/'source').rglob('*')):
   if p.is_file():archive.add(p,arcname=str(p.relative_to(w)))
 print(state,flush=True);return state
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--dense',action='store_true');p.add_argument('--state',type=Path);p.add_argument('--label');a=p.parse_args()
 if a.prepare:prepare(a.dense);return
 if a.dense:p.error('--dense applies to --prepare; execution mode is read from --state')
 if not a.state or not a.label:p.error('--state and --label required')
 s=json.loads(a.state.read_text());w=Path(s['build']);r=Path(s['raw']);files={n:w/f for n,f in [('controller','controller'),('manager.o','manager.o'),('inactive.o','inactive.o'),('active.o','active.o'),('fields.tsv','original-fields.tsv'),('sites.json','sites.json'),('export-results','export-results')]}
 guest(w/'guest',r,ROOT/'results/rt-context8459-20261016-01/execution-image/bzImage',files,'exec /controller '+('dense 'if s.get('dense')else'')+'> /output/controller.log 2>&1\n',a.label,memory_mib=2048,timeout_seconds=300)
 rc=int(gzip.decompress((r/a.label/'controller.rc.gz').read_bytes()));print('controller rc',rc,flush=True);print(gzip.decompress((r/a.label/'summary.json.gz').read_bytes()).decode(),flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()

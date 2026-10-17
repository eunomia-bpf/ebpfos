#!/usr/bin/env python3
"""Fresh ordinary-call controls with resident plain/routed original bodies."""
from pathlib import Path
import argparse,datetime,gzip,json,shutil,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiments/rt-live'))
from component_run import guest
def packed(p,data):p.write_bytes(gzip.compress(data))
def prepare():
 name='wk-call-cost-control-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build/wk-whole-kernel'/name;r=ROOT/'results'/name;w.mkdir();r.mkdir();state=ROOT/'.build/wk-whole-kernel/call-cost-control-current.json';state.write_text(json.dumps(dict(build=str(w),raw=str(r))))
 packed(r/'plan.json.gz',json.dumps(dict(question='How much do fresh whole mprotect calls vary between native,plain compiled original and routed original,relative to matching native-label sham controls?',clock='CLOCK_MONOTONIC',cpus=4,memory_mib=2048,controller_cpu=0,boots=4,copies=3,trials=63,forms=['plain-original','routed-original'],phases=['native-before','form','native-after'],canonical_copies=0,whole_image_credit=0,verifier_changes=0)).encode())
 foundation=ROOT/'results/wk-agent-evolution-20261017T072943Z'
 for name in ['prepared-inputs.tar.gz','controller-source.tar.gz']:
  with tarfile.open(foundation/name)as t:t.extractall(w,filter='data')
 shutil.copyfile(HERE.parent/'controller.cpp',w/'source/experiments/eval/controller.cpp');src=w/'source/experiments/eval/call-cost-control';src.mkdir();shutil.copyfile(HERE/'controller.cpp',src/'controller.cpp')
 old=json.loads(gzip.decompress((foundation/'controller-final-build.json.gz').read_bytes()));old_root=str(foundation).replace('/results/','/.build/wk-whole-kernel/');argv=[x.replace(old_root,str(w))for x in old['argv']];argv[argv.index(str(w/'source/experiments/eval/controller.cpp'))]=str(src/'controller.cpp')
 p=subprocess.run(argv,text=True,capture_output=True);packed(r/'controller-build.json.gz',json.dumps(dict(argv=argv,rc=p.returncode,stdout=p.stdout,stderr=p.stderr)).encode());p.check_returncode()
 with tarfile.open(r/'prepared-inputs.tar.gz','w:gz')as t:
  for name in ['controller','manager.o','original-component.o','inactive.o','original-fields.tsv','sites.json','export-results','field_authority.o','field_authority_load.o','libbpf.a']:t.add(w/name,arcname=name)
 with tarfile.open(r/'controller-source.tar.gz','w:gz')as t:
  for p in sorted((w/'source').rglob('*')):
   if p.is_file():t.add(p,arcname=str(p.relative_to(w)))
 print(state,flush=True)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--state',type=Path);p.add_argument('--label');p.add_argument('--sham',action='store_true');p.add_argument('--reverse',action='store_true');a=p.parse_args()
 if a.prepare:prepare();return
 if not a.state or not a.label:p.error('--state and --label required')
 s=json.loads(a.state.read_text());w=Path(s['build']);r=Path(s['raw']);files={n:w/f for n,f in [('controller','controller'),('manager.o','manager.o'),('original-component.o','original-component.o'),('inactive.o','inactive.o'),('fields.tsv','original-fields.tsv'),('sites.json','sites.json'),('export-results','export-results')]}
 mode='sham'if a.sham else'active';order='reverse'if a.reverse else'forward';guest(w/'guest',r,ROOT/'results/rt-context8459-20261016-01/execution-image/bzImage',files,f'exec /controller {mode} {order} > /output/controller.log 2>&1\n',a.label,memory_mib=2048,timeout_seconds=300)
 rc=int(gzip.decompress((r/a.label/'controller.rc.gz').read_bytes()));print('controller rc',rc,flush=True);print(gzip.decompress((r/a.label/'summary.json.gz').read_bytes()).decode(),flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()

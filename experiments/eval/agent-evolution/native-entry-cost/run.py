#!/usr/bin/env python3
"""Native syscall baseline before and after the existing task-entry substrate."""
from pathlib import Path
import argparse,datetime,gzip,json,shutil,subprocess,sys,tarfile,zipfile
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiments/rt-live'))
from component_run import guest
IMAGES={'original':ROOT/'results/rt-cpu-arrivals-20261017-01/execution-image/bzImage','task':ROOT/'results/rt-task-views-20261017-01/execution-image/bzImage'}
def packed(p,b):p.write_bytes(gzip.compress(b))
def prepare():
 name='wk-native-entry-cost-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build/wk-whole-kernel'/name;r=ROOT/'results'/name;w.mkdir();r.mkdir();state=ROOT/'.build/wk-whole-kernel/native-entry-cost-current.json';state.write_text(json.dumps(dict(build=str(w),raw=str(r))))
 packed(r/'plan.json.gz',json.dumps(dict(question='Native-only cost on preceding versus per-task-entry retained kernels; no BPF code selected',clock='CLOCK_MONOTONIC',order=['original-forward','task-forward','task-reverse','original-reverse'],query_batch_sizes=[1,16,256,4096],query_cases=4,alloc_policies=2,alloc_sizes=3,trials=31,cpus=4,memory_mib=2048,new_whole_image_credit=0,bpf_loads=0,task_selections=0)).encode())
 shutil.copyfile(HERE/'controller.cpp',w/'controller.cpp');z=zipfile.ZipFile(ROOT/'results/rt-placement-20261017-01/replay-inputs.zip');(w/'policies.c').write_bytes(z.read('experiments/rt-live/placement/policies.c'))
 commands=[['clang-18','-O2','-c',str(w/'policies.c'),'-o',str(w/'policies.o')],['clang++-18','-static','-O2','-std=c++17',str(w/'controller.cpp'),str(w/'policies.o'),'-o',str(w/'controller')]]
 for i,argv in enumerate(commands):
  p=subprocess.run(argv,capture_output=True,text=True);packed(r/f'build-{i}.json.gz',json.dumps(dict(argv=argv,rc=p.returncode,stdout=p.stdout,stderr=p.stderr)).encode());p.check_returncode()
 with tarfile.open(r/'prepared-inputs.tar.gz','w:gz')as t:
  for name in ['controller','controller.cpp','policies.c','policies.o']:t.add(w/name,arcname=name)
 print(state,flush=True)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--state',type=Path);p.add_argument('--label');p.add_argument('--image',choices=list(IMAGES));p.add_argument('--reverse',action='store_true');a=p.parse_args()
 if a.prepare:prepare();return
 if not a.state or not a.label or not a.image:p.error('--state, --label and --image required')
 s=json.loads(a.state.read_text());w=Path(s['build']);r=Path(s['raw']);mode='reverse'if a.reverse else'forward'
 guest(w/'guest',r,IMAGES[a.image],{'controller':w/'controller'},f'/controller {mode} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n',a.label,memory_mib=2048,timeout_seconds=180)
 rc=int(gzip.decompress((r/a.label/'controller.rc.gz').read_bytes()));print('controller rc',rc,flush=True)
 if(r/a.label/'summary.json.gz').exists():print(gzip.decompress((r/a.label/'summary.json.gz').read_bytes()).decode(),flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()

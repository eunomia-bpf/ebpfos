#!/usr/bin/env python3
"""Run matched BusyBox application baselines through existing verified task views."""
from pathlib import Path
import argparse,csv,datetime,gzip,hashlib,json,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/task-applications-current.json'
IMAGE=ROOT/'results/rt-task-sleeping-20261017-01/execution-image/bzImage'
ARMS=[('native-before','native','forward'),('compiled-forward','compiled','forward'),('compiled-reverse','compiled','reverse'),('native-after','native','reverse'),('counted','counted','forward')]
def packed(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data,mtime=0))
def prepare(resume=False):
 if resume:
  s=json.loads(STATE.read_text());w=Path(s['build']);raw=Path(s['raw'])
  if (raw/'build.json.gz').exists():
   saved=raw/('build-before-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.json.gz');saved.write_bytes((raw/'build.json.gz').read_bytes())
 else:
  name='wk-task-applications-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build'/name;raw=ROOT/'results'/name;w.mkdir();raw.mkdir()
  s=dict(build=str(w),raw=str(raw),phase='host preparation',image=str(IMAGE),image_sha256=hashlib.sha256(IMAGE.read_bytes()).hexdigest(),revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip());STATE.write_text(json.dumps(s))
 with zipfile.ZipFile(ROOT/'results/rt-task-derive-20261017-01/inputs.zip')as z:
  for n in z.namelist():
   if n.startswith('users/source/')or n.startswith('users/')and Path(n).suffix in ['.o','.fields']:
    p=w/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
  manifest=json.loads(z.read('users/task-components.json'))
 # Identical resident copies: same unmodified-source O2 target ELFs and fields.
 manifest=[manifest[1],manifest[1]];(w/'users/task-components.json').write_text(json.dumps(manifest))
 (w/'controller.cpp').write_bytes((HERE/'controller.cpp').read_bytes())
 sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07';source=w/'users/source/experiments/rt-live'
 argv=['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=16','-DRT_TASK_EXPORTS=16','-DRT_INDEPENDENT_OBJECTS',*['-I'+str(sdk/'kernel-source'/p)for p in ['include/uapi','tools/include','tools/lib']],'-I/usr/lib/llvm-18/include','-I'+str(source),str(w/'controller.cpp'),str(sdk/'tools/field_authority.o'),str(sdk/'tools/field_authority_load.o'),str(sdk/'libbpf/libbpf.a'),'-L/usr/lib/llvm-18/lib','-lLLVMSupport','-lLLVMDemangle','-lrt','-ldl','-lm','-lz','-lzstd','-ltinfo','-lxml2','-lelf','-lz','-lzstd','-o',str(w/'controller')]
 q=subprocess.run(argv,capture_output=True);packed(raw/'build.json.gz',json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr)
 if q.returncode:raise RuntimeError(q.stderr.decode()[-3000:])
 s.update(phase='prepared; zero new KVM verdicts');STATE.write_text(json.dumps(s))
 with(HERE/'inputs.csv').open('w')as f:
  q=csv.DictWriter(f,fieldnames=['role','path','bytes','sha256'],lineterminator='\n');q.writeheader()
  for role,p in [('execution image',IMAGE),('controller source',w/'controller.cpp'),('controller',w/'controller'),('manager',w/'users/task-manager.o'),('target manifest',w/'users/task-components.json')]:q.writerow(dict(role=role,path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
 with(HERE/'cases.csv').open('w')as f:
  q=csv.writer(f,lineterminator='\n');q.writerow(['case','actual_application','matched_input','groups','phases','repeats','timing_scope']);q.writerows([['file','BusyBox cp/cmp/tar/find','32768 ascending numeric lines',2,5,3,'fork/exec application wall; input setup and directory cleanup excluded'],['pipe','BusyBox cat/sort/sort/cmp pipeline','same32768 lines',2,5,3,'complete pipeline application wall'],['exec','100 BusyBox true execs in a shell','100 identical successful commands',2,5,3,'complete exec-loop application wall']])
 (HERE/'analysis.md').write_text(f'''# Matched real-application baselines for verified task views

Raw:`{raw.relative_to(ROOT)}/`. This follows the latest usefulness plan in`docs/user-instruction.md`:measure real file,pipe and exec applications before proposing further component changes. **Preparation only;no new KVM,admission,link or speedup claim.** [Inputs](inputs.csv),[actual applications and input sizes](cases.csv). The same frozen ten-export O2 task component is loaded twice as identical resident copies;this is unchanged-code overhead,not a new specialized policy or an evolution round. It does not claim replacement of the complete file/pipe/exec subsystems.

Two process groups run coexisting BusyBox workloads. Each boot interleaves native/copy0/native/copy1/native phases;the second compiled boot reverses resident-copy order. Two native-only boots retain the same labels and job/input structure. Jobs use one guest`CLOCK_MONOTONIC`reader,with actual TSC clocksource read before/after. Per-selection API spans are separate from application timers and are not a global pause bound. Each of3 application kinds has3 repetitions per phase/group:90 jobs per boot. A fifth counted boot is excluded from pricing and checks actual compiled-entry witnesses. All outputs,effects and native neighbors remain;regressions and copy variation are retained.

The ordinary RT task manager,all target ELFs/authority tables and source/header closure are restored from its pushed derive archive. No runtime,kernel,verifier,JIT,field permission or target-body change. The unchanged task image is`{s['image_sha256']}`,4 KVM CPUs/2,048MiB,inherited2048-subprogram ceiling versus upstream256 and1,000,000-instruction limit. Canonical IR/BTF/images remain read in place. Only the existing census and this scoped build are active.

This is the native/unchanged application baseline for the new usefulness direction. No bad proposals or keep/rollback decisions are invented;agent evolution on3–4 new no-hook targets and conflicting-policy per-process benefit remain subsequent work. Hook-based baselines apply when a selected policy has such a hook;these current syscall wrappers provide no scheduler-policy comparison. The stopped PoC8 attempt remains unaccepted. Raw outputs are compressed;published analysis and small CSVs precede retirement of generated inputs and older full scoped raw.
''')
 print(json.dumps(s),flush=True)

def run():
 s=json.loads(STATE.read_text());w=Path(s['build']);raw=Path(s['raw']);sys.path.insert(0,str(ROOT/'archive/experiments/rt-live'));from component_run import guest
 if (raw/'kvm').exists():raise RuntimeError('Actual arm receipts already exist; preserve the stopped attempt instead of overwriting or selecting a retry')
 files={p.name:p for p in(w/'users').iterdir()if p.is_file()and p.suffix in ['.o','.fields']};files.update({'task-components.json':w/'users/task-components.json','controller':w/'controller'})
 for label,mode,order in ARMS:
  launch=f'/bin/busybox --install -s /bin\n/controller {mode} {order} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
  packed(raw/(label+'-launch.sh.gz'),launch.encode());guest(w/label,raw/'kvm',IMAGE,files,launch,label,retire_staging=True,timeout_seconds=600)
  rc=gzip.decompress((raw/'kvm'/label/'controller.rc.gz').read_bytes()).strip();print(label,rc.decode(),flush=True)
  if rc!=b'0':raise RuntimeError(label+' controller failed; retain all actual output')
 s.update(phase='five KVM boots complete; extraction pending');STATE.write_text(json.dumps(s))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--prepare',action='store_true');g.add_argument('--rebuild',action='store_true');g.add_argument('--run',action='store_true');a=p.parse_args();prepare(a.rebuild)if a.prepare or a.rebuild else run()

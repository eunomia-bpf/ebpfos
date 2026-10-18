#!/usr/bin/env python3
"""Measure a guarded accounting optimization at its already-linked real entry."""
from pathlib import Path
import argparse,csv,datetime,gzip,json,os,shlex,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/accounting-agent-current.json';BUILD=ROOT/'.build/wk-accounting-agent-current'
IMAGE=ROOT/'results/rt-task-sleeping-20261017-01/execution-image/bzImage'
BASE=ROOT/'results/rt-catalog8459-20261016-01/artifacts/cputime_adjust'
OLD=ROOT/'results/wk-pipe-exec-global-20261018T010930Z/replay-inputs.zip'
def pack(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(v if isinstance(v,bytes)else json.dumps(v).encode(),mtime=0))
def command(raw,label,args,allow_failure=False):
 args=list(map(str,args));start=time.monotonic_ns();q=subprocess.run(args,cwd=ROOT,capture_output=True);elapsed=time.monotonic_ns()-start
 pack(raw/(label+'.json.gz'),json.dumps(dict(argv=args,rc=q.returncode,wall_ns=elapsed)).encode()+b'\n'+q.stdout+q.stderr)
 if q.returncode and not allow_failure:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-3500:])
 return q,elapsed
def table(name,rows):
 p=HERE/(name+'.csv')
 with p.open('w')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert p.stat().st_size<=1000000

def archive(raw):
 with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
  for p in sorted(BUILD.rglob('*')):
   if not p.is_file()or 'guests'in p.parts or '__pycache__'in p.parts:continue
   assert p.name not in ['vmlinux','bzImage'];z.write(p,str(p.relative_to(BUILD)))
  for p in HERE.iterdir():
   if p.suffix in ['.py','.cpp','.c']:z.write(p,'readers/'+p.name)
def prepare(resume=False):
 if resume:
  state=json.loads(STATE.read_text());raw=Path(state['raw']);pin=state['revision'];assert not(raw/'kvm').exists()
  old=raw/'composer-build.json.gz'
  if old.exists()and not(raw/'initial-composer-build.json.gz').exists():old.rename(raw/'initial-composer-build.json.gz')
 else:
  assert not STATE.exists()and not BUILD.exists(),'preserve previous scope'
  raw=ROOT/'results'/('wk-accounting-agent-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));raw.mkdir();BUILD.mkdir();pin=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
  state=dict(raw=str(raw),build=str(BUILD),revision=pin,image=str(IMAGE),phase='host preparation; no new execution claim');STATE.write_text(json.dumps(state))
  table('inputs',[dict(function='cputime_adjust',source=str(BASE.relative_to(ROOT)),existing_linked=True,proposal='checked high-half-zero unsigned divide; complete loop fallback',canonical_inputs_copied=0,KVM_calls=0)])
  (HERE/'analysis.md').write_text(f'''# Accounting agent loop: preparation\n\nRaw:`{raw.relative_to(ROOT)}/`. The already-linked cputime_adjust accounting component is the target;no scheduler policy is changed. The existing C++ LLVM restoring-division recognizer guards a scalar divide on actual high-half zero and nonzero divisor,retaining the complete original fallback and all source locks/writes. Prior [application accounting evidence](../usefulness/accounting-analysis.md) motivates this new live-entry trial;its timings are not reused. [Source inputs](inputs.csv). Zero new KVM result,benefit or linked name is claimed during preparation.\n\nThe recipe is fixed before execution:separate counted preflight must observe actual compiled entries in each application before pricing. One workload is the earlier100000-getrusage accounting benchmark with64 user arithmetic operations per snapshot and exact monotonic/normalized accounting checks;it is explicitly a benchmark,not an unmodified application. A second is unmodified BusyBox shell/time/true:50 timed external commands per job. Report them separately. Each has native/original/native/proposed/native phases,12 repetitions,reversed treatment order in a separate guest,native-only baseline and100 remaining jobs. Counted-only guests use2 repetitions/2 future jobs and cannot keep. Keep requires9/12 paired5% wins against both faster native neighbors and unchanged code,median5% gain,and100 future jobs repaying measured guest qualification. All remaining jobs actually run under the decision. No horizon/profile variant follows a rejection.\n\nCLOCK_MONOTONIC_RAW prices full application/syscall/request/qualification/round spans separately;CPU0 pinned,actual TSC required before/after. No existing sched_ext/struct_ops hook applies to accounting. This scope uses global native-entry activation;general per-process inner-function publication remains a separate ENOENT blocker. Kernel,image,budgets and compiler recognizer semantics stay unchanged. No full compiler epoch or canonical IR/BTF/image copy.\n''')
 # Exact small source/tool/static-link closure already used in the preceding study.
 with zipfile.ZipFile(OLD)as z:
  for n in z.namelist():
   if n.startswith(('source/','sdk/'))or n in ['image-link','field-relocate','entry-abi','entry-points','manager.o','observer.o']:
    p=BUILD/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n));
    if n in ['image-link','field-relocate','entry-abi','entry-points']:p.chmod(0o755)
 for name in ['controller.cpp','workload.c']:(BUILD/name).write_bytes((HERE/name).read_bytes())
 # Preserve the original relative includes,including the complete recognizer.
 for name in ['experiments/eval/usefulness/optimize.cpp','experiments/proto/archive/performance/sched-cputime-body-cost/shape.cpp','experiments/proto/archive/native-abi/sched-typed-set-binding/link.cpp']:
  p=BUILD/'source'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(['git','show',pin+':'+name]))
 sdk=BUILD/'sdk';source=BUILD/'source/experiments/rt-live';includes=['-I'+str(sdk/'kernel-source'/d)for d in ['include/uapi','tools/include','tools/lib']];defines=['-DRT_ENTRY_CAPACITY=16','-DRT_INDEPENDENT_OBJECTS']
 libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True));args=['clang++-18','-static','-O2','-std=c++17',*defines,*includes,'-I/usr/lib/llvm-18/include','-I'+str(source),BUILD/'controller.cpp',sdk/'tools/field_authority.o',sdk/'tools/field_authority_load.o',sdk/'libbpf/libbpf.a',*libs,'-lelf','-lz','-lzstd']
 if not resume:
  command(raw,'controller-build',args+['-o',BUILD/'controller']);command(raw,'counted-controller-build',args+['-DWK_APPLICATION_COUNTS','-o',BUILD/'controller-counted'])
  command(raw,'workload-build',['clang-18','-static','-O2','-Wall','-Wextra',BUILD/'workload.c','-o',BUILD/'accounting-workload'])
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True))
 command(raw,'composer-build',['clang++-18','-O2',*flags,'-std=c++17',*includes,BUILD/'source/experiments/eval/usefulness/optimize.cpp',sdk/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',BUILD/'compose'])
 source_image=ROOT/'results/rt-cpu-arrivals-20261017-01/execution-image/vmlinux'
 command(raw,'image-link',[BUILD/'image-link',BASE/'component-final.bc',source_image,IMAGE.with_name('vmlinux'),BUILD/'original.bc'])
 command(raw,'fields',[BUILD/'field-relocate',source_image,IMAGE.with_name('vmlinux'),BASE/'fields.tsv',BUILD/'fields.tsv',BUILD/'field-types.csv'])
 _,elapsed=command(raw,'compose',[BUILD/'compose',BUILD/'original.bc','cputime_adjust',BUILD/'proposed.bc'])
 (BUILD/'members').write_text('cputime_adjust\n')
 for v,n in [(0,'original'),(1,'proposed')]:
  command(raw,'opt-'+str(v),['opt-18','-passes=default<O2>',BUILD/(n+'.bc'),'-o',BUILD/f'v{v}.bc'])
  command(raw,'emit-'+str(v),['llc-18','-mtriple=bpf','-mcpu=v4','-O2','-filetype=obj',BUILD/f'v{v}.bc','-o',BUILD/f'v{v}.o'])
  command(raw,'entry-abi-'+str(v),[BUILD/'entry-abi',BUILD/f'v{v}.bc',IMAGE.with_name('vmlinux'),BUILD/'members',BUILD/f'abi-v{v}.json'])
 q,_=command(raw,'entry-site',[BUILD/'entry-points',IMAGE.with_name('vmlinux'),BUILD/'abi-v0.json',BUILD/'v0.o']);site=json.loads(q.stdout);assert len(site['entries'])==1 and site['entries'][0]['status']=='prepared',site;(BUILD/'site.json').write_bytes(q.stdout)
 (BUILD/'sample-plan.json').write_text(json.dumps([dict(function='cputime_adjust',slot=0,result_bits=0,scalar_differential=False)]))
 versions=subprocess.check_output(['clang-18','--version'])+subprocess.check_output(['llc-18','--version']);pack(raw/'compiler-versions.gz',versions)
 table('preparation',[dict(function='cputime_adjust',composition_wall_ns=elapsed,original_body_compiles=0,derived_emissions=2,original_entry_abi='pass',proposed_entry_abi='pass',entry_site='prepared',new_KVM_calls=0,new_linked_names=0)])
 archive(raw);state['phase']='prepared; counted preflight required before pricing';STATE.write_text(json.dumps(state));print(json.dumps(state),flush=True)
def run(target,arm):
 state=json.loads(STATE.read_text());raw=Path(state['raw']);label=target+'-'+arm;assert not(raw/'kvm'/label).exists(),'preserve actual arm'
 if arm in ['forward','reverse']:
  p=raw/'kvm'/(target+'-counted')/'application-counts.csv.gz';rows=list(csv.DictReader(gzip.decompress(p.read_bytes()).decode().splitlines()))
  assert int(gzip.decompress((p.parent/'controller.rc.gz').read_bytes()))==0
  for v in [1,2]:
   active=[r for r in rows if int(r['active_version'])==v];assert len(active)==2 and all(int(r['original_calls'if v==1 else'proposed_calls'])>0 for r in active),'no compiled application engagement'
 sys.path.insert(0,str(BUILD/'source/experiments/rt-live'));from component_run import guest
 files={n:BUILD/n for n in ['manager.o','observer.o','v0.o','v1.o','fields.tsv','site.json','sample-plan.json','accounting-workload']};files['controller']=BUILD/('controller-counted'if arm=='counted'else'controller')
 launch=f'/bin/busybox --install -s /bin\n/bin/busybox mkdir -p /tmp\n/controller {target} '+('native'if arm=='native'else'counted'if arm=='counted'else'active')+' '+('reverse'if arm=='reverse'else'forward')+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
 pack(raw/(label+'-launch.sh.gz'),launch.encode());begin=time.monotonic_ns();guest(BUILD/'guests'/label,raw/'kvm',IMAGE,files,launch,label,retire_staging=True,timeout_seconds=600)
 p=raw/'kvm'/label/'controller.rc.gz';rc=int(gzip.decompress(p.read_bytes()))if p.exists()else None;pack(raw/(label+'-attempt.json.gz'),dict(target=target,arm=arm,controller_rc=rc,host_guest_wall_ns=time.monotonic_ns()-begin));print(label,'rc',rc,flush=True)
 if rc!=0:raise SystemExit(1)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--resume-host',action='store_true');p.add_argument('--target',choices=['monitor','commands']);p.add_argument('--arm',choices=['native','forward','reverse','counted']);a=p.parse_args()
 if a.prepare or a.resume_host:prepare(a.resume_host)
 elif a.target and a.arm:run(a.target,a.arm)
 else:p.error('choose prepare or target/arm')

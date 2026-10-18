"""Prepare the shared task evolution client with explicit resident candidates."""
from pathlib import Path
from datetime import datetime,timezone
import csv,gzip,hashlib,json,shlex,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/framework-task-resident-evolution-current.json'
assert not STATE.exists(),'retain the first preparation attempt'
begin=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
raw=ROOT/'results'/('wk-framework-task-resident-evolution-'+stamp);raw.mkdir()
build=ROOT/'.build/wk-whole-kernel'/raw.name;build.mkdir()
revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
state=dict(raw=str(raw),build=str(build),revision=revision,phase='preparing; no KVM result')
STATE.write_text(json.dumps(state))
(HERE/'analysis.md').write_text('# Resident versions in the shared task evolution loop\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. Preparation only; no execution claim yet. Retained original/proposed dup3 bodies and the exact tar/steady workload are reused. This tests selecting both actual preflight candidates through the shared service, not re-offering either catalog each round. The fixed100-job horizon,5% gain and75% win fraction remain unchanged. Four KVM measurement arms, actual selected/peer engagement before pricing, reversed ordering and separate native oracles are required. Whole-image/closure and binding-only cost remain separate.\n')
with(HERE/'preparation.csv').open('w',newline='')as f:
 w=csv.DictWriter(f,fieldnames=['function','original_recompiles','derived_emissions','canonical_copies','KVM_calls'],lineterminator='\n');w.writeheader();w.writerow(dict(function='__x64_sys_dup3',original_recompiles=0,derived_emissions=0,canonical_copies=0,KVM_calls=0))
intake=[]
prior=ROOT/'results/wk-framework-task-file-20261018T122751Z/consumed-inputs.zip'
with zipfile.ZipFile(prior)as z:
 for name in ['v0.o','v1.o','fields.tsv','catalog-v0.json','catalog-v1.json','sample-plan.json','manager.o','observer.o','workload','plan.json']:
  data=z.read('build/'+name);(build/name).write_bytes(data)
  if name=='workload':(build/name).chmod(0o755)
  intake.append(dict(archive=str(prior.relative_to(ROOT)),member='build/'+name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
sdk=build/'sdk';sdk.mkdir()
with zipfile.ZipFile(ROOT/'results/rt-task-sleeping-20261017-01/inputs.zip')as z:
 for name in ['field_authority.o','field_authority_load.o','libbpf.a']:
  data=z.read('sdk/'+name);(sdk/name).write_bytes(data)
  intake.append(dict(archive='results/rt-task-sleeping-20261017-01/inputs.zip',member='sdk/'+name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
# Capture committed relative source layout and only this step's owned edits.
sources=build/'source'
names=subprocess.check_output(['git','ls-files','runtime','experiments/rt-live','tools/componentizer/idioms'],cwd=ROOT,text=True).splitlines()
for name in names:
 if Path(name).suffix not in ['.h','.cpp','.c']:continue
 data=subprocess.check_output(['git','show',revision+':'+name],cwd=ROOT)
 p=sources/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
for name in ['runtime/host/task_link_service.h','runtime/host/function_measure.cpp']:(sources/name).write_bytes((ROOT/name).read_bytes())
def command(label,args):
 args=list(map(str,args));started=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
 p=subprocess.run(args,cwd=ROOT,capture_output=True)
 (raw/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode,elapsed_ns=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-started,clock='CLOCK_MONOTONIC_RAW')).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
 if p.returncode:raise RuntimeError(label+': '+p.stderr.decode(errors='replace')[-2000:])
libraries=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
includes=['-I'+str(ROOT/'kernel'/d)for d in ['include/uapi','tools/include','tools/lib']]
command('controller-build',['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=1','-DRT_TASK_EXPORTS=32','-DRT_INDEPENDENT_OBJECTS',*includes,'-I/usr/lib/llvm-18/include',sources/'experiments/rt-live/ondemand_switch.cpp',sdk/'field_authority.o',sdk/'field_authority_load.o',sdk/'libbpf.a',*libraries,'-lelf','-lz','-lzstd','-o',build/'function-link'])
sys.path.insert(0,str(ROOT));from runtime.measurement_build import build_measurement
build_measurement(build,raw/'build',source=sources/'runtime/host')
plan=json.loads((build/'plan.json').read_text());plan['resident_versions']=True
(build/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(HERE/'plan.json').write_bytes((build/'plan.json').read_bytes())
elapsed=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-begin
(build/'known-cost.ns').write_text(str(elapsed)+'\n')
(raw/'setup.json.gz').write_bytes(gzip.compress(json.dumps(dict(elapsed_ns=elapsed,clock='CLOCK_MONOTONIC_RAW',scope='actual current archive intake/source capture/controller and measurement builds; historical input/image construction excluded')).encode(),mtime=0))
(raw/'archive-intake.json.gz').write_bytes(gzip.compress(json.dumps(intake).encode(),mtime=0))
image=ROOT/'results/rt-task-sleeping-20261017-01/execution-image/bzImage'
assert hashlib.sha256(image.read_bytes()).hexdigest()=='e927876bb64a685f7b684c922f89fd8d961f6200a964e8a1b18d7b36836f996f'
names=['v0.o','v1.o','fields.tsv','catalog-v0.json','catalog-v1.json','sample-plan.json','manager.o','observer.o','workload','plan.json','known-cost.ns','function-link','function-measure']
session=dict(image=str(image),files={name:str(build/name)for name in names},controller='function-link',manager='manager.o',catalog='catalog-v0.json',measurement='plan.json',count_environment=dict(RT_LINK_COUNT_PLAN='/sample-plan.json',RT_LINK_COUNT_OBJECT='/observer.o'),memory_mib=2048,timeout_seconds=600)
(HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n')
state.update(phase='prepared; counted preflight required',image=str(image));STATE.write_text(json.dumps(state));print(json.dumps(state),flush=True)

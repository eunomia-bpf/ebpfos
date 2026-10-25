"""Price one retained task view through the existing public rollback operation."""
from pathlib import Path
from datetime import datetime,timezone
import csv,gzip,hashlib,json,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/framework-task-resident-cost-current.json'
assert not STATE.exists(),'preserve the actual first attempt'
begin=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');raw=ROOT/'results'/('wk-framework-task-resident-cost-'+stamp);raw.mkdir()
build=ROOT/'.build/wk-whole-kernel'/raw.name;build.mkdir()
state=dict(raw=str(raw),build=str(build),revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),preparation_begin_ns=begin,phase='preparation; no execution claim');STATE.write_text(json.dumps(state))
(HERE/'analysis.md').write_text('# Resident task-view selection cost\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. Preparation only. The same already-linked dup3 body, authority, workload and controller as the file study;only the common measurement client changes. One cold link/unlink prepares an actual checked view;each subsequent compiled phase rolls back the last unlink. Twelve native/compiled/native rounds,4samples/1warmup,tar and8192-call syscall jobs,unselected same-argv native peer. Four real KVM arms are required;counted preflight precedes pricing. Timing source CLOCK_MONOTONIC_RAW. The reader must retain identical candidate bindings throughout andone actual cold load per resident boot. No proposal,agent keep decision,new compiler rule,verifier semantics,budget or closure claim. API selection cost is distinct from ordinary-call overhead,application work andisolated switching pause.\n')
old=ROOT/'results/wk-framework-task-file-20261018T122751Z/consumed-inputs.zip';intake=[]
with zipfile.ZipFile(old)as z:
 for name in ['v0.o','fields.tsv','function-link','manager.o','observer.o','sample-plan.json','workload','catalog-v0.json']:
  data=z.read('build/'+name);(build/name).write_bytes(data)
  if name in ['function-link','workload']:(build/name).chmod(0o755)
  intake.append(dict(member='build/'+name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),archive=str(old.relative_to(ROOT))))
sys.path.insert(0,str(ROOT));from runtime.measure.measurement_build import build_measurement
client=build_measurement(build,raw/'build')
plan=dict(scope='task',resident_reuse=True,native_peer=True,functions=['__x64_sys_dup3'],clock='CLOCK_MONOTONIC_RAW',rounds=12,samples=4,warmups=1,workloads=[dict(name=n,argv=['/workload',n,'@OUTPUT@'])for n in ['tar','pairs']])
(build/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(HERE/'plan.json').write_bytes((build/'plan.json').read_bytes())
image=ROOT/'results/rt-task-sleeping-20261017-01/execution-image/bzImage';assert hashlib.sha256(image.read_bytes()).hexdigest()=='e927876bb64a685f7b684c922f89fd8d961f6200a964e8a1b18d7b36836f996f'
names=['v0.o','fields.tsv','function-link','manager.o','observer.o','sample-plan.json','workload','catalog-v0.json','function-measure','plan.json']
session=dict(image=str(image),files={n:str(build/n)for n in names},controller='function-link',manager='manager.o',catalog='catalog-v0.json',measurement='plan.json',count_environment=dict(RT_LINK_COUNT_PLAN='/sample-plan.json',RT_LINK_COUNT_OBJECT='/observer.o'),memory_mib=2048,timeout_seconds=600)
(HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n')
(raw/'archive-intake.json.gz').write_bytes(gzip.compress(json.dumps(intake).encode(),mtime=0))
elapsed=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-begin
(raw/'setup.json.gz').write_bytes(gzip.compress(json.dumps(dict(elapsed_ns=elapsed,clock='CLOCK_MONOTONIC_RAW',scope='actual current intake/client-build/plan/image-readback preparation wall; historical construction excluded')).encode(),mtime=0))
with (HERE/'preparation.csv').open('w',newline='')as f:
 w=csv.DictWriter(f,lineterminator='\n',fieldnames=['function','original_compiles','emissions','canonical_copies','KVM_calls','mechanism']);w.writeheader();w.writerow(dict(function='__x64_sys_dup3',original_compiles=0,emissions=0,canonical_copies=0,KVM_calls=0,mechanism='existing public rollback of the last unlink; actual descriptor lease retained'))
state.update(image=str(image),phase='prepared; counted preflight required');STATE.write_text(json.dumps(state));print(json.dumps(state),flush=True)

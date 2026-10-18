"""Retain three newly linked real file bodies for common cost measurement."""
from pathlib import Path
from datetime import datetime, timezone
import csv,gzip,hashlib,json,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/named-file-costs-current.json'
assert not STATE.exists(),'preserve first actual attempt'
begin=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
raw=ROOT/'results'/('wk-named-file-costs-'+stamp);raw.mkdir()
build=ROOT/'.build/wk-whole-kernel'/raw.name;build.mkdir()
state=dict(raw=str(raw),build=str(build),phase='preparation; no KVM result')
STATE.write_text(json.dumps(state))
(HERE/'analysis.md').write_text('# Costs for three newly linked file entries\n\nRaw:`'+str(raw.relative_to(ROOT))+'/`. Preparation only;no KVM cost orbenefit claim. Real unchanged read_null/write_full/write_null bodies are retained from RT’s112-entry replay. Native-before,counted,probe-free priced andnative-after use the common named global measurement service;four native/compiled/native rounds,4samples/1warmup andidentical CLOCK_MONOTONIC_RAW inputs. Three8192-call syscall windows andunmodified BusyBox dd of8MiB from/dev/zero to/dev/null stay separate. No proposal,per-process selection oragent keep claim. Canonical IR/BTF/image are borrowed in place;no OS body is recompiled.\n')
intake=[]
def retain(path,name):
 data=Path(path).read_bytes();(build/name).write_bytes(data)
 intake.append(dict(source=str(path),destination=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
rt=ROOT/'.build/rt-file-entry-20261018-02'
records=json.loads(gzip.decompress((ROOT/'results/rt-file-entry-20261018-02/after/prepared.json.gz').read_bytes()))
names=['read_null','write_full','write_null'];catalog=[]
for name in names:
 row=next(r for r in records if r['function']==name)
 retain(row['object'],name+'.o');retain(row['fields'],name+'.tsv')
 catalog.append(dict(function=name,module=row['module'],status='emitted',object='/'+name+'.o',fields='/'+name+'.tsv',site=row['site']))
for path,name in [(rt/'runtime/runtime-build/controller','function-link'),(rt/'runtime/runtime-build/function_entries.bpf.o','manager.o'),(rt/'runtime/sample-observer.o','observer.o')]:retain(path,name)
(build/'function-link').chmod(0o755)
archive=ROOT/'results/wk-framework-task-resident-evolution-20261018T133223Z/consumed-inputs.zip'
with zipfile.ZipFile(archive)as z:data=z.read('build/function-measure')
(build/'function-measure').write_bytes(data);(build/'function-measure').chmod(0o755)
intake.append(dict(source=str(archive)+':build/function-measure',destination='function-measure',bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
argv=['clang-18','-static','-O2','-Wall','-Wextra',str(HERE/'workload.c'),'-o',str(build/'workload')]
p=subprocess.run(argv,capture_output=True)
(raw/'workload-build.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr,mtime=0));p.check_returncode()
(build/'catalog.json').write_text(json.dumps(catalog))
(build/'sample-plan.json').write_text(json.dumps([dict(function=name,slot=i,result_bits=64,scalar_differential=False)for i,name in enumerate(names)]))
plan=dict(functions=names,clock='CLOCK_MONOTONIC_RAW',rounds=4,samples=4,warmups=1,workloads=[dict(name=n,argv=['/workload',n,'@OUTPUT@'])for n in names+['dd']])
(build/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(HERE/'plan.json').write_bytes((build/'plan.json').read_bytes())
image=ROOT/'results/rt-file-growth-20261018-01/execution-image/bzImage'
assert hashlib.sha256(image.read_bytes()).hexdigest()=='3d95e1249585bbca18e57c969cce8fa9687302404af4ab69c64b2ad4f2d15f2b'
session=dict(image=str(image),files={p.name:str(p)for p in build.iterdir()if p.is_file()},controller='function-link',manager='manager.o',catalog='catalog.json',measurement='plan.json',count_environment=dict(RT_LINK_COUNT_PLAN='/sample-plan.json',RT_LINK_COUNT_OBJECT='/observer.o'),memory_mib=2048,timeout_seconds=300)
(HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n')
with(HERE/'inputs.csv').open('w',newline='')as f:
 w=csv.DictWriter(f,fieldnames=list(intake[0]),lineterminator='\n');w.writeheader();w.writerows(intake)
elapsed=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-begin
with(HERE/'preparation.csv').open('w',newline='')as f:
 w=csv.DictWriter(f,fieldnames=['retained_originals','OS_recompiles','canonical_copies','KVM_calls','current_setup_ns','clock'],lineterminator='\n');w.writeheader();w.writerow(dict(retained_originals=3,OS_recompiles=0,canonical_copies=0,KVM_calls=0,current_setup_ns=elapsed,clock='CLOCK_MONOTONIC_RAW'))
(raw/'setup.json.gz').write_bytes(gzip.compress(json.dumps(dict(elapsed_ns=elapsed,clock='CLOCK_MONOTONIC_RAW',scope='current derived intake/workload build/plan/image readback; historical source/compiler/runtime/image work excluded')).encode(),mtime=0))
state.update(image=str(image),phase='prepared; four KVM arms pending');STATE.write_text(json.dumps(state));print(json.dumps(state),flush=True)

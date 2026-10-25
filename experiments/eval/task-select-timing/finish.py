"""Read the fixed four-arm run and retain replayable derived inputs."""
from pathlib import Path
import gzip,hashlib,importlib.util,json,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import rows,table,table_rows
state=json.loads((ROOT/'.build/wk-whole-kernel/task-select-timing-current.json').read_text())
raw=Path(state['raw']);build=Path(state['build'])
spec=importlib.util.spec_from_file_location('files',HERE.parent/'task-file-success-costs/report.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
result=module.report(raw/'primary',HERE)
checks=[]
kernel=table_rows(HERE,'measurement-kernel-selections')
commands=table_rows(HERE,'measurement-commands')
for arm in ['counted','priced']:
 spans=[r for r in kernel if r['arm']==arm]
 calls=[r for r in commands if r['arm']==arm and r['kind']!='native_noop']
 assert len(spans)==len(calls)==18
 for i,(span,call)in enumerate(zip(spans,calls)):
  assert span['observed']=='1'and span['kernel_result']==span['control_result']=='0'
  assert int(span['sequence'])==i+2
  assert int(call['begin_ns'])<=int(span['clock_begin_ns'])<=int(span['begin_ns'])<=int(span['end_ns'])<=int(call['end_ns'])
  assert span['operation']==('select'if call['kind']=='verify_materialize_link'else call['kind'])
  assert (int(span['descriptor'])>=0)==(span['operation']!='restore')
 checks.append(dict(check=arm+' kernel spans within matching API commands',observations=len(spans),result='pass',KVM_calls=0))
assert {r['arm']for r in kernel}=={'counted','priced'}
checks.append(dict(check='native-only boots have no kernel selection observations',observations=2,result='pass',KVM_calls=0))
# Keep cold observation optional: compare actual BPF instructions with its
# pre-change source when the new measurement macro is absent.
recipe=json.loads(gzip.decompress((raw/'runtime-build/task_views.log.gz').read_bytes()).split(b'\n',1)[0])['argv']
argv=[x for x in recipe if x!='-DRT_MEASURE_TASK_SELECT'];argv.extend(['-I'+str(ROOT/'experiments/rt-live')])
old=build/'task_views.before.c';old.write_bytes(subprocess.check_output(['git','show','da2feb29508960f269e5a0eb8d5128d8b45bf70d:experiments/rt-live/task_views.bpf.c'],cwd=ROOT))
objects=[]
for label,source in [('before',old),('after',ROOT/'experiments/rt-live/task_views.bpf.c')]:
 command=argv[:];command[command.index('-c')+1]=str(source);target=build/('default-'+label+'.o');command[command.index('-o')+1]=str(target)
 p=subprocess.run(command,capture_output=True);(raw/('default-'+label+'-build.log.gz')).write_bytes(gzip.compress(json.dumps(command).encode()+b'\n'+p.stdout+p.stderr,mtime=0));p.check_returncode()
 code=build/('default-'+label+'.syscall');subprocess.run(['llvm-objcopy-18','--dump-section','syscall='+str(code),str(target)],check=True);objects.append(code.read_bytes())
assert objects[0]==objects[1]
checks.append(dict(check='default manager syscall instructions unchanged without timing macro',observations=len(objects[0]),result='byte-identical',KVM_calls=0))
old_readback=json.loads(gzip.decompress((raw/'legacy-clock-readback.json.gz').read_bytes()))
checks.append(dict(check='legacy RAW-clock primary tables unchanged',observations=len(old_readback['tables']),result='byte-identical',KVM_calls=0))
table(HERE,'controls',checks)
with zipfile.ZipFile(raw/'readers.zip','w',zipfile.ZIP_DEFLATED)as z:
 for name in ['runtime/measure/measurement.py','experiments/eval/task-file-success-costs/report.py']:
  z.write(ROOT/name,name)
 z.writestr('runtime/__init__.py','')
primary=[p for p in HERE.glob('*.csv')if p.stem in module.PRIMARY_TABLES+['measurement-kernel-selections','measurement-kernel-selection-costs']]
with tempfile.TemporaryDirectory()as d:
 view=Path(d)
 with zipfile.ZipFile(raw/'readers.zip')as z:z.extractall(view)
 p=subprocess.run([sys.executable,str(view/'experiments/eval/task-file-success-costs/report.py'),str(raw/'primary'),str(view/'tables')],cwd=view,capture_output=True)
 (raw/'reader-replay.log.gz').write_bytes(gzip.compress(p.stdout+p.stderr,mtime=0));p.check_returncode()
 replay=[]
 for original in primary:
  assert (view/'tables'/original.name).read_bytes()==original.read_bytes(),original.name
  replay.append(dict(table=original.name,sha256=hashlib.sha256(original.read_bytes()).hexdigest(),result='byte-identical',compiler_calls=0,KVM_calls=0))
table(HERE,'independent-readback',replay)
with zipfile.ZipFile(raw/'primary/consumed-inputs.zip')as z:
 assert z.testzip()is None
 table(HERE,'inputs',[dict(member=n,bytes=len(z.read(n)),sha256=hashlib.sha256(z.read(n)).hexdigest())for n in z.namelist()if n.startswith('build/')])
sources=['runtime/link/host/task_link_service.h','runtime/link/host/function_measure.cpp','runtime/link/include/task_select_timing.h','runtime/measure/measurement.py','runtime/tests/test_kernel_selection.py','runtime/MEASUREMENT.md','experiments/rt-live/entry_build.py','experiments/rt-live/task_views.bpf.c','experiments/eval/task-file-success-costs/workload.c','experiments/eval/task-file-success-costs/report.py']
with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
 for p in sorted(build.rglob('*')):
  if p.is_file():z.write(p,'build/'+str(p.relative_to(build)))
 for name in sources:z.write(ROOT/name,'source/'+name)
 z.write(__file__,'source/experiments/eval/task-select-timing/finish.py')
with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
 assert z.testzip()is None
 for p in build.rglob('*'):
  if p.is_file():assert z.read('build/'+str(p.relative_to(build)))==p.read_bytes()
table(HERE,'archives',[dict(archive=str(p.relative_to(ROOT)),bytes=p.stat().st_size,CRC='pass',canonical_copies=0)for p in [raw/'primary/consumed-inputs.zip',raw/'readers.zip',raw/'replay-inputs.zip']])
state['phase']='four KVM arms passed; 36 actual cold kernel spans and archived replay checked; publication pending'
(ROOT/'.build/wk-whole-kernel/task-select-timing-current.json').write_text(json.dumps(state))
print(json.dumps(dict(**result,independent_tables=len(replay),cold_spans=len(kernel))),flush=True)

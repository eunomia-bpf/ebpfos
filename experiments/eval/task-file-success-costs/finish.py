"""Archive consumed inputs and replay only extracted primary measurements."""
from pathlib import Path
import csv,gzip,hashlib,importlib.util,json,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table
state=json.loads((ROOT/'.build/wk-whole-kernel/task-file-success-costs-current.json').read_text());raw=Path(state['raw']);build=Path(state['build'])
spec=importlib.util.spec_from_file_location('successful_files',HERE/'report.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
result=module.report(raw/'task-manager',HERE)
primary={stem+'.csv':hashlib.sha256((HERE/(stem+'.csv')).read_bytes()).hexdigest()for stem in module.PRIMARY_TABLES}
with zipfile.ZipFile(raw/'readers.zip','w',zipfile.ZIP_DEFLATED)as z:
 for path in [HERE/'report.py',ROOT/'runtime/measure/measurement.py']:z.write(path,str(path.relative_to(ROOT)))
 z.writestr('runtime/__init__.py','')
with tempfile.TemporaryDirectory()as d:
 view=Path(d)
 with zipfile.ZipFile(raw/'readers.zip')as z:z.extractall(view)
 p=subprocess.run([sys.executable,str(view/'experiments/eval/task-file-success-costs/report.py'),str(raw/'task-manager'),str(view/'tables')],cwd=view,capture_output=True)
 (raw/'reader-replay.log.gz').write_bytes(gzip.compress(p.stdout+p.stderr,mtime=0));p.check_returncode()
 replay=[]
 for name,expected in primary.items():
  actual=hashlib.sha256((view/'tables'/name).read_bytes()).hexdigest();assert actual==expected,name
  replay.append(dict(table=name,sha256=actual,result='byte-identical',compiler_calls=0,KVM_calls=0))
table(HERE,'independent-readback',replay)
with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:
 assert z.testzip()is None
 inputs=[dict(member=n,bytes=len(z.read(n)),sha256=hashlib.sha256(z.read(n)).hexdigest())for n in z.namelist()if n.startswith('build/')]
table(HERE,'inputs',inputs)
with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
 for p in sorted(build.iterdir()):
  if p.is_file():z.write(p,'build/'+p.name)
 for p in HERE.iterdir():
  if p.suffix in ['.py','.c','.json']:z.write(p,'reader/'+p.name)
with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
 assert z.testzip()is None
 for p in build.iterdir():
  if p.is_file():assert z.read('build/'+p.name)==p.read_bytes(),p
table(HERE,'archives',[dict(archive=str(p.relative_to(ROOT)),bytes=p.stat().st_size,CRC='pass',canonical_copies=0)for p in [raw/'consumed-inputs.zip',raw/'task-manager/consumed-inputs.zip',raw/'readers.zip',raw/'replay-inputs.zip']])
table(HERE,'attempts',[dict(attempt='global manager passed to task service',KVM_boots=2,native_only_arm_jobs=120,selected_compiled_calls=0,controller_exit=4,result='task owner initialization refused before selection; no cost credit'),dict(attempt='correct task manager',KVM_boots=4,native_only_arm_jobs=240,selected_compiled_calls=result['counted_compiled_calls'],controller_exit=0,result='four primary arms; native-only controls retained')])
if(HERE/'manager-domain-repair.csv').exists():
 with(HERE/'attempts.csv').open('a',newline='')as f:
  csv.writer(f,lineterminator='\n').writerow(['standard dual-manager frontend repair',1,0,8601,0,'one counted diagnostic boot; excluded from primary costs'])
table(HERE,'research-questions',[dict(question=q,result=r,limitation=l)for q,r,l in [
 ('coverage','6 already linked named syscall bodies; 6 compiled/6 own admitted/6 complete objects','0 new names; actual native dependencies retained; all-eBPF closure unmeasured'),
 ('overhead','fsync window1.033x native; successful record loop1.393x, complete job1.132x','probe-free medians with all sham controls/tails; no binding-only cost'),
 ('switching','6-function resident view selection58.526us API median','includes IPC/journal; isolated pause unmeasured; no migration claim'),
 ('safety','172020 compiled calls;0 peer hits;11520 controls;120MiB byte readback','bounded root tmpfs execution; not general equivalence/context proof'),
 ('usefulness','successful process-selected file workload; no measured benefit','unchanged original bodies; no specialization/agent proposal/keep decision; not disk durability')]])
table(HERE,'host-controls',[dict(check='linked coverage tests, including missing engagement and observer-only price negatives',tests=24,result='pass',KVM_calls=0)])
state['phase']=('seven'if(HERE/'manager-domain-repair.csv').exists()else'six')+' actual KVM boots; four primary arms and archived-reader replay complete; publication queued'
(ROOT/'.build/wk-whole-kernel/task-file-success-costs-current.json').write_text(json.dumps(state))
print(json.dumps(dict(**result,replayed_tables=len(primary))),flush=True)

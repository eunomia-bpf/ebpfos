"""Check the standard two-manager plan after the observed task refusal."""
from pathlib import Path
import csv,gzip,hashlib,json,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
state=json.loads((ROOT/'.build/wk-whole-kernel/task-file-success-costs-current.json').read_text());raw=Path(state['raw']);build=Path(state['build'])
plan=json.loads((build/'plan.json').read_text());plan.update(rounds=1,samples=1,warmups=0)
(build/'repair-plan.json').write_text(json.dumps(plan))
session=json.loads((HERE/'session.json').read_text());session.update(manager='manager.o',task_manager='task-manager.o',measurement='repair-plan.json')
session['files'].pop('plan.json');session['files']['repair-plan.json']=str(build/'repair-plan.json')
(raw/'manager-repair-session.json.gz').write_bytes(gzip.compress(json.dumps(session).encode(),mtime=0))
sys.path.insert(0,str(ROOT));from runtime.measure.measure import run_plan
from runtime.measure.measurement import rows,checked_task_measurement_boot,table
if not(raw/'manager-repair/kvm/counted/controller.rc.gz').exists():
 run_plan(session,HERE,build,raw/'manager-repair',arm='counted')
boot=raw/'manager-repair/kvm/counted';receipt=checked_task_measurement_boot(boot,plan)
active=[r for r in receipt['engagement']if r['linked']=='1']
for r in active:
 want=2+(64+int(r['function']=='__x64_sys_ftruncate')if r['workload']=='records'else 8192 if r['function']=='__x64_sys_fsync'else 0)
 assert int(r['compiled_entries'])==want,r
assert sum(int(r['compiled_entries'])for r in active)==8601
assert all(int(r['peer_compiled_entries'])==0 for r in receipt['engagement'])
checks=[]
for job in rows(boot/'measurement-jobs.csv.gz'):
 for suffix in ['', '-peer']:
  r=rows(boot/('job-'+job['job']+suffix+'-file-success.csv.gz'))[0]
  assert r['errors']=='0'and r['controls']=='12'
  checks.append(r)
table(HERE,'manager-domain-repair',[dict(KVM_boots=1,selected_jobs=6,peer_jobs=6,compiled_calls=8601,peer_compiled_calls=0,controls=sum(int(r['controls'])for r in checks),bytes_checked=sum(int(r['bytes_checked'])for r in checks),selected_manager='task-manager.o',global_manager_offered='manager.o',measurement_source_SHA256=hashlib.sha256((ROOT/'runtime/measure/measure.py').read_bytes()).hexdigest(),host_tests=7,scope='diagnostic common-frontend repair; outside primary cost cohort; all six real bodies unchanged')])
print('standard two-manager task plan passed;8601 compiled calls,0peer hits',flush=True)

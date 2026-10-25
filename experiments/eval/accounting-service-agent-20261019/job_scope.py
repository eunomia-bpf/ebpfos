"""Retain ambiguous PID-only data; freeze a job-interval counter cohort."""
from pathlib import Path
from collections import Counter
import gzip,hashlib,json,shutil,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
from runtime.measure.measurement import rows,table,table_rows
from runtime.measure.measurement_build import build_measurement
from run import checks
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked

def main():
 state_path=ROOT/'.build/wk-whole-kernel/accounting-service-current.json';state=json.loads(state_path.read_text());raw,work=Path(state['raw']),Path(state['build']);pilot=raw/'pid-reuse-control';assert not pilot.exists();begin=time.monotonic_ns()
 b=raw/'kvm/counted';jobs=rows(b/'measurement-jobs.csv.gz');summary=rows(b/'measurement-summary.csv.gz')[0];assert summary['errors']=='0'and summary['jobs']=='5504'
 for name in ['clock-before','clock-after']:assert gzip.decompress((b/(name+'.gz')).read_bytes()).strip()==b'tsc'
 assert gzip.decompress((b/'controller.rc.gz').read_bytes()).strip()==b'0'
 functional=checks(b);assert len(functional)==10504
 pids=Counter(r['pid']for r in jobs);assert len(pids)<len(jobs)
 native={r['pid']for r in jobs if r['linked']=='0'};selected={r['pid']for r in jobs if r['linked']=='1'}
 cpu=Counter()
 for r in rows(b/'server/call-counts.csv.gz'):cpu[r['version']]+=int(r['calls'])
 host=json.loads(gzip.decompress((raw/'counted-host.json.gz').read_bytes()));old=int(table_rows(HERE,'preparation')[0]['elapsed_ns']);session=json.loads((HERE/'session.json').read_text());pilot.mkdir()
 with zipfile.ZipFile(pilot/'intake-and-readers.zip','w',zipfile.ZIP_DEFLATED)as z:
  for p in HERE.iterdir():
   if p.is_file():z.write(p,p.name)
 for p in list(raw.iterdir()):
  if p.is_file()or p.name=='kvm':shutil.move(str(p),str(pilot/p.name))
 (pilot/'reader-error.log.gz').write_bytes(gzip.compress((ROOT/'.build/wk-whole-kernel/accounting-service-counted-compact-final.log').read_bytes(),mtime=0))
 table(HERE,'pid-reuse-control',[dict(jobs=len(jobs),unique_root_PIDs=len(pids),reused_identifiers=sum(v>1 for v in pids.values()),repeat_rows=len(jobs)-len(pids),selected_PIDs_also_used_by_native_rows=len(selected&native),service_processes_functionally_checked=len(functional),full_replies_checked=256*len(functional),compatibility_checks=17*len(functional),global_calls=json.dumps(cpu,sort_keys=True),host_elapsed_ns=host['elapsed_ns'],clock='CLOCK_MONOTONIC',pricing_credit=0,root_lifetime_attribution='refused;PID alone isambiguous')])
 table(HERE,'pid-reuse-functions',functional)
 attempts=table_rows(HERE,'attempts');attempts.append(dict(attempt='pid-reuse-control/counted',eligible=0,stage='counter attribution',results_marker=1,complete_marker=1,serial_bytes='retained compressed',host_elapsed_ns=host['elapsed_ns'],clock='CLOCK_MONOTONIC',charged_to_all_agent_trials_ns=host['elapsed_ns'],scope='real complete KVM andbounded IPC checks;77 reused identifiers;no per-lifetime engagement orpricing credit'));table(HERE,'attempts',attempts)
 measure=build_measurement(work/'job-measurement',raw/'measurement-build');session['files']['function-measure-real']=str(measure)
 plan=json.loads((HERE/'plan.json').read_text());plan['job_counts']=True;p=work/'job-plan.json';p.write_text(json.dumps(plan));session['files']['plan.json']=str(p);(HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 rebuild=time.monotonic_ns()-begin;cost=old+int(host['elapsed_ns'])+rebuild;known=work/'known-cost-job.ns';known.write_text(str(cost));session['files']['known-cost.ns']=str(known);(HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n')
 table(HERE,'inputs',[dict(name=n,path=str(p),bytes=Path(p).stat().st_size,sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())for n,p in session['files'].items()])
 table(HERE,'preparation',[dict(previous_intake_and_failed_export_ns=old,pid_reuse_control_host_ns=host['elapsed_ns'],counter_repair_readback_build_ns=rebuild,elapsed_ns=cost,clock='CLOCK_MONOTONIC',scope='all measured failed-control walls pluscurrent readback/client rebuild;untimed reasoning andprior RT source work excluded;lower bound',kernel_source_recompiles=0,new_source_variants=0,new_linked_names=0)])
 (raw/'job_scope.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0));(raw/'application-source.c.gz').write_bytes(gzip.compress((ROOT/'experiments/rt-live/shared-groups/application.c').read_bytes(),mtime=0));(raw/'job-count-controls.log.gz').write_bytes(gzip.compress((ROOT/'.build/wk-whole-kernel/job-count-all-tests.log').read_bytes(),mtime=0))
 p=HERE/'run.py';s=p.read_text().replace("work/'compact-runs'","work/'job-runs'");p.write_text(s)
 analysis=(HERE/'analysis.md').read_text()+'\nThe first complete compact control executes5504 primary/native sibling jobs andpasses10504 process-level IPC/fault checks:2689024 validated full replies and178568 compatibility checks. Its end-of-boot reader refuses77 reused root PIDs;PID-only counters cannot establish each lifetime. [Diagnostic](pid-reuse-control.csv). All '+f"{int(host['elapsed_ns'])/1e9:.3f}"+' s host wall ischarged;no engagement/pricing credit isgiven. Actual archives/inputs/error remain under `'+str(pilot.relative_to(ROOT))+'/`. The new common diagnostic reads before/after counter deltas aroundeach serial exec andits drained native sibling. It preserves CPU/PID total checks,version joins andnative/sibling zero-hit refusals;legacy ambiguous counters still refuse. Maps areonly read,not reset,andno operation isadded to ordinary component calls. Plan now declaresjob_counts before firstprimary KVM;all40 host controls pass. The new client andcounter header arefrozen withactual inputs.\n';(HERE/'analysis.md').write_text(analysis)
 table(HERE,'controls',[dict(suite='all shared measurement suites includingPID-reuse interval controls',tests=40,passed=40,scope='host diagnostics;new job-interval KVM protocol pending')])
 table(HERE,'progress',[dict(stage='PID-only counted control refused;job-interval cohort prepared',actual_KVM_attempts=2,eligible_KVM_boots=0,zero_KVM_staging_refusals=1,keeps=0,new_linked_names=0)])
 state['phase']='PID-only control retained/charged;job-interval cohort prepared';state_path.write_text(json.dumps(state))
 with locked(ROOT)as phase:submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()]+['runtime/link/host/function_measure.cpp','runtime/link/host/job_counts.h','runtime/measure/measurement.py','runtime/measure/measure.py','tests/test_runtime_task_measurement.py'],note='WK complete compact control has77 PID reuses;retain bounded functional results butrefuse lifetime attribution/pricing andcharge614.135s hostwall. Build minimalgeneric job-interval telemetry inshared measurement client;no RT lane wait,observer/kernel/limits unchanged. Forty host controls pass;actual new-protocol KVM pending.')
 print(json.dumps(dict(charged_ns=cost,functional_processes=len(functional),reused=sum(v>1 for v in pids.values()))),flush=True)
if __name__=='__main__':main()

"""Retain the timed-out full-table attempt; start a declared compact-output cohort."""
from pathlib import Path
import gzip,hashlib,json,shutil,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table,table_rows
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked

def main():
 state_path=ROOT/'.build/wk-whole-kernel/accounting-service-current.json';state=json.loads(state_path.read_text());raw,work=Path(state['raw']),Path(state['build']);pilot=raw/'full-table-pilot';assert not pilot.exists()
 host=json.loads(gzip.decompress((raw/'counted-host.json.gz').read_bytes()));assert host['clock']=='CLOCK_MONOTONIC'
 failure=(ROOT/'.build/wk-whole-kernel/accounting-service-counted.log').read_bytes();assert b'RuntimeError: counted guest incomplete'in failure
 serial=work/'runs/guests/counted-guest/serial.log';body=serial.read_bytes();assert b'RT_COMPONENT_RESULTS_BEGIN'in body and b'RT_COMPONENT_COMPLETE'not in body
 initial=int(table_rows(HERE,'preparation')[0]['elapsed_ns']);session=json.loads((HERE/'session.json').read_text());pilot.mkdir()
 with zipfile.ZipFile(pilot/'intake-and-readers.zip','w',zipfile.ZIP_DEFLATED)as z:
  for p in HERE.iterdir():
   if p.is_file():z.write(p,p.name)
 # Move the existing attempt without changing any receipt or relabeling its clock.
 for p in list(raw.iterdir()):
  if p!=pilot:shutil.move(str(p),str(pilot/p.name))
 (pilot/'driver-error.log.gz').write_bytes(gzip.compress(failure,mtime=0))
 begin=time.monotonic_ns();source=work/'groups-init.c';compact_source=work/'groups-init-compact.c';compact_source.write_text(source.read_text().replace('#include <grp.h>','#include <grp.h>\n#include <stdlib.h>').replace('argv[0]="/function-measure-real";','if(setenv("RT_MEASURE_COMPACT","1",1))return 103;argv[0]="/function-measure-real";'))
 commands=[['clang-18','-O2','-static','-Wall','-Wextra','-Werror',str(ROOT/'experiments/rt-live/shared-groups/application.c'),'-o',str(work/'group-app-compact')],['clang-18','-O2','-static','-Wall','-Wextra','-Werror',str(compact_source),'-o',str(work/'groups-init-compact')]]
 for i,args in enumerate(commands):
  p=subprocess.run(args,capture_output=True);(raw/(f'compact-build-{i}.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr,mtime=0));p.check_returncode()
 build=time.monotonic_ns()-begin;charge=initial+int(host['elapsed_ns'])+build
 known=work/'known-cost-compact.ns';known.write_text(str(charge));session['files']['known-cost.ns']=str(known);session['files']['group-app']=str(work/'group-app-compact');session['files']['function-measure']=str(work/'groups-init-compact')
 session['timeout_seconds']=1200 # unchanged execution/export bound; no extra time given to the failed pilot
 (HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n')
 table(HERE,'inputs',[dict(name=n,path=str(p),bytes=Path(p).stat().st_size,sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())for n,p in session['files'].items()])
 table(HERE,'preparation',[dict(initial_intake_ns=initial,failed_pilot_host_ns=host['elapsed_ns'],compact_build_ns=build,elapsed_ns=charge,clock='CLOCK_MONOTONIC',scope='initial intake plusactual failed-pilot host wall andcompact rebuild;prior RT authored-source cost excluded unamortized',kernel_source_recompiles=0,new_source_variants=0,new_linked_names=0)])
 table(HERE,'attempts',[dict(attempt='full-table-pilot/counted',eligible=0,stage='archive export',results_marker=1,complete_marker=0,serial_bytes=len(body),host_elapsed_ns=host['elapsed_ns'],clock='CLOCK_MONOTONIC',charged_to_all_agent_trials_ns=host['elapsed_ns'],scope='results export began;workload completion not established;incomplete archive meansno timing/functional completion credit')])
 table(HERE,'progress',[dict(stage='full-table pilot incomplete;compact cohort prepared;KVM pending',actual_KVM_attempts=1,eligible_KVM_boots=0,keeps=0,new_linked_names=0)])
 (raw/'compact.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0));(raw/'application-source.c.gz').write_bytes(gzip.compress((ROOT/'experiments/rt-live/shared-groups/application.c').read_bytes(),mtime=0))
 analysis=(HERE/'analysis.md').read_text();analysis+='\nThe initial full-table counted attempt reaches the results-export marker butnot completion before the unchanged1200s deadline. It receives zero functional/timing credit;all '+f"{int(host['elapsed_ns'])/1e9:.3f}"+' s actual host wall ischarged before subsequent decisions. [Attempt](attempts.csv). Original partial serial,actual inputs anddriver failure remain under `'+str(pilot.relative_to(ROOT))+'/`. The primary cohort keeps the fixed workload,thresholds,5000-job horizon andkernel/time limits. An optional application measurement mode still validates every full response andfault prefix,but emits per-batch counts,min/median/p95/p99/max instead of every request-duration row. This changes logging cost andcreates a separate cohort;it isnot a causal transport-only speedup. Legacy service plans still emit all request rows. No existing raw data isdeleted orrelabeled.\n';(HERE/'analysis.md').write_text(analysis)
 state['phase']='failed full-table attempt retained/charged;compact cohort prepared';state['pilot']=str(pilot);state_path.write_text(json.dumps(state))
 with locked(ROOT)as phase:submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()]+['experiments/rt-live/shared-groups/application.c'],note='WK full-table service pilot hit unchanged1200s export deadline afterresults marker;no functional/timing credit. Retain complete partial serial/input/error andcharge actualhostwall in everydecision. Compact logging cohort preservesper-response checks andlatency tails,fixed5000 horizon andall kernel/time limits;KVM pending. No raw deletion orrelabeling.')
 print(json.dumps(dict(pilot_host_ns=host['elapsed_ns'],known_cost_ns=charge,phase=state['phase'])),flush=True)
if __name__=='__main__':main()

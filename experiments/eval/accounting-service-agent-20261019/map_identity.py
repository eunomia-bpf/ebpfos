"""Freeze the measured loader map identities and retain every earlier attempt."""
from pathlib import Path
import gzip,hashlib,json,shutil,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import rows,table,table_rows,checked_task_measurement_boot
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked

def main():
 state_path=ROOT/'.build/wk-whole-kernel/accounting-service-current.json';state=json.loads(state_path.read_text());raw,work=Path(state['raw']),Path(state['build']);before=time.monotonic_ns();pilot=raw/'map-name-control';assert not pilot.exists();pilot.mkdir()
 rc=gzip.decompress((raw/'kvm/counted/controller.rc.gz').read_bytes()).strip();assert rc==b'5'
 last=json.loads(gzip.decompress((raw/'counted-host.json.gz').read_bytes()));session=json.loads((HERE/'session.json').read_text())
 # The new short diagnostic must pass actual maps,versions andper-job deltas.
 diag=raw/'counter-diagnostic-2';dplan=json.loads(gzip.decompress((diag/'launch-plan.json.gz').read_bytes()));import zipfile
 with zipfile.ZipFile(diag/'consumed-inputs.zip')as z:plan=json.loads(z.read('build/plan.json'))
 checked=checked_task_measurement_boot(diag/'kvm/counted',plan);assert len(checked['engagement'])==7
 assert sorted(r['compiled_entries']for r in checked['engagement'])==[0,0,0,0,512,512,512]
 maps=rows(diag/'kvm/counted/server/sample-maps.csv.gz');assert {r['name']for r in maps}=={'calls','pid_calls'}and len({(r['name'],r['id'])for r in maps})==2
 for p in list(raw.iterdir()):
  if p.is_file()or p.name=='kvm':shutil.move(str(p),str(pilot/p.name))
 (pilot/'driver-error.log.gz').write_bytes(gzip.compress((ROOT/'.build/wk-whole-kernel/accounting-service-counted-job.log').read_bytes(),mtime=0))
 periods=[('map-name-control',last['elapsed_ns'])]
 for name in ['counter-diagnostic-1','counter-diagnostic-2']:
  periods.append((name,json.loads(gzip.decompress((raw/name/'host-total.json.gz').read_bytes()))['elapsed_ns']))
 build=json.loads(gzip.decompress((raw/'map-identity-build/method.json.gz').read_bytes()))
 old=int(table_rows(HERE,'preparation')[0]['elapsed_ns']);added=sum(int(v)for _,v in periods)+int(build['elapsed_ns']);cost=old+added+time.monotonic_ns()-before
 controller=work/'job-controller';session['files']['function-link']=str(controller/'controller');session['files']['function-measure-real']=str(controller/'measurement/function-measure');known=work/'known-cost-maps.ns';known.write_text(str(cost));session['files']['known-cost.ns']=str(known)
 (HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n')
 table(HERE,'inputs',[dict(name=n,path=str(p),bytes=Path(p).stat().st_size,sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())for n,p in session['files'].items()])
 table(HERE,'preparation',[dict(previous_measured_charge_ns=old,map_controls_host_ns=sum(int(v)for _,v in periods),loader_and_client_build_ns=build['elapsed_ns'],elapsed_ns=cost,clock='CLOCK_MONOTONIC',scope='measured failed/control hostwalls andbuilds charged;untimed reasoning/initial failed-C-source build andprior RT source work excluded;lower bound',kernel_source_recompiles=0,new_source_variants=0,new_linked_names=0)])
 table(HERE,'map-identity-controls',[dict(actual_KVM_boots=2,failed_map_name_probe=1,successful_map_ID_probe=1,successful_probe_jobs=7,compiled_root_calls=1536,actual_counter_map_IDs=json.dumps(sorted({(r['name'],r['id'])for r in maps})),kernel_map_names='empty inactual first probe;ELF names present',host_tests=40,scope='short real KVM validatesproducer map IDs,readonly lookup,CPU/PID deltas andversion joins;long PID reuse pending')])
 table(HERE,'map-identities',maps)
 attempts=table_rows(HERE,'attempts')
 for name,ns in periods:attempts.append(dict(attempt=name,eligible=0,stage='map telemetry diagnostic'if name.startswith('counter-')else'counter map identification',results_marker=1,complete_marker=1,serial_bytes='retained compressed',host_elapsed_ns=ns,clock='CLOCK_MONOTONIC',charged_to_all_agent_trials_ns=ns,scope='short diagnostic,not primary application timing/benefit'))
 table(HERE,'attempts',attempts)
 p=HERE/'run.py';s=p.read_text().replace("work/'job-runs'","work/'map-runs'");p.write_text(s)
 table(HERE,'progress',[dict(stage='map-ID diagnostic passed;long job-interval cohort pending',actual_KVM_attempts=5,eligible_primary_KVM_boots=0,host_controls=40,keeps=0,new_linked_names=0)])
 p=HERE/'analysis.md';s=p.read_text().replace('Preparation only; no execution or benefit is claimed yet.','Primary pricing remains pending;earlier control attempts are retained without benefit credit.')
 s+='\nThe first job-counter open refuses because actual kernel map-info names areempty despite named observer ELF symbols. Its driver gets no primary timing credit. The shared observer loader now exports actual map IDs fromits own loaded ELF maps;the client opens those exact IDs read-only andchecks their shape. A short actual KVM diagnostic passes7 job intervals,1536 attributed compiled root calls,andall CPU/PID/version checks. [Controls](map-identity-controls.csv),[actual IDs](map-identities.csv). Maps,observer bytecode,kernel andbudgets areunchanged. The retained controller framework equals the committed observer baseline exceptthis metadata export;it isrebuilt privately withits original field-authority source andborrowed libbpf. Allmeasured failed/control guest walls andsuccessful build arecharged before the next long primary intake. An initial wrong C-source-extension host build isretained butuntimed,so totalcost remains a lower bound. No failed raw output isdeleted orrelabeled.\n';p.write_text(s)
 lesson=ROOT/'docs/lessons/performance-attribution.md';lesson.write_text(lesson.read_text()+'\nThe [October19 long credential-service control](../../experiments/eval/accounting-service-agent-20261019/analysis.md) completes5504 selected/native-peer jobs with77 reused root PIDs. End-of-boot PID-only counters refuse even though10504 processes pass2689024 response and178568 compatibility checks;do not treat those collapsed counts aslifetimes. A generic serial-exec interval records CPU/PID counter deltas before work andafter both owned trees drain. Legacy ambiguity,wrongeven-version/native/sibling hits andcounter loss still refuse;40 host controls pass. Actual map info thenhas empty names despiteELF names;the shared loader exports actual counter-map IDs andthe client reads only those IDs. A short KVM passes7 intervals/1536 compiled calls;long-lifetime validation remains pending. Allfailed/control walls arecharged,no verifier/kernel/observer orbudget changes. [PID](../../experiments/eval/accounting-service-agent-20261019/pid-reuse-control.csv) and[map controls](../../experiments/eval/accounting-service-agent-20261019/map-identity-controls.csv) retain evidence.\n')
 (raw/'map_identity.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0));(raw/'job-map-tests.log.gz').write_bytes(gzip.compress((ROOT/'.build/wk-whole-kernel/job-map-final-tests.log').read_bytes(),mtime=0));state['phase']='map-ID short KVM passed;long job-interval intake frozen';state_path.write_text(json.dumps(state))
 with locked(ROOT)as phase:submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()]+['runtime/link/host/entry_observer.h','runtime/link/host/job_counts.h','runtime/link/host/function_measure.cpp','runtime/measure/measure.py','runtime/measure/measurement.py','tests/test_runtime_task_measurement.py','docs/lessons/performance-attribution.md'],note='WK builds minimalshared map-ID metadata export because actualkernel map names areempty. Short KVM passes7 serial counter windows/1536 compiled calls;40 host controls,CPU/PID/version/refusal checks retained. No RT wait,kernel/observer/budget change;failed/control costs charged. Long PID-reuse validation pending.')
 print(json.dumps(dict(charged_ns=cost,probe_jobs=7,probe_compiled_calls=1536)),flush=True)
if __name__=='__main__':main()

"""Read only real common-run receipts; IPC checks and cost scopes remain separate."""
from pathlib import Path
from collections import Counter
import argparse,gzip,json,statistics,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(Path(__file__).parent))
from runtime.measure.measurement import report as common_report,rows,table,table_rows
from run import checks

def report(raw,out):
 out.mkdir(parents=True,exist_ok=True);result=common_report(raw,out)
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:plan=json.loads(z.read('build/plan.json'))
 jobs_per_boot=plan['rounds']*len(plan['phases'])*(plan['samples']+plan['warmups'])*len(plan['workloads'])+plan['evolution']['future_jobs'];assert jobs_per_boot==5504
 functional=[];calls=[];pairs=[];future=[];loads=[];bindings=[];boots=[];application=[];costs=[];summaries=[];counts=[];joint=[];lifetimes=[];reconciliation=[]
 for boot in sorted((raw/'kvm').iterdir()):
  if not boot.is_dir():continue
  label=boot.name;jobs=rows(boot/'measurement-jobs.csv.gz');assert len(jobs)==jobs_per_boot
  current=checks(boot);functional.extend(dict(boot=label,**r)for r in current);lookup={r['job']:r for r in current if r['role']=='selected'}
  functional_by_role={(r['job'],r['role']):r for r in current}
  for j in jobs:
   if j['workload']!='credential-service':continue
   primary=functional_by_role[j['job'],'selected'];peer=functional_by_role[j['job'],'native-peer'];receipt=rows(boot/('job-'+j['job']+'-peer-receipt.csv.gz'))[0]
   overlap=min(int(primary['service_end_ns']),int(peer['service_end_ns']))-max(int(primary['service_begin_ns']),int(peer['service_begin_ns']))
   start=min(int(j['begin_ns']),int(receipt['begin_ns']));end=max(int(j['end_ns']),int(receipt['end_ns']))
   joint.append(dict(boot=label,job=j['job'],round=j['round'],warmup=j['warmup'],variant=j['variant'],primary_ns=j['elapsed_ns'],native_peer_ns=receipt['elapsed_ns'],joint_ns=end-start,service_overlap_ns=overlap,services_overlap=int(overlap>0),service_gap_ns=max(0,-overlap),clock='CLOCK_MONOTONIC',scope='both full subprocess windows includingprimary RPC;inner overlap isobserved,not guaranteed;not isolated service/request orbinding cost'))
  command=json.loads(gzip.decompress((raw/'kvm'/(label+'-command.json.gz')).read_bytes()));boots.append(dict(boot=label,jobs=len(jobs),image_sha256=command['image_sha256'],cpus=4,memory_MiB=4096))
  d=next(r for r in table_rows(out,'measurement-decisions')if r['arm']==label)
  application.append(dict(boot=label,median_gain=d['median_gain'],wins=d['wins'],samples=d['samples'],kept=d['keep'],charged_cost_ns=d['charged_cost_ns'],projected_credit_ns=d['projected_credit_ns'],known_cost_ns=d['known_cost_ns'],qualification_ns=d['predecision_guest_ns'],scope='full selected service process wall;RPC/fork/compatibility/IPC/output/wait included;faster matched native/unchanged reference;native/observed arms are controls'))
  f=[r for r in jobs if r['round']==str(plan['rounds'])];assert len(f)==5000 and all(r['workload']=='credential-service'and r['variant']==('proposal'if d['keep']=='1'else'native')for r in f)
  engagement=[r for r in table_rows(out,'measurement-task-engagement')if r['arm']==label]
  lifetimes.append(dict(boot=label,jobs=len(jobs),distinct_root_PIDs=len({r['pid']for r in jobs}),reused_root_PIDs=len(jobs)-len({r['pid']for r in jobs}),count_scope='serial exec counter deltas'if label=='counted'else'exec andpeer receipts;no call counters',checked_counter_windows=len(engagement)if label=='counted'else 0,scope='PID reuse isnot lifetime identity;counter windows start before peerfork andend after both trees drain'))
  for r in engagement:
   if r['compiled_entries']=='':continue
   expected=0 if r['linked']=='0'else 272 if r['workload']=='credential-service'else 512
   assert int(r['compiled_entries'])==expected,r
   assert int(r['peer_compiled_entries'])==0,r
  for variant in ['original','proposal','adaptive']:
   e=[r for r in engagement if r['variant']==variant]
   if label=='counted':
    assert len(e)==72 and len({r['execution_version']for r in e})==1
    counts.append(dict(boot=label,variant=variant,execution_version=e[0]['execution_version'],selected_processes=len(e),compiled_root_calls=sum(int(r['compiled_entries'])for r in e),native_peer_root_calls=0,scope='actual selected TGID;four compatibility BusyBox descendants per service job are separate/unattributed;not priced'))
  if label=='counted':
   assert all(r['compiled_entries']==r['peer_compiled_entries']=='0'for r in engagement if r['round']==str(plan['rounds']))
   slots={int(r['slot']):r['version']for r in rows(boot/'server/sample-attachments.csv.gz')};interval=Counter();eof=Counter()
   for observation in boot.glob('job-*-counts.json.gz'):
    for r in json.loads(gzip.decompress(observation.read_bytes()))['calls']:interval[slots[int(r['slot'])]]+=int(r['calls'])
   for r in rows(boot/'server/call-counts.csv.gz'):eof[r['version']]+=int(r['calls'])
   assert interval==eof
   for r in counts:
    if r['boot']!=label:continue
    version=str(r['execution_version']);root=int(r['compiled_root_calls']);assert eof[version]==root+432
    reconciliation.append(dict(boot=label,variant=r['variant'],execution_version=version,CPU_EOF_calls=eof[version],CPU_interval_calls=interval[version],selected_root_calls=root,other_interval_calls=eof[version]-root,native_root_calls=0,sibling_root_calls=0,scope='all EOF counts reconcile with serial windows;432 non-root interval calls perversion,consistent withcompatibility descendants;not root/sibling credit'))
  future.append(dict(boot=label,kept=d['keep'],future_jobs=5000,variant=f[0]['variant'],native_peer_jobs=5000,service_requests=256*10000,checked_compiled_future_root_calls=0 if label=='counted'else'not measured',scope='actual future service processes;probe-free selection has no call counters'))
  selected_calls={}
  for j in jobs:
   if j['workload']!='ordinary-getgroups':continue
   for role,suffix in [('selected','-calls.csv.gz'),('native-peer','-peer-calls.csv.gz')]:
    rr=rows(boot/('job-'+j['job']+suffix));assert len(rr)==1;c=rr[0]
    assert c['calls']=='512'and c['groups']=='4097'and c['buffer_alignment']=='64'and c['errors']=='0'and c['clock']=='CLOCK_MONOTONIC'
    assert int(c['end_ns'])-int(c['begin_ns'])==int(c['elapsed_ns'])>0
    if role=='selected':assert int(j['begin_ns'])<=int(c['begin_ns'])<int(c['end_ns'])<=int(j['end_ns']);selected_calls[j['job']]=c
    calls.append(dict(boot=label,job=j['job'],variant=j['variant'],role=role,ns_per_call=int(c['elapsed_ns'])/512,**c))
  for round in range(plan['rounds']):
   pop={v:[j for j in jobs if j['workload']=='ordinary-getgroups'and j['round']==str(round)and j['variant']==v and j['warmup']=='0']for v in ['native','original','proposal','adaptive']}
   elapsed=lambda j:int(selected_calls[j['job']]['elapsed_ns'])/512
   for i,p in enumerate(pop['proposal']):
    n=min(elapsed(j)for j in pop['native'][i::plan['samples']]);o=elapsed(pop['original'][i]);v=elapsed(p);a=elapsed(pop['adaptive'][i]);pairs.append(dict(boot=label,round=round,sample=i,native_ns_per_call=n,original_ns_per_call=o,proposal_ns_per_call=v,adaptive_ns_per_call=a,original_over_native=o/n,proposal_over_native=v/n,adaptive_over_native=a/n,scope='aligned4097-GID syscall loop withuser loop/clock;not binding-only price'))
  pop=[r for r in pairs if r['boot']==label];assert len(pop)==32
  summaries.append(dict(boot=label,matched_pairs=32,original_over_native=statistics.median(r['original_over_native']for r in pop),proposal_over_native=statistics.median(r['proposal_over_native']for r in pop),adaptive_over_native=statistics.median(r['adaptive_over_native']for r in pop),scope='probe-free priced arms separate fromcounted/native controls;different algorithms'))
  if label.startswith('native'):continue
  assert len(list((boot/'server').glob('candidate*.load-attempts.csv.gz')))==3
  for p in sorted((boot/'server').glob('*.load-attempts.csv.gz')):
   for r in rows(p):assert r['load_rc']=='0';loads.append(dict(boot=label,file=p.name,**r))
  replies=[json.loads(l)for l in gzip.decompress((boot/'command-replies.jsonl.gz').read_bytes()).decode().splitlines()]
  for i,r in enumerate(replies):
   for b in r['bindings']:bindings.append(dict(boot=label,command=i,**b))
  commands=[r for r in table_rows(out,'measurement-commands')if r['arm']==label and r['kind']=='resident_compose_select'];assert len(commands)==12+int(d['keep'])
  costs.append(dict(boot=label,warm_requests=len(commands),warm_API_median_ns=statistics.median(int(r['elapsed_ns'])for r in commands),full_guest_round_ns=next(r['round_ns']for r in table_rows(out,'measurement-runs')if r['arm']==label),scope='actual task compose/select API includingIPC/journal;round includespeers/qualification/future;not isolated pause orbinding price'))
 for name,data in [('functional',functional),('call-samples',calls),('call-pairs',pairs),('call-summary',summaries),('application-summary',application),('future',future),('loads',loads),('version-bindings',bindings),('boots',boots),('costs',costs),('counted-versions',counts),('joint-jobs',joint),('lifetimes',lifetimes),('counter-reconciliation',reconciliation)]:
  if data:table(out,name,data)
 # Frozen replay reads the actual predeclared charge, rather than the live checkout.
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:host=int(z.read('build/known-cost.ns'))
 joint_pairs=[]
 for label in sorted({r['boot']for r in joint}):
  for round in range(plan['rounds']):
   pop={v:[r for r in joint if r['boot']==label and r['round']==str(round)and r['variant']==v and r['warmup']=='0']for v in ['native','original','proposal','adaptive']}
   for i,p in enumerate(pop['proposal']):
    for metric in ['primary_ns','native_peer_ns','joint_ns']:
     n=min(int(r[metric])for r in pop['native'][i::plan['samples']]);o=int(pop['original'][i][metric]);a=int(pop['adaptive'][i][metric]);v=int(p[metric]);joint_pairs.append(dict(boot=label,round=round,sample=i,metric=metric,proposal_ns=v,native_ns=n,original_ns=o,adaptive_ns=a,proposal_over_native=v/n,proposal_over_original=v/o,proposal_over_adaptive=v/a,scope='complete paired job scopes;not causal timing correction orproof per-process selection beatsuniform adaptive'))
 table(out,'joint-pairs',joint_pairs)
 if any(not r['services_overlap']for r in joint):table(out,'overlap-exceptions',[r for r in joint if not r['services_overlap']])
 table(out,'overlap-summary',[dict(boot=label,service_job_pairs=len(pop),inner_overlapping_pairs=sum(r['services_overlap']for r in pop),nonoverlapping_pairs=sum(not r['services_overlap']for r in pop),qualification_nonoverlap=sum(not r['services_overlap']and r['round']!=str(plan['rounds'])for r in pop),future_nonoverlap=sum(not r['services_overlap']and r['round']==str(plan['rounds'])for r in pop),maximum_gap_ns=max(r['service_gap_ns']for r in pop),all_jobs_simultaneous_acceptance=int(all(r['services_overlap']for r in pop)),scope='all pairs retained;configured agentgain/payback decision unchanged;stronger every-inner-window concurrency claim fails when any nonoverlap')for label in sorted({r['boot']for r in joint})for pop in [[r for r in joint if r['boot']==label]]])
 table(out,'joint-summary',[dict(boot=label,metric=metric,matched_pairs=32,proposal_over_native=statistics.median(r['proposal_over_native']for r in joint_pairs if r['boot']==label and r['metric']==metric),proposal_over_original=statistics.median(r['proposal_over_original']for r in joint_pairs if r['boot']==label and r['metric']==metric),proposal_over_adaptive=statistics.median(r['proposal_over_adaptive']for r in joint_pairs if r['boot']==label and r['metric']==metric),scope='probe-free priced copies separate fromcounted/native shams;fixed alternative retained')for label in sorted({r['boot']for r in joint_pairs})for metric in ['primary_ns','native_peer_ns','joint_ns']])
 guest=sum(int(r['round_ns'])for r in table_rows(out,'measurement-runs'));table(out,'study-cost',[dict(host_preparation_ns=host,all_guest_rounds_ns=guest,total_measured_lower_bound_ns=host+guest,clock='CLOCK_MONOTONIC',scope='current measured prep/all actual control+priced guest rounds;prior RT source work andouter VM/transport excluded;not per-trial charge')])
 return dict(**result,service_processes_checked=len(functional),requests_checked=256*len(functional),compatibility_checks=17*len(functional),ordinary_syscalls=512*len(calls))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(report(a.raw,a.out)),flush=True)

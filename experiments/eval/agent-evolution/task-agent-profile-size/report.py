#!/usr/bin/env python3
"""Audit proposal abstention, actual compilation, verification and charged work."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json,tarfile,zipfile
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('live',ROOT/'experiments/eval/agent-evolution/task-agent-live/report.py');live=importlib.util.module_from_spec(spec);spec.loader.exec_module(live)
rows=live.rows;write=live.write
PRIMARY=['full-forward','short-forward','short-reverse','full-reverse'];EPISODES=PRIMARY+['shift-control'];ARMS=EPISODES+['observed'];PROFILE_UNITS={a:(4096 if a.startswith('full-')else 64)for a in ARMS};IMAGE='4ef3acb80f7487bdcdb7d29b26ae2fd1288bae04d8332f98b935861ff806ba0c'
def extract(raw,out):
 out.mkdir(parents=True,exist_ok=True);plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));assert plan['profile_units']==PROFILE_UNITS;tables={};arm_counts=[];costs=[];comparisons=[];matches=[];arrivals=[];commands=[];body_inputs=[];all_checks=all_units=all_calls=all_loaded=all_released=0
 with tarfile.open(raw/'prepared-inputs.tar.gz')as prepared,tarfile.open(raw/'guest-launch-inputs.tar.gz')as guests,tarfile.open(ROOT/'results/wk-task-agent-20261017T100419Z/prepared-inputs.tar.gz')as foundation,zipfile.ZipFile(ROOT/'results/rt-mm-component-20261017-01/inputs.zip')as prior:
  for name in ['v0.o','fields.tsv','task-manager.o','policy-native.o']:assert prepared.extractfile(name).read()==foundation.extractfile(name).read()
  assert 'v1.o'not in prepared.getnames()and prepared.extractfile('munmap.o').read()==prior.read('build/multi/v1-f1.o')
  assert prepared.extractfile('munmap-fields.tsv').read()==prior.read('canonical/__x64_sys_munmap/fields.tsv')
  for arm in ARMS:
   folder=raw/arm;s=json.loads(gzip.decompress((folder/'summary.json.gz').read_bytes()));assert int(gzip.decompress((folder/'controller.rc.gz').read_bytes()))==s['errors']==0 and s['clock']=='CLOCK_MONOTONIC'and s['selected_pid']!=s['control_pid']
   command=json.loads(gzip.decompress((raw/(arm+'-command.json.gz')).read_bytes()));assert command['image_sha256']==IMAGE
   for side in ['before','after']:assert gzip.decompress((folder/('clock-'+side+'.gz')).read_bytes()).strip()==b'tsc'
   for name in ['controller','v0.o','task-manager.o','fields.tsv','munmap.o','munmap-fields.tsv','versions.json','observer.o']:assert prepared.extractfile(name).read()==guests.extractfile('guest/'+arm+'-guest/fs/'+name).read()
   assert 'guest/'+arm+'-guest/fs/v1.o'not in guests.getnames()
   data={n:rows(folder/(n+'.csv.gz'))for n in ['checks','profile','preflight','samples','windows','requests','admissions','episodes','decisions','trials','releases','sharing']}
   for n,rr in data.items():tables.setdefault(n,[]).extend(dict(arm=arm,**r)for r in rr)
   cc,pp,pf,ss,ww,rr,aa,ee,dd,tt,released,sharing=[data[k]for k in ['checks','profile','preflight','samples','windows','requests','admissions','episodes','decisions','trials','releases','sharing']]
   assert all(r['passed']=='1'and r['actual']==r['expected']for r in cc)and len(pp)==len(pf)==len(sharing)==1
   p=pp[0];mode='L'if arm=='observed'else'N';units=PROFILE_UNITS[arm];retry=units if mode=='L'else 0
   assert p['client']==mode and int(p['pid'])==s['selected_pid']and int(p['units'])==int(p['completed'])==units and int(p['retries'])==retry and int(p['mmap_calls'])==int(p['munmap_calls'])==units+retry and p['errors']=='0'and p['maps_before']==p['maps_after']
   forced=arm.startswith('always');eligible=retry>0;proposed=forced or eligible;r=pf[0]
   assert [bool(int(r[k]))for k in ['forced','eligible','propose']]==[forced,eligible,proposed]and bool(s['proposed'])==proposed and bool(s['forced'])==forced
   assert all(r[k]==p[k]for k in ['units','completed','retries','mmap_calls'])
   sh=sharing[0];assert int(sh['selected_pid'])==int(sh['selected_pgid'])==s['selected_pid']and int(sh['control_pid'])==int(sh['control_pgid'])==int(sh['private_marker'])==s['control_pid']and sh['clone_vm']=='1'and sh['worker_uses_libc']=='0'
   assert len(ss)==2*len(ww)
   for r in ss:
    n=int(r['units']);extra=n if r['client']=='L'and r['version']!='1'else 0;actor=int(r['actor']);assert int(r['pid'])==s['control_pid'if actor else'selected_pid']and int(r['completed'])==n and r['errors']=='0'and r['maps_before']==r['maps_after']and int(r['duration_ns'])>0
    assert int(r['retries'])==extra and int(r['mmap_calls'])==int(r['munmap_calls'])==n+extra
    if actor:assert n==64 and r['version']=='-1'
   for r in ww:
    m=[x for x in ss if x['copy']==r['copy']and x['phase']==r['phase']and x['version']==r['version']and x['client']==r['client']and x['actor']=='0'];assert len(m)==1 and all(m[0][k]==r[k]for k in ['client','version','units'])and int(r['wall_ns'])==int(r['end_ns'])-int(r['begin_ns'])>int(m[0]['duration_ns'])
   for r in rr:assert r['rc']=='0'and int(r['wall_ns'])==int(r['end_ns'])-int(r['begin_ns'])>0
   cold=int(s['cold_end_ns'])-int(s['cold_begin_ns']);retire=int(s['retirement_end_ns'])-int(s['retirement_begin_ns']);assert cold>0 and retire>0
   if proposed:
    assert len(aa)==len(released)==12 and all(r['load_rc']=='0'and int(r['view_fd'])>0 for r in aa)and len({r['target']for r in aa})==12 and all(r['released']=='1'for r in released)and{r['program_id']for r in aa}=={r['program_id']for r in released}
    actual=rows(folder/'admission.csv.gz');assert len(actual)==12
    for r in aa:
     match=[x for x in actual if int(x['version'])==2*int(r['copy'])+int(r['version'])and x['function']==r['function']];assert len(match)==1 and all(r[k]==match[0][k]for k in ['load_rc','compiled_id','native_id','target'])
    a,b,c,d=[int(s[k])for k in ['proposal_wait_begin_ns','proposal_wait_end_ns','admission_begin_ns','admission_end_ns']];assert int(s['cold_begin_ns'])<a<b<=c<d<int(s['cold_end_ns'])
    receipt=raw/'arrivals'/arm;event=json.loads(gzip.decompress((receipt/'profile-event.json.gz').read_bytes()));assert event['profile']['pid']==s['selected_pid']and event['profile']['client']==mode and event['profile']['retries']==retry
    with tarfile.open(receipt/'derived-inputs.tar.gz')as derived:body=derived.extractfile('v1.o').read();assert body==gzip.decompress((folder/'arrived-v1.o.gz').read_bytes());body_inputs.append(body)
    for phase in ['policy-bpf-build','policy-ssa','proposal-compose','emit-proposal']:
     cmd=json.loads(gzip.decompress((receipt/(phase+'.json.gz')).read_bytes()));assert cmd['rc']==0;commands.append(dict(arm=arm,phase=phase,host_wall_ns=cmd['wall_ns'],rc=0,argv=json.dumps(cmd['argv']),scope='Host duration nested inside charged guest wait; no cross-clock addition'))
    arrivals.append(dict(arm=arm,proposed=True,preparation_and_profile_ns=a-int(s['cold_begin_ns']),wait_ns=b-a,admission_ns=d-c,other_cold_ns=c-b+int(s['cold_end_ns'])-d,cold_ns=cold,compiled_bytes=len(body)))
   else:
    assert not aa and not released and not rr and not tt and not(raw/'arrivals'/arm).exists()and not(folder/'arrived-v1.o.gz').exists()and not(folder/'admission.csv.gz').exists()
    assert all(s[k]==0 for k in ['proposal_wait_begin_ns','proposal_wait_end_ns','admission_begin_ns','admission_end_ns'])and all(r['version']=='-1'for r in ss)
    arrivals.append(dict(arm=arm,proposed=False,preparation_and_profile_ns=cold,wait_ns=0,admission_ns=0,other_cold_ns=0,cold_ns=cold,compiled_bytes=0))
   for d in dd:
    copy=d['copy'];position=int(d['position']);assert int(d['proposed'])==proposed and int(d['remaining_units'])==65536
    if not proposed:assert all(int(d[k])==0 for k in ['rounds','timing_pass','fewer_calls','minimum_saving_per4096_ns','qualification_begin_ns','decision_ns','cold_charge_ns','qualification_ns','cost_fits','keep']);continue
    trial=[x for x in tt if x['copy']==copy];assert len(trial)==int(d['rounds'])and 1<=len(trial)<=3;timing=fewer=True;savings=[]
    for i,t in enumerate(trial):
     assert int(t['round'])==i;b,pv,a=[int(t[k])for k in ['original_before_ns','proposal_ns','original_after_ns']];bc,pc,ac=[int(t[k])for k in ['original_before_calls','proposal_calls','original_after_calls']];fast=pv*100<min(b,a)*95;less=pc<bc and pc<ac;assert int(t['timing_pass'])==fast and int(t['fewer_calls'])==less;timing&=fast;fewer&=less;savings.append(max(0,min(b,a)-pv))
     for suffix,duration,calls,version in [('before',b,bc,0),('proposal',pv,pc,1),('after',a,ac,0)]:
      sample=next(x for x in ss if x['copy']==copy and x['phase']==f'initial{i}-{suffix}'and x['actor']=='0');assert int(sample['duration_ns'])==duration and int(sample['mmap_calls'])==calls and int(sample['version'])==version and sample['units']=='4096'
     if i+1<len(trial):assert fast and less
    assert len(trial)==3 or not(timing and fewer)
    cold_charge=cold if position==0 else 0;cost=int(d['decision_ns'])-int(d['qualification_begin_ns'])+cold_charge;gain=min(savings);fits=gain*65536>cost*4096;keep=timing and fewer and fits
    assert int(d['cold_charge_ns'])==cold_charge and int(d['qualification_ns'])==cost and int(d['minimum_saving_per4096_ns'])==gain and [bool(int(d[k]))for k in ['timing_pass','fewer_calls','cost_fits','keep']]==[timing,fewer,fits,keep]
    if arm in PRIMARY:assert not fewer and not keep and len(trial)==1
   if arm in EPISODES:
    order=['2','1','0']if arm.endswith('reverse')else['0','1','2'];assert len(ee)==9 and len(dd)==3 and[(r['copy'],r['phase'])for r in ee]==[(c,p)for c in order for p in ['native-before','agent','native-after']]
    for position,copy in enumerate(order):
     group={x['phase']:x for x in ee if x['copy']==copy};decision=next(x for x in dd if x['copy']==copy);agent=group['agent'];work_ns=0
     assert int(group['native-before']['end_ns'])<int(agent['begin_ns'])<int(agent['end_ns'])<int(group['native-after']['begin_ns'])
     for form,e in group.items():
      assert int(e['wall_ns'])==int(e['end_ns'])-int(e['begin_ns'])>0 and int(e['position'])==position and int(e['cold_charge_ns'])==(cold if position==0 and form=='agent'else 0)
      previous=int(e['begin_ns']);shape=[('agent-main',65536),('agent-probe',64)]if form=='agent'else[(f'native-main-{form.removeprefix("native-")}',65536),(f'native-probe-{form.removeprefix("native-")}',64)]
      for phase,n in shape:
       w=next(x for x in ww if x['copy']==copy and x['phase']==phase);sample=next(x for x in ss if x['copy']==copy and x['phase']==phase and x['actor']=='0');version=0 if form=='agent'and proposed else-1;assert sample['client']==('L'if arm=='shift-control'else'N')and int(sample['version'])==version and int(sample['units'])==n and previous<int(w['begin_ns'])<int(w['end_ns'])<int(e['end_ns']);previous=int(w['end_ns']);matches.append(dict(arm=arm,copy=copy,form=form,phase=phase,units=n,version=version,matched=True))
       if form=='agent':work_ns+=int(w['wall_ns'])
     qualification=int(decision['decision_ns'])-int(decision['qualification_begin_ns'])if proposed else 0
     if proposed:assert int(agent['begin_ns'])<int(decision['qualification_begin_ns'])<int(decision['decision_ns'])<int(next(x for x in ww if x['copy']==copy and x['phase']=='agent-main')['begin_ns'])
     raw_agent=int(agent['wall_ns']);cold_charge=cold if position==0 else 0;retirement=retire if position==2 else 0;charged=raw_agent+cold_charge+retirement;b,a=int(group['native-before']['wall_ns']),int(group['native-after']['wall_ns']);remainder=raw_agent-work_ns-qualification;assert remainder>=0
     comparisons.append(dict(arm=arm,position=position,copy=copy,proposed=proposed,matched_units=65600,native_before_ns=b,native_after_ns=a,agent_wall_ns=raw_agent,cold_charge_ns=cold_charge,retirement_charge_ns=retirement,charged_agent_ns=charged,signed_saving_vs_faster_native_ns=min(b,a)-charged,scope='Complete same-task useful work; all actual profile/optional-source/load/qualification/restore/retirement charged; no causal/lifetime claim'))
     costs.extend(dict(arm=arm,copy=copy,component=name,charged_ns=n)for name,n in [('profile-and-optional-proposal',cold_charge),('qualification',qualification),('useful-work-windows',work_ns),('selection-checks-and-other-episode',remainder),('final-retirement',retirement)])
   else:assert not ee
   all_checks+=len(cc);all_units+=sum(int(r['completed'])for r in ss)+units;all_calls+=sum(int(r['mmap_calls'])for r in ss)+int(p['mmap_calls']);all_loaded+=len(aa);all_released+=len(released)
   arm_counts.append(dict(arm=arm,primary=arm in PRIMARY,forced=forced,eligible=eligible,proposed=proposed,checks=len(cc),profile_units=units,loaded_graphs=len(aa),released_graphs=len(released),cold_ns=cold,wait_ns=int(s['proposal_wait_end_ns'])-int(s['proposal_wait_begin_ns']),admission_ns=int(s['admission_end_ns'])-int(s['admission_begin_ns']),workload_units=sum(int(r['completed'])for r in ss),actual_mmap_calls=sum(int(r['mmap_calls'])for r in ss),scope='No-proposal arms retain native execution; zero admission credit, no placeholder objects'))
 assert len(body_inputs)==1 and all(x==body_inputs[0]for x in body_inputs)
 for n,data in tables.items():write(out/(n+'.csv'),data)
 for n,data in [('arm-counts',arm_counts),('cold-costs',arrivals),('live-compilation',commands),('episode-comparisons',comparisons),('cost-components',costs),('native-work-matches',matches)]:write(out/(n+'.csv'),data)
 for c in comparisons:assert sum(x['charged_ns']for x in costs if x['arm']==c['arm']and x['copy']==c['copy'])==c['charged_agent_ns']
 totals=[]
 for arm in EPISODES:
  data=[x for x in comparisons if x['arm']==arm];totals.append(dict(arm=arm,episodes=3,proposed=data[0]['proposed'],positive_episodes=sum(x['signed_saving_vs_faster_native_ns']>0 for x in data),charged_agent_ns=sum(x['charged_agent_ns']for x in data),sum_signed_saving_ns=sum(x['signed_saving_vs_faster_native_ns']for x in data)))
 write(out/'episode-totals.csv',totals);diagnostic=live.observed_control(raw,out)
 raw_worker=json.loads(gzip.decompress((raw/'raw-control-disassembly.json.gz').read_bytes()));assert not raw_worker['calls']and not raw_worker['tls'];write(out/'raw-control-code.csv',[dict(functions=len(raw_worker['symbols']),direct_calls=0,tls_operands=0,scope=raw_worker['scope'])])
 counts=dict(kvm_boots=6,primary_boots=4,diagnostic_boots=2,checks=all_checks,failed_checks=0,completed_allocation_units=all_units,actual_mmap_calls=all_calls,source_compositions=1,early_declines=5,loaded_graphs=all_loaded,released_graphs=all_released,observed_compiled_mmap_calls=diagnostic['mmap_calls'],observed_compiled_munmap_calls=diagnostic['munmap_calls'],new_whole_image_credit=0,new_component_demonstrations=0)
 write(out/'counts.csv',[dict(metric=k,value=v)for k,v in counts.items()]);write(out/'research-questions.csv',[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in [('coverage','Same two exports observed; abstention has zero graphs','observed-entry.csv;arm-counts.csv','No new names or closure'),('overhead','Actual cold and complete same-task episodes retained','cold-costs.csv;cost-components.csv','No isolated binding cost; tools/startup/common setup excluded'),('switching','Only verified actual views are selected; abstention remains native','requests.csv;sharing.csv','Sequential shared-mm work; no machine-wide pause bound'),('safety','Both zero-retry decline and positive retry proposal execute; all source bytes, real metadata, functional checks and release retained','preflight.csv;checks.csv;admissions.csv;releases.csv','Heuristic is not verification, policy proof or future workload guarantee'),('usefulness','Measure profile expense and retain a changed-workload missed opportunity','episode-totals.csv;arm-counts.csv','Finite fixed-template objective and sequential shared-host boots; no causal/lifetime claim')]])
 profile_costs=[]
 for arm in ARMS:
  p=next(x for x in tables['profile']if x['arm']==arm);a=next(x for x in arm_counts if x['arm']==arm)
  profile_costs.append(dict(arm=arm,primary=arm in PRIMARY,profile_units=int(p['units']),profile_ns=int(p['duration_ns']),cold_ns=a['cold_ns'],proposed=a['proposed'],graphs=a['loaded_graphs'],scope='Actual profile changes; useful jobs remain65536+64; no future representativeness guarantee'))
 write(out/'profile-costs.csv',profile_costs)
 shift=[]
 for x in tables['samples']:
  if x['arm']=='shift-control'and x['actor']=='0'and x['phase'].startswith('agent-'):
   assert x['client']=='L'and x['version']=='-1'and int(x['mmap_calls'])==2*int(x['units'])and int(x['retries'])==int(x['units'])
   shift.append(dict(copy=x['copy'],phase=x['phase'],profile_client='N',profile_units=64,profile_retries=0,selected_client=x['client'],selected_units=int(x['units']),selected_retries=int(x['retries']),mmap_calls=int(x['mmap_calls']),version=-1,proposal=False,scope='Actual later call-count opportunity missed by native-only profile; no counterfactual speedup claim'))
 assert len(shift)==6 and sum(x['selected_units']for x in shift)==3*65600
 write(out/'shift-control.csv',shift)
 assert all(not a['proposed']and a['loaded_graphs']==0 for a in arm_counts if a['arm']!='observed')
 assert all(a['workload_units']==next(x['workload_units']for x in arm_counts if x['arm']=='full-forward')for a in arm_counts if a['arm']in PRIMARY)
 table='\n'.join(f"| {x['arm']} | {x['profile_units']} | {x['profile_ns']/1e6:.3f} | {x['cold_ns']/1e6:.3f} | {int(x['proposed'])} | {x['graphs']} |"for x in profile_costs)
 signed='\n'.join(f"| {x['arm']} | {x['positive_episodes']}/3 | {x['sum_signed_saving_ns']/1e9:+.3f} |"for x in totals)
 (out/'analysis.md').write_text(f'''# Native profile cost and a workload-shift counterexample

Raw:`{raw.relative_to(ROOT)}/`. Six real KVM boots use one controller,existing4ef3acb80f74 image read in place,4CPUs/2GiB,guest CLOCK_MONOTONIC and actual TSC before/after. The default shared controller still profiles4096 units;an explicit caller also requests64. Four aligned primary boots counterbalance profile size and copy order. A separate shifted-client control and compiled-entry probe remain diagnostic. This changes userspace measurement work,not kernel dispatch,component semantics or verifier budgets. [Preparation](preparation.md),[profile costs](profile-costs.csv).

| Boot | Profile units | Actual profile ms | Actual cold ms | Propose | Real graphs |
|---|---:|---:|---:|---:|---:|
{table}

The profile helper still asks for a completed native observation with retries and more calls than units. Both sizes observe one mmap per aligned allocation and decline before any compilation event. Useful work remains65536 aligned units plus a64-unit probe per form/copy,with native-before/agent/native-after on the same held PID,three copy positions and reversed consumption. Five abstaining boots have no callback,no arrived object,no manager/view/admission and no selection requests. They receive zero compiled credit. [Actual profiles](profile.csv),[preflight decisions](preflight.csv),[matched jobs](native-work-matches.csv). Reducing profiling work is deliberate;the profile workloads differ,while the useful-job inputs/counts stay matched. Sequential boots do not isolate causal elapsed savings.

| Boot | Positive charged episodes | Signed sum vs faster native s |
|---|---:|---:|
{signed}

All actual profile/cold preparation is charged once to the first copy;useful windows,held native control probes,checks/reporting and actual episode wall stay charged;final retirement is charged once to the last copy,including measured native-only cleanup/reporting. [Complete signed episodes](episode-comparisons.csv),[exact cost partition](cost-components.csv). Installed tools/harness builds,startup and common backing/CLONE_VM setup remain excluded,as do native oracle windows. No host clock is added to a guest clock. Shorter observed profile time does not establish positive end-to-end benefit or future profit.

The [shift control](shift-control.csv) deliberately profiles64 already-aligned N allocations,then runs the raw-hint L client. It declines and remains native although all196800 selected useful units across its three agent episodes later perform one retry/two mmap calls each. That is an actual missed call-count opportunity,not a measured counterfactual speedup. This finite prefix cannot certify future input behavior. It is not evidence that4096 samples would prevent the same later shift. No workload is skipped or rewritten to conceal the miss.

The separate short L-profile probe observes64 native retries and still triggers fresh source composition,BPF emission,serial delivery and ordinary admission. Exact received bytes match the actual derived object. All12 real mmap/munmap graph instances admit and release;the selected PID witnesses{diagnostic['mmap_calls']} compiled mmap and{diagnostic['munmap_calls']} compiled munmap calls,with0 native-control hits. [Fresh compilation](live-compilation.csv),[real admissions](admissions.csv),[actual entry witnesses](observed-entry.csv),[release](releases.csv). Instrumented probe timings enter no primary table. This retains a positive compiler/verifier/activation path;no new source algorithm,distinct linked name or component demonstration is credited.

All{all_checks} checks pass over{all_units} completed units including profiles;all{all_loaded} loaded graphs release. The held control shares the actual CLONE_VM address space but has a separate stack/descriptors/PID/group and a raw-syscall worker with0 direct calls/FS/GS operands. [Sharing](sharing.csv),[worker readback](raw-control-code.csv),[functional samples](samples.csv). Work is sequential,bounded effects do not prove concurrent compatibility,and native Linux owns permissions/locking/lifetime validation.

[Five questions](research-questions.csv) retain coverage and safety limits. [Matched ordinary-call costs](../task-component-cost/analysis.md),[switching progress](../task-switch-matrix/analysis.md) and [cold-inclusive kept-loss evidence](../task-agent-cold-horizon/analysis.md) stay separate;this is agent-profile expense,not ordinary-call or machine-wide pause cost. The inherited2048-subprogram cap versus upstream256 and million-instruction limit remain unchanged. No verifier,JIT,KOperation,code cache,budget change or canonical IR/BTF/image copy. Raw retains compressed commands/serial/tables,real verifier metadata and source/prepared/all-guest/derived-arrival archives. Replay`run.py --prepare`,six`--state STATE --arm ARM`,then`report.py --raw RAW --out OUT`.
''')
 for name in ['reader-controls','default-reader-readback','retirement','retirement-readback']:
  packet=raw/(name+'.json.gz')
  if packet.exists():
   value=json.loads(gzip.decompress(packet.read_bytes()));data=value if isinstance(value,list)else value.get('removed',[value])
   if data:write(out/(name+'.csv'),data)
   with (out/'analysis.md').open('a')as f:f.write('\n['+name+' host record]('+name+'.csv) adds no KVM execution.\n')
 return counts
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))

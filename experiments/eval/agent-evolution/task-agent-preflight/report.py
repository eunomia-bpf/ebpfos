#!/usr/bin/env python3
"""Audit proposal abstention, actual compilation, verification and charged work."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json,tarfile,zipfile
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('live',ROOT/'experiments/eval/agent-evolution/task-agent-live/report.py');live=importlib.util.module_from_spec(spec);spec.loader.exec_module(live)
rows=live.rows;write=live.write
PRIMARY=['always-forward','preflight-forward','preflight-reverse','always-reverse'];ARMS=PRIMARY+['retry-control','observed'];IMAGE='4ef3acb80f7487bdcdb7d29b26ae2fd1288bae04d8332f98b935861ff806ba0c'
def extract(raw,out):
 out.mkdir(parents=True,exist_ok=True);tables={};arm_counts=[];costs=[];comparisons=[];matches=[];arrivals=[];commands=[];body_inputs=[];all_checks=all_units=all_calls=all_loaded=all_released=0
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
   p=pp[0];mode='L'if arm in ['retry-control','observed']else'N';retry=4096 if mode=='L'else 0
   assert p['client']==mode and int(p['pid'])==s['selected_pid']and p['units']==p['completed']=='4096'and int(p['retries'])==retry and int(p['mmap_calls'])==int(p['munmap_calls'])==4096+retry and p['errors']=='0'and p['maps_before']==p['maps_after']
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
   if arm in PRIMARY:
    order=['2','1','0']if arm.endswith('reverse')else['0','1','2'];assert len(ee)==9 and len(dd)==3 and[(r['copy'],r['phase'])for r in ee]==[(c,p)for c in order for p in ['native-before','agent','native-after']]
    for position,copy in enumerate(order):
     group={x['phase']:x for x in ee if x['copy']==copy};decision=next(x for x in dd if x['copy']==copy);agent=group['agent'];work_ns=0
     assert int(group['native-before']['end_ns'])<int(agent['begin_ns'])<int(agent['end_ns'])<int(group['native-after']['begin_ns'])
     for form,e in group.items():
      assert int(e['wall_ns'])==int(e['end_ns'])-int(e['begin_ns'])>0 and int(e['position'])==position and int(e['cold_charge_ns'])==(cold if position==0 and form=='agent'else 0)
      previous=int(e['begin_ns']);shape=[('agent-main',65536),('agent-probe',64)]if form=='agent'else[(f'native-main-{form.removeprefix("native-")}',65536),(f'native-probe-{form.removeprefix("native-")}',64)]
      for phase,n in shape:
       w=next(x for x in ww if x['copy']==copy and x['phase']==phase);sample=next(x for x in ss if x['copy']==copy and x['phase']==phase and x['actor']=='0');version=0 if form=='agent'and proposed else-1;assert sample['client']=='N'and int(sample['version'])==version and int(sample['units'])==n and previous<int(w['begin_ns'])<int(w['end_ns'])<int(e['end_ns']);previous=int(w['end_ns']);matches.append(dict(arm=arm,copy=copy,form=form,phase=phase,units=n,version=version,matched=True))
       if form=='agent':work_ns+=int(w['wall_ns'])
     qualification=int(decision['decision_ns'])-int(decision['qualification_begin_ns'])if proposed else 0
     if proposed:assert int(agent['begin_ns'])<int(decision['qualification_begin_ns'])<int(decision['decision_ns'])<int(next(x for x in ww if x['copy']==copy and x['phase']=='agent-main')['begin_ns'])
     raw_agent=int(agent['wall_ns']);cold_charge=cold if position==0 else 0;retirement=retire if position==2 else 0;charged=raw_agent+cold_charge+retirement;b,a=int(group['native-before']['wall_ns']),int(group['native-after']['wall_ns']);remainder=raw_agent-work_ns-qualification;assert remainder>=0
     comparisons.append(dict(arm=arm,position=position,copy=copy,proposed=proposed,matched_units=65600,native_before_ns=b,native_after_ns=a,agent_wall_ns=raw_agent,cold_charge_ns=cold_charge,retirement_charge_ns=retirement,charged_agent_ns=charged,signed_saving_vs_faster_native_ns=min(b,a)-charged,scope='Complete same-task useful work; all actual profile/optional-source/load/qualification/restore/retirement charged; no causal/lifetime claim'))
     costs.extend(dict(arm=arm,copy=copy,component=name,charged_ns=n)for name,n in [('profile-and-optional-proposal',cold_charge),('qualification',qualification),('useful-work-windows',work_ns),('selection-checks-and-other-episode',remainder),('final-retirement',retirement)])
   else:assert not ee
   all_checks+=len(cc);all_units+=sum(int(r['completed'])for r in ss)+4096;all_calls+=sum(int(r['mmap_calls'])for r in ss)+int(p['mmap_calls']);all_loaded+=len(aa);all_released+=len(released)
   arm_counts.append(dict(arm=arm,primary=arm in PRIMARY,forced=forced,eligible=eligible,proposed=proposed,checks=len(cc),profile_units=4096,loaded_graphs=len(aa),released_graphs=len(released),cold_ns=cold,wait_ns=int(s['proposal_wait_end_ns'])-int(s['proposal_wait_begin_ns']),admission_ns=int(s['admission_end_ns'])-int(s['admission_begin_ns']),workload_units=sum(int(r['completed'])for r in ss),actual_mmap_calls=sum(int(r['mmap_calls'])for r in ss),scope='No-proposal arms retain native execution; zero admission credit, no placeholder objects'))
 assert len(body_inputs)==4 and all(x==body_inputs[0]for x in body_inputs)
 for n,data in tables.items():write(out/(n+'.csv'),data)
 for n,data in [('arm-counts',arm_counts),('cold-costs',arrivals),('live-compilation',commands),('episode-comparisons',comparisons),('cost-components',costs),('native-work-matches',matches)]:write(out/(n+'.csv'),data)
 for c in comparisons:assert sum(x['charged_ns']for x in costs if x['arm']==c['arm']and x['copy']==c['copy'])==c['charged_agent_ns']
 totals=[]
 for arm in PRIMARY:
  data=[x for x in comparisons if x['arm']==arm];totals.append(dict(arm=arm,episodes=3,proposed=data[0]['proposed'],positive_episodes=sum(x['signed_saving_vs_faster_native_ns']>0 for x in data),charged_agent_ns=sum(x['charged_agent_ns']for x in data),sum_signed_saving_ns=sum(x['signed_saving_vs_faster_native_ns']for x in data)))
 write(out/'episode-totals.csv',totals);diagnostic=live.observed_control(raw,out)
 raw_worker=json.loads(gzip.decompress((raw/'raw-control-disassembly.json.gz').read_bytes()));assert not raw_worker['calls']and not raw_worker['tls'];write(out/'raw-control-code.csv',[dict(functions=len(raw_worker['symbols']),direct_calls=0,tls_operands=0,scope=raw_worker['scope'])])
 counts=dict(kvm_boots=6,primary_boots=4,diagnostic_boots=2,checks=all_checks,failed_checks=0,completed_allocation_units=all_units,actual_mmap_calls=all_calls,source_compositions=4,early_declines=2,loaded_graphs=all_loaded,released_graphs=all_released,observed_compiled_mmap_calls=diagnostic['mmap_calls'],observed_compiled_munmap_calls=diagnostic['munmap_calls'],new_whole_image_credit=0,new_component_demonstrations=0)
 write(out/'counts.csv',[dict(metric=k,value=v)for k,v in counts.items()]);write(out/'research-questions.csv',[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in [('coverage','Same two exports observed; abstention has zero graphs','observed-entry.csv;arm-counts.csv','No new names or closure'),('overhead','Actual cold and complete same-task episodes retained','cold-costs.csv;cost-components.csv','No isolated binding cost; tools/startup/common setup excluded'),('switching','Only verified actual views are selected; abstention remains native','requests.csv;sharing.csv','Sequential shared-mm work; no machine-wide pause bound'),('safety','Both zero-retry decline and positive retry proposal execute; all source bytes, real metadata, functional checks and release retained','preflight.csv;checks.csv;admissions.csv;releases.csv','Heuristic is not verification, policy proof or future workload guarantee'),('usefulness','Avoid optional proposal work on an already one-call native workload','episode-totals.csv;arm-counts.csv','Finite fixed-template objective and sequential shared-host boots; no causal/lifetime claim')]])
 table='\n'.join(f"| {r['arm']} | {int(r['proposed'])} | {r['loaded_graphs']} | {r['cold_ns']/1e6:.3f} | {r['wait_ns']/1e6:.3f} | {r['checks']} |"for r in arm_counts)
 signed='\n'.join(f"| {r['arm']} | {r['positive_episodes']}/3 | {r['sum_signed_saving_ns']/1e9:+.3f} |"for r in totals)
 (out/'analysis.md').write_text(f'''# Native profiling can decline an unhelpful proposal before compilation

Raw:`{raw.relative_to(ROOT)}/`. Six real KVM boots use the same controller and unchanged4ef3acb80f74 image,4CPUs/2GiB,actual tsc before/after and guest CLOCK_MONOTONIC. Four primary boots run always-forward,preflight-forward,preflight-reverse,always-reverse on the same already-aligned N client. A positive retry-control boot uses the raw-hint L client;one separate probe boot witnesses actual compiled entries. This continues the existing no-hook memory component and [cold-inclusive horizon result](../task-agent-cold-horizon/analysis.md),including its330ms kept loss. It changes a userspace agent’s proposal decision,not kernel dispatch or verifier semantics.

The shared helper asks whether a completed native profile has observed retries and more calls than units. The profile actually executes4096 allocations. In both primary preflight boots,the already-aligned client uses4096 calls with0 retries;the agent declines before emitting a host compilation event. In the forced controls,the same observation is retained but preparation still occurs,followed by normal verification and measured qualification. This deliberately isolates the earlier-versus-later refusal objective. The retry-control observes8192 calls/4096 retries and does propose through the same helper,so abstention is not a disconnected always-native path. This necessary call-count opportunity test does not predict future timing or prove policy correctness. [Actual profile](profile.csv),[decision](preflight.csv),[all arms](arm-counts.csv).

| Boot | Propose | Real graphs | Actual cold ms | Live source/delivery wait ms | Checks |
|---|---:|---:|---:|---:|---:|
{table}

Every proposed body is freshly composed after that same PID’s native profile,delivered over binary serial and admitted by the ordinary loader/verifier. Exact arrived bytes equal the compiled body in all four proposing boots. The existing scalar hint policy changes only mmap’s pure hint argument;munmap remains its unchanged Linux-derived body. Both exports switch together through immutable per-task views. The two abstaining boots have no compiler callback,no received object,no manager/view/admission and no selection requests. They gain no admission or placeholder credit;their actual work stays native. The source is available to the launcher but no proposal is present in any initial guest filesystem. [Fresh commands](live-compilation.csv),[cold costs](cold-costs.csv),[real admissions](admissions.csv),[requests](requests.csv).

| Primary boot | Positive charged episodes | Signed sum vs faster native s |
|---|---:|---:|
{signed}

Each native-before,agent,native-after episode on the same selected task completes65536 already-aligned allocation units plus a64-unit probe. Three independent resident original/proposal pairs are used in each forced boot;their initial qualification executes original/proposal/original4096-unit trials. Fewer calls fails after the first round because native and proposed both use one mmap per unit;all forced primary proposals therefore refuse after real verification/qualification. Abstention avoids those optional stages and keeps native code. Neither arm shortens useful work. All refusals,each signed comparison and both native neighbors remain. [Useful-work matches](native-work-matches.csv),[trials](trials.csv),[decisions](decisions.csv),[signed episodes](episode-comparisons.csv). Copy order is reversed as recorded;shared-host scheduling,code placement,execution history and the different refusal paths prevent causal or future-profit claims.

Actual profile/preparation and optional source/delivery/admission are charged once to the first consumed copy. Qualification,useful windows,held native control probes,selections,checks/reporting and restoration remain inside actual agent wall. Final retirement is charged once to the last copy,including the empty native-only path’s measured reporting overhead. [Cost partition](cost-components.csv) sums exactly to each charged total. Host command times are nested within the guest wait and never added across clocks. Installed tools/harness builds,startup and common backing/CLONE_VM setup remain excluded,as do native oracle windows. These are charged guest episodes,not agent-lifetime profit or a production delivery price. Avoided compiler invocations and graph loads are actual counts;cross-boot elapsed differences are not isolated compiler savings.

All {all_checks:,} checks pass over {all_units:,} completed allocation units including native profiles;all {all_released} actual graph instances release. The native control shares the actual CLONE_VM address space but has its own stack,descriptors,PID/group and raw-syscall-only worker. Private marker,actual bytes,addresses,VMA restoration,retries and completion counts are checked;worker disassembly has0 direct calls/FS/GS operands. [Sharing](sharing.csv),[worker](raw-control-code.csv),[functional samples](samples.csv),[release](releases.csv). Work is sequential;finite checks do not prove concurrent compatibility,arbitrary policy safety or all-eBPF mm closure. Native Linux still owns permission,locking and lifetime checks.

The separate probe observes960 compiled mmap+960 compiled munmap calls across all twelve exact selected-PID slots and0 native-control hits;its instrumented timings enter no benefit table. [Witnesses](observed-entry.csv),[diagnostic checks](observed-checks.csv),[diagnostic metadata](observed-programs.csv),[diagnostic releases](observed-releases.csv). The positive retry-control adds actual source/verification and qualification evidence;its timings enter no primary comparison. Existing algorithm demonstrations stay two,memory exports two,and distinct link gains0.

[Five research questions](research-questions.csv) keep scopes separate. [Matched ordinary-call cost](../task-component-cost/analysis.md),[switching progress tails](../task-switch-matrix/analysis.md) and [earlier cold-inclusive usefulness](../task-agent-cold-horizon/analysis.md) remain independent evidence. Selection durations in requests are synchronous API spans,not global pause or ordinary-call cost. No kernel,verifier,JIT,KOperation,code cache or budget change;inherited2048 subprograms versus upstream256 and million instructions remain disclosed. Raw contains compressed commands,serial,tables,normal verifier metadata and source/prepared/initial-guest/derived-arrival archives;no canonical IR/BTF/image copy. Replay`run.py --prepare`,six`--state STATE --arm ARM`,then`report.py --raw RAW --out OUT`.
''')
 for name in ['reader-controls','reader-backward-readback']:
  p=raw/(name+'.json.gz')
  if p.exists():
   data=json.loads(gzip.decompress(p.read_bytes()));write(out/(name+'.csv'),data if isinstance(data,list)else[data])
   with(out/'analysis.md').open('a')as f:f.write('\n[Host '+name+']('+name+'.csv) add no KVM execution.\n')
 p=raw/'retirement.json.gz'
 if p.exists():
  r=json.loads(gzip.decompress(p.read_bytes()));write(out/'retirement.csv',r['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter pushed result`'+r['result_commit']+'`,'+str(r['archives_compared'])+' archived members matched;the completed owned build and older demand full raw were removed after analysis/CSV readback. [Allocated-file retirements](retirement.csv) are not net physical bytes freed. Latest cold-horizon/preflight full raws,six minimal replay inputs and active census remain.\n')
 p=raw/'post-retirement-readback.json.gz'
 if p.exists():
  write(out/'retirement-readback.csv',[json.loads(gzip.decompress(p.read_bytes()))])
  with(out/'analysis.md').open('a')as f:f.write('\n[Post-retirement readback](retirement-readback.csv) reproduces both retained CSV sets with removed paths absent;no new KVM calls.\n')
 return counts
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))

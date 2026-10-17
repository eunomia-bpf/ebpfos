#!/usr/bin/env python3
"""Recompute fresh decisions and distinguish deployed rollback from pilot refusal."""
from pathlib import Path
import argparse,gzip,importlib.util,json,statistics,tarfile
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('reuse',ROOT/'experiments/eval/agent-evolution/task-agent-reuse/report.py');reuse=importlib.util.module_from_spec(spec);spec.loader.exec_module(reuse)
def distribution(values):
 v=sorted(values);return dict(samples=len(v),minimum_ns=v[0],median_ns=statistics.median(v),maximum_ns=v[-1])
def extract(raw,out,arms=('forward','reverse'),emit_analysis=True,live_proposal=False):
 out.mkdir(parents=True,exist_ok=True);tables={};models=[];comparisons=[];summaries=[];latencies=[];exports=[];attempts=[];total_checks=units=calls=0
 with tarfile.open(raw/'prepared-inputs.tar.gz')as prepared,tarfile.open(raw/'guest-launch-inputs.tar.gz')as guests,tarfile.open(ROOT/'results/wk-task-agent-20261017T100419Z/prepared-inputs.tar.gz')as base:
  for name in ['v0.o','task-manager.o','fields.tsv','policy-native.o']+([]if live_proposal else['v1.o']):assert prepared.extractfile(name).read()==base.extractfile(name).read(),name
  for arm in arms:
   for name in ['controller','v0.o','task-manager.o','fields.tsv']+([]if live_proposal else['v1.o']):assert prepared.extractfile(name).read()==guests.extractfile(f'guest/{arm}-guest/fs/{name}').read(),(arm,name)
 for arm in arms:
  f=raw/arm;s=json.loads(gzip.decompress((f/'summary.json.gz').read_bytes()));assert int(gzip.decompress((f/'controller.rc.gz').read_bytes()))==s['errors']==0 and bool(s['reverse'])==arm.endswith('reverse')and s['selected_pid']!=s['control_pid']and s['clock']=='CLOCK_MONOTONIC'
  legacy_units=int(s.get('legacy_units',1048576));assert 0<legacy_units<=4194304
  for when in ['before','after']:assert gzip.decompress((f/f'clock-{when}.gz').read_bytes()).strip()==b'tsc'
  command=json.loads(gzip.decompress((raw/f'{arm}-command.json.gz').read_bytes()));assert command['image_sha256']=='4ef3acb80f7487bdcdb7d29b26ae2fd1288bae04d8332f98b935861ff806ba0c'
  data={name:reuse.rows(f/(name+'.csv.gz'))for name in ['checks','samples','windows','requests','admissions','trials','decisions','releases']}
  for name,rows in data.items():tables.setdefault(name,[]).extend(dict(arm=arm,**r)for r in rows)
  cc,ss,ww,rr,aa,tt,dd,release=[data[k]for k in ['checks','samples','windows','requests','admissions','trials','decisions','releases']]
  assert all(r['passed']=='1'and r['actual']==r['expected']for r in cc)
  assert len(ss)==2*len(ww)and len(ww)==3*len(tt)+(36 if s.get('matched_episodes',False)else 24)and len(rr)==3*len(tt)+12 and len(dd)==6 and len(aa)==len(release)==6*s.get('exports_per_view',1)
  assert len({r['target']for r in aa})==len(aa) and all(r['load_rc']=='0'and int(r['view_fd'])>0 for r in aa)and all(r['released']=='1'for r in release)and {r['program_id']for r in aa}=={r['program_id']for r in release}
  for row in ss:
   actor=int(row['actor']);assert int(row['pid'])==s['control_pid'if actor else'selected_pid']and row['completed']==row['units']and row['errors']=='0'and row['maps_before']==row['maps_after']and int(row['maps_before'])>0 and int(row['duration_ns'])>0
   count=int(row['units']);retry=count if row['client']=='L'and row['version']!='1'else 0
   assert int(row['retries'])==retry and int(row['mmap_calls'])==int(row['munmap_calls'])==count+retry
   if actor:assert row['version']=='-1'and count==64
  for row in ww:
   matching=[r for r in ss if r['copy']==row['copy']and r['phase']==row['phase']and r['actor']=='0'];assert len(matching)==1
   match=matching[0];assert all(match[k]==row[k]for k in ['client','version','units'])and int(row['wall_ns'])==int(row['end_ns'])-int(row['begin_ns'])>int(match['duration_ns'])
  for row in rr:assert row['rc']=='0'and int(row['wall_ns'])==int(row['end_ns'])-int(row['begin_ns'])>0
  order=['2','1','0']if arm.endswith('reverse')else['0','1','2'];assert [r['copy']for r in dd if r['client']=='L']==order
  arm_models=[]
  for position,copy in enumerate(order):
   window={r['phase']:r for r in ww if r['copy']==copy};sample={r['phase']:r for r in ss if r['copy']==copy and r['actor']=='0'};previous=False
   for client in ['L','N']:
    prefix='initial'if client=='L'else'monitor';decision=next(r for r in dd if r['copy']==copy and r['client']==client);timing=fewer=True;saving=[]
    selected_trials=[r for r in tt if r['copy']==copy and r['client']==client];rounds=len(selected_trials);assert 1<=rounds<=3 and [int(r['round'])for r in selected_trials]==list(range(rounds))
    for round in range(rounds):
     trial=next(r for r in tt if r['copy']==copy and r['client']==client and int(r['round'])==round)
     before,proposal,after=[sample[f'{prefix}{round}-{suffix}']for suffix in ['before','proposal','after']];assert [r['version']for r in [before,proposal,after]]==['0','1','0']and all(r['units']=='4096'and r['client']==client for r in [before,proposal,after])
     b,p,a=[int(r['duration_ns'])for r in [before,proposal,after]];bc,pc,ac=[int(r['mmap_calls'])for r in [before,proposal,after]];fast=p*100<min(b,a)*95;less=pc<bc and pc<ac;timing&=fast;fewer&=less;saving.append(max(0,min(b,a)-p))
     assert [int(trial[k])for k in ['original_before_ns','proposal_ns','original_after_ns','original_before_calls','proposal_calls','original_after_calls']]==[b,p,a,bc,pc,ac]and bool(int(trial['timing_pass']))==fast and bool(int(trial['fewer_calls']))==less and bool(int(trial['passing']))==(fast and less)
     if s.get('short_circuit',False)and round+1<rounds:assert fast and less
    if s.get('short_circuit',False):assert rounds==3 or not(timing and fewer)
    else:assert rounds==3
    begin=int(decision['qualification_begin_ns']);end=int(decision['decision_ns']);cold=int(decision['cold_charge_ns']);qualified=int(decision['qualification_ns']);remaining=legacy_units if client=='L'else 65536
    assert cold==(int(s['cold_end_ns'])-int(s['cold_begin_ns'])if position==0 and client=='L'else 0)and qualified==end-begin+cold>0
    assert begin<int(window[prefix+'0-before']['begin_ns'])<int(window[prefix+str(rounds-1)+'-after']['end_ns'])<end
    gain=min(saving);fits=gain*remaining>qualified*4096;keep=timing and fewer and fits
    assert int(decision['position'])==position and bool(int(decision['was_kept']))==previous and bool(int(decision['timing_pass']))==timing and bool(int(decision['fewer_calls']))==fewer and int(decision['minimum_saving_per4096_ns'])==gain and int(decision['remaining_units'])==remaining and bool(int(decision['cost_fits']))==fits and bool(int(decision['keep']))==keep
    publication=next(r for r in rr if r['copy']==copy and r['phase']==prefix+('-keep'if keep else'-rollback'));assert int(publication['version'])==int(keep)and int(publication['begin_ns'])>end
    phase='deployed-legacy'if client=='L'else'after-monitor';assert int(sample[phase]['version'])==int(keep)and int(sample[phase]['units'])==remaining and int(window[phase]['begin_ns'])>int(publication['end_ns'])
    model=dict(arm=arm,position=position,copy=copy,client=client,was_kept=previous,timing_pass=timing,fewer_calls=fewer,cost_fits=fits,keep=keep,post_deployment_rollback=client=='N'and previous and not keep,minimum_saving_per4096_ns=gain,qualification_ns=qualified,cold_charge_ns=cold,remaining_units=remaining)
    models.append(model);arm_models.append(model);previous=keep
   initial=next(r for r in arm_models if r['copy']==copy and r['client']=='L');monitor=next(r for r in arm_models if r['copy']==copy and r['client']=='N');assert not monitor['fewer_calls']and not monitor['keep']
   assert int(sample['shifted-existing-view']['version'])==int(initial['keep'])and sample['shifted-existing-view']['client']=='N'
   assert not any(int(window['deployed-legacy']['end_ns'])<int(r['begin_ns'])<int(window['shifted-existing-view']['end_ns'])for r in rr if r['copy']==copy)
   assert sample['rollback-raw-probe']['version']=='0'and sample['rollback-raw-probe']['retries']==sample['rollback-raw-probe']['units']=='64'
   b,p,a=[int(sample[k]['duration_ns'])for k in ['native-legacy-before','deployed-legacy','native-legacy-after']]
   comparisons.append(dict(arm=arm,copy=copy,initial_keep=initial['keep'],post_deployment_rollback=monitor['post_deployment_rollback'],units=legacy_units,native_before_ns=b,deployed_ns=p,native_after_ns=a,deployed_over_native_mean=2*p/(b+a),signed_saving_vs_faster_native_ns=min(b,a)-p,initial_qualification_ns=initial['qualification_ns'],monitor_qualification_ns=monitor['qualification_ns'],observed_gain_exceeds_initial_qualification=min(b,a)-p>initial['qualification_ns'],observed_gain_exceeds_both_qualifications=min(b,a)-p>initial['qualification_ns']+monitor['qualification_ns'],scope='Steady legacy loop; qualification/cold/monitoring/retirement are separate; no net lifetime profit'))
   for version in range(2):
    members=[r for r in aa if r['copy']==copy and int(r['version'])==version];assert len(members)==s.get('exports_per_view',1)
    for index,member in enumerate(members):
     prefix=f'v{2*int(copy)+version}-f{index}'if s.get('exports_per_view',1)>1 else f'copy{copy}-version{version}'
     name=member.get('function','__x64_sys_mmap')
     exports.append(dict(arm=arm,copy=copy,version=version,**next(r for r in reuse.rows(f/(prefix+'.exports.csv.gz'))if r['function']==name)))
  total_checks+=len(cc);units+=sum(int(r['completed'])for r in ss);calls+=sum(int(r['mmap_calls'])for r in ss)
  summaries.append(dict(arm=arm,initial_keeps=sum(r['keep']for r in arm_models if r['client']=='L'),initial_refusals=sum(not r['keep']for r in arm_models if r['client']=='L'),post_deployment_rollbacks=sum(r['post_deployment_rollback']for r in arm_models),monitor_keeps=sum(r['keep']for r in arm_models if r['client']=='N'),qualification_ns=sum(r['qualification_ns']for r in arm_models),cold_load_ns=int(s['cold_end_ns'])-int(s['cold_begin_ns']),checks=len(cc),loaded=len(aa),released=len(release)))
  for phase in sorted({r['phase']for r in rr}):latencies.append(dict(arm=arm,phase=phase,**distribution([int(r['wall_ns'])for r in rr if r['phase']==phase]),scope='Selection API only; not call overhead or machine-wide pause'))
  attempts.append(dict(stage='KVM',arm=arm,rc=0,new_source_compositions=int(live_proposal),image_sha256=command['image_sha256'],clock='CLOCK_MONOTONIC',actual_before='tsc',actual_after='tsc'))
 for name,records in tables.items():reuse.write(out/(name+'.csv'),records)
 build=json.loads(gzip.decompress((raw/'controller-build.json.gz').read_bytes()));assert build['rc']==0;attempts.insert(0,dict(stage='host-controller-build',arm='both',rc=0,new_source_compositions=0))
 counts=dict(kvm_boots=len(arms),checks=total_checks,failed_checks=0,allocation_units=units,mmap_calls=calls,loaded_bodies=len(tables['admissions']),released_graphs=len(tables['releases']),initial_keeps=sum(r['keep']for r in models if r['client']=='L'),post_deployment_rollbacks=sum(r['post_deployment_rollback']for r in models),monitor_keeps=sum(r['keep']for r in models if r['client']=='N'),kept_loops_not_repaying_initial_qualification=sum(r['initial_keep']and not r['observed_gain_exceeds_initial_qualification']for r in comparisons),new_component_demonstrations=0,new_whole_image_credit=0)
 for name,records in [('models',models),('legacy-comparisons',comparisons),('summary',summaries),('selection-latency',latencies),('exports',exports),('attempts',attempts),('counts',[dict(metric=k,value=v)for k,v in counts.items()])]:reuse.write(out/(name+'.csv'),records)
 if not emit_analysis:return counts
 reuse.write(out/'research-questions.csv',[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in [('coverage','Twelve original/proposal graph instances re-admit; no new names','admissions.csv;exports.csv','Retained source objects and checked native callees'),('overhead','Legacy deployment/native loops and all actual qualification/cold costs retained','legacy-comparisons.csv;models.csv','Not net agent-lifetime profit; no isolated binding cost'),('switching','Retained view spans actual input change; fresh monitor restores original; graphs release','windows.csv;requests.csv;releases.csv','Two held tasks; no asynchronous shared-state composition'),('safety','Data/alignment/call/resource checks and original raw-hint behavior after restore','checks.csv;samples.csv','Native state owner retained; finite executed inputs'),('usefulness','Prior keep may become an actual post-deployment rollback when no fewer calls remain','models.csv;trials.csv','Scripted workload transition and fixed scalar template; future decisions unproved')]])
 table='\n'.join(f"| {r['arm']} | {r['initial_keeps']} | {r['initial_refusals']} | {r['post_deployment_rollbacks']} | {r['monitor_keeps']} | {r['qualification_ns']/1e9:.3f} |"for r in summaries)
 adverse=[r for r in comparisons if r['initial_keep']and not r['observed_gain_exceeds_initial_qualification']]
 economic=f"{len(adverse)} of{counts['initial_keeps']} kept legacy loops fail even the limited observed-gain-versus-initial-qualification comparison."
 for r in adverse:economic+=f" {r['arm']} copy{r['copy']} saves{r['signed_saving_vs_faster_native_ns']/1e6:.3f}ms against its faster native neighbor,but initial qualification costs{r['initial_qualification_ns']/1e6:.3f}ms and later monitoring{r['monitor_qualification_ns']/1e6:.3f}ms."
 (out/'analysis.md').write_text(f'''# Post-deployment feedback after the workload changes

Two new real KVM boots test the existing no-hook mmap agent after deployment. The unchanged held process first executes legacy unaligned-hint requests,then changes to already-aligned inputs **while its chosen component view remains selected**. The controller does not use the mode label to force a keep/refusal:each decision recomputes the same strict objective from new original/proposal/original measurements. Three4096-unit trials must each beat both original neighbors by more than5%,use fewer actual mmap calls,and project enough saving over the actual remaining work to repay measured qualification. The original scalar proposal/source objects are reused;no new source search or image admission gain is claimed.

| Boot | Initial keeps /3 | Initial refusals | Actual post-deployment rollbacks | Monitor keeps | Total charged qualification s |
|---|---:|---:|---:|---:|---:|
{table}

Across six loaded-copy decisions,{counts['initial_keeps']} initially keep and{counts['post_deployment_rollbacks']} of those deployments later roll back after the input shift. Initial refusals are separate;they cannot count as post-deployment recovery. In the shifted workload,original and proposal both need exactly one mmap per completed allocation,so every monitor fails the unchanged fewer-call objective even if some timing samples look favorable. This is an actual measured feedback decision,not a host-only posthoc rule. [Recomputed models](models.csv), [all trials](trials.csv), [all issued decisions](decisions.csv), [per-boot outcomes](summary.csv).

Each initial choice executes1,048,576 further legacy allocations. The subsequent65,536 aligned allocations execute before any monitor selection;the request timeline contains no intervening switch. Fresh monitoring then chooses a view for65,536 more aligned allocations. All six final choices restore original code. A64-unit raw-hint probe on that same process now retries64 times,confirming original behavior again;the held unselected process remains native throughout. [Every sample](samples.csv), [window times](windows.csv), [selection requests](requests.csv). This is two processes with shared backing but distinct mm/VMA trees,not arbitrary shared-kernel-state or asynchronous version propagation.

Cold loading all six real graphs is charged once to the first initial decision in each boot. Qualification clocks include the three bracketed trials,selection,held-control probes,checks and reporting;the first adds the measured cold wall. Neither decision uses the earlier calibration CSV. Host source composition from the original study,KVM startup,shared-backing/fork setup and final graph retirement are outside these qualification clocks. [Legacy deployment/native brackets](legacy-comparisons.csv) retain steady loops and adverse signed differences separately from both initial and monitor costs. These are not full agent-lifetime net savings. Native-before/after order remains fixed within each copy;copy consumption reverses across boots,with distinct JIT placements,history and shared-host contention. No favorable copy or timing-only monitor result is promoted into general profit.

{economic} Adverse forecast outcomes remain despite passing the earlier strict local gate;later rollback cannot refund sunk measurement work. The comparison excludes retirement/setup and is not a causal attribution of drift or a complete cost model.

All{counts['checks']:,} checks pass over{counts['allocation_units']:,} allocation units and{counts['mmap_calls']:,} actual mmap/munmap calls. Exact aligned addresses,shared contents,held PIDs and restored VMA counts remain checked. Legacy selected proposals reduce two calls to one;aligned requests have no call-count improvement. Twelve real graph instances admit and release. [Admission/exports](admissions.csv), [release observations](releases.csv), [five research questions](research-questions.csv). This remains the same second bounded no-hook function loop;demonstration count stays two. No new whole-image links or proof of general policy correctness.

[Selection API latency](selection-latency.csv) stays separate from ordinary-call cost and machine-wide pause. The [identical-input syscall study](../task-entry-identical/analysis.md) and [dense progress measurements](../switch-continuity-dense/analysis.md) retain those scopes. Work-loop timers here include client policy/retry computation,mmap,byte checks and munmap. All boots use checked CLOCK_MONOTONIC,actualTSC before/after,4CPUs/2GiB and the same retained4ef3acb80f74 image. No new verifier/JIT/kernel/KOperation or budget;the inherited2048-subprogram ceiling versus upstream256 and million-instruction limit remain unchanged. Native mmap still owns permission,locking and lifetime validation.

Raw:`{raw.relative_to(ROOT)}/`:one actual controller/source/object archive,both guest launch inputs,commands/serial,real verifier/JIT exports and full tables. No canonical IR/BTF/image copied. [Attempts](attempts.csv). Replay:`run.py --prepare`,then`--state STATE` and`--state STATE --reverse`;read with`report.py --raw RAW --out OUT`.
''')
 controls=raw/'reader-controls.json.gz'
 if controls.exists():
  records=json.loads(gzip.decompress(controls.read_bytes()));assert all(r['rejected']for r in records);reuse.write(out/'reader-controls.csv',records)
  with(out/'analysis.md').open('a')as f:f.write('\nHost reader controls falsify a final monitor keep or an actual call count;both refuse extraction. [Controls](reader-controls.csv) add no KVM result.\n')
 receipt=raw/'retirement.json.gz'
 if receipt.exists():
  retired=json.loads(gzip.decompress(receipt.read_bytes()));reuse.write(out/'retirements.csv',retired['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter result commit`'+retired['result_commit']+'` was pushed,the completed owned build and older reuse-order full raw were retired after archive/readback checks. [Retirements](retirements.csv) retain allocated regular-file counts;latest identical-entry/regime full raws and the active census remain.\n')
 return counts
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()

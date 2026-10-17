#!/usr/bin/env python3
"""Recompute complete guest episode costs with matched native work."""
from pathlib import Path
import argparse,gzip,importlib.util,json
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('regime',ROOT/'experiments/eval/agent-evolution/task-agent-regime/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
def extract(raw,out,live_proposal=False,arms=('forward','reverse')):
 counts=base.extract(raw,out,emit_analysis=False,live_proposal=live_proposal,arms=arms);episodes=[];comparisons=[];components=[];native_matches=[];publication=[];cold_total=retirement_total=0
 for arm in arms:
  f=raw/arm;s=json.loads(gzip.decompress((f/'summary.json.gz').read_bytes()));assert s['matched_episodes']and s['short_circuit']
  legacy_units=int(s.get('legacy_units',1048576))
  ee=base.reuse.rows(f/'episodes.csv.gz');ss=base.reuse.rows(f/'samples.csv.gz');ww=base.reuse.rows(f/'windows.csv.gz');rr=base.reuse.rows(f/'requests.csv.gz');dd=base.reuse.rows(f/'decisions.csv.gz')
  cold=int(s['cold_end_ns'])-int(s['cold_begin_ns']);retirement=int(s['retirement_end_ns'])-int(s['retirement_begin_ns']);assert cold>0 and retirement>0
  cold_total+=cold;retirement_total+=retirement
  assert len(ee)==9
  order=['2','1','0']if arm.endswith('reverse')else['0','1','2'];assert[(r['copy'],r['phase'])for r in ee]==[(copy,phase)for copy in order for phase in ['native-before','agent','native-after']]
  for position,copy in enumerate(order):
   e={r['phase']:r for r in ee if r['copy']==copy};w={r['phase']:r for r in ww if r['copy']==copy};d={r['client']:r for r in dd if r['copy']==copy}
   for phase,row in e.items():
    begin,end=int(row['begin_ns']),int(row['end_ns']);assert int(row['position'])==position and int(row['wall_ns'])==end-begin>0
    expected_cold=cold if phase=='agent'and position==0 else 0;assert int(row['cold_charge_ns'])==expected_cold
    episodes.append(dict(arm=arm,**row))
   before,agent,after=[e[k]for k in ['native-before','agent','native-after']]
   assert int(before['end_ns'])<int(agent['begin_ns'])<int(agent['end_ns'])<int(after['begin_ns'])
   initial,monitor=d['L'],d['N'];assert int(agent['begin_ns'])<int(initial['qualification_begin_ns'])<int(initial['decision_ns'])<int(monitor['qualification_begin_ns'])<int(monitor['decision_ns'])<int(agent['end_ns'])
   restore=next(r for r in rr if r['copy']==copy and r['phase']=='restore-native');assert int(restore['version'])==-1 and int(restore['end_ns'])<int(agent['end_ns'])
   forms={}
   for side in ['before','after']:
    forms['native-'+side]=[(f'native-legacy-{side}','L',legacy_units,-1),(f'native-aligned-{side}','N',65536,-1),(f'native-aligned-second-{side}','N',65536,-1),(f'native-raw-{side}','L',64,-1)]
   forms['agent']=[('deployed-legacy','L',legacy_units,int(initial['keep'])),('shifted-existing-view','N',65536,int(initial['keep'])),('after-monitor','N',65536,int(monitor['keep'])),('rollback-raw-probe','L',64,0)]
   agent_work=0
   for form,shape in forms.items():
    bound=e[form];previous=int(bound['begin_ns'])
    for phase,client,units,version in shape:
     samples=[r for r in ss if r['copy']==copy and r['phase']==phase and r['actor']=='0'];assert len(samples)==1;sample=samples[0];window=w[phase]
     assert sample['client']==client and int(sample['version'])==version and int(sample['completed'])==int(sample['units'])==units
     assert previous<int(window['begin_ns'])<int(window['end_ns'])<int(bound['end_ns']);previous=int(window['end_ns'])
     native_matches.append(dict(arm=arm,position=position,copy=copy,form=form,phase=phase,client=client,units=units,version=version,mmap_calls=int(sample['mmap_calls']),matched_logical_work=True,scope='Same held task/input modes/counts; native and compiled histories remain different'))
     if form=='agent':agent_work+=int(window['wall_ns'])
    if form!='agent':assert not any(int(bound['begin_ns'])<int(r['begin_ns'])<int(bound['end_ns'])for r in rr if r['copy']==copy)
   assert len({sum(x[2]for x in shape)for shape in forms.values()})==1
   raw_wall=int(agent['wall_ns']);cold_charge=int(agent['cold_charge_ns']);retirement_charge=retirement if position==2 else 0;charged=raw_wall+cold_charge+retirement_charge
   b,a=int(before['wall_ns']),int(after['wall_ns']);initial_wall=int(initial['qualification_ns'])-int(initial['cold_charge_ns']);monitor_wall=int(monitor['qualification_ns']);remainder=raw_wall-agent_work-initial_wall-monitor_wall;assert remainder>=0
   comparisons.append(dict(arm=arm,position=position,copy=copy,initial_keep=bool(int(initial['keep'])),post_deployment_rollback=bool(int(monitor['was_kept']))and not bool(int(monitor['keep'])),matched_units=legacy_units+131136,native_before_ns=b,agent_episode_ns=raw_wall,native_after_ns=a,cold_charge_ns=cold_charge,retirement_charge_ns=retirement_charge,charged_agent_ns=charged,signed_saving_vs_faster_native_ns=min(b,a)-charged,signed_saving_vs_native_mean_ns=(b+a)/2-charged,agent_over_native_mean=2*charged/(b+a),scope='Observed guest episode plus graph lifecycle; composition/startup/common setup/oracle windows excluded; no causal or lifetime-profit estimate'))
   components.extend([dict(arm=arm,position=position,copy=copy,component=name,charged_ns=duration)for name,duration in [('cold-load',cold_charge),('initial-qualification-without-cold',initial_wall),('useful-work-windows',agent_work),('monitor-qualification',monitor_wall),('selection-and-other-episode-overhead',remainder),('final-graph-retirement',retirement_charge)]])
  assert int(s['retirement_begin_ns'])>max(int(r['end_ns'])for r in ee)
  for phase in ['initial-keep','initial-rollback','monitor-rollback','restore-native']:
   values=[int(r['wall_ns'])for r in rr if r['phase']==phase]
   if values:publication.append(dict(arm=arm,phase=phase,**base.distribution(values),scope='Synchronous selection API; not ordinary-call cost or a machine-wide pause'))
 assert sum(r['cold_charge_ns']for r in comparisons)==cold_total and sum(r['retirement_charge_ns']for r in comparisons)==retirement_total
 assert all(sum(c['charged_ns']for c in components if c['arm']==r['arm']and c['copy']==r['copy'])==r['charged_agent_ns']for r in comparisons)
 for name,data in [('episodes',episodes),('episode-comparisons',comparisons),('cost-components',components),('native-work-matches',native_matches),('publication-cost',publication)]:base.reuse.write(out/(name+'.csv'),data)
 totals=[]
 for arm in arms:
  data=[r for r in comparisons if r['arm']==arm];totals.append(dict(arm=arm,episodes=len(data),initial_keeps=sum(r['initial_keep']for r in data),post_deployment_rollbacks=sum(r['post_deployment_rollback']for r in data),positive_signed_episodes=sum(r['signed_saving_vs_faster_native_ns']>0 for r in data),native_before_ns=sum(r['native_before_ns']for r in data),native_after_ns=sum(r['native_after_ns']for r in data),charged_agent_ns=sum(r['charged_agent_ns']for r in data),sum_signed_saving_vs_faster_native_ns=sum(r['signed_saving_vs_faster_native_ns']for r in data)))
 base.reuse.write(out/'episode-totals.csv',totals)
 build=json.loads(gzip.decompress((raw/'controller-build.json.gz').read_bytes()))
 base.reuse.write(out/'phase-scope.csv',[
  dict(phase='controller-build',clock='host monotonic',wall_ns=build['wall_ns'],charged_to_agent=False,note='Diagnostic harness build; not component source composition'),
  dict(phase='native-oracle-episodes',clock='guest CLOCK_MONOTONIC',wall_ns=sum(r['native_before_ns']+r['native_after_ns']for r in comparisons),charged_to_agent=False,note='Measurement controls; actual complete work remains in the raw counts'),
  dict(phase='cold-graph-load',clock='guest CLOCK_MONOTONIC',wall_ns=cold_total,charged_to_agent=True,note='Once per boot, allocated to first consumed copy'),
  dict(phase='final-graph-retirement',clock='guest CLOCK_MONOTONIC',wall_ns=retirement_total,charged_to_agent=True,note='Once per boot, allocated to last consumed copy'),
  dict(phase='component-source-composition',clock='',wall_ns='',charged_to_agent=False,note='Retained original/proposal; not rerun or priced by this experiment'),
  dict(phase='KVM-startup-and-common-backing-fork-setup',clock='',wall_ns='',charged_to_agent=False,note='Outside measured episode; no lifetime-profit claim')])
 counts.update(matched_agent_episodes=len(comparisons),matched_native_episodes=2*len(comparisons),positive_signed_episodes=sum(r['signed_saving_vs_faster_native_ns']>0 for r in comparisons),charged_cold_load_ns=cold_total,charged_retirement_ns=retirement_total)
 base.reuse.write(out/'counts.csv',[dict(metric=k,value=v)for k,v in counts.items()])
 base.reuse.write(out/'research-questions.csv',[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in [
  ('coverage','Same original/proposal bodies admit and release; no new original name','admissions.csv;exports.csv;releases.csv','No whole-image credit'),
  ('overhead','Complete agent episode plus cold load and retirement compared to matched native work','episode-comparisons.csv;cost-components.csv','Host composition/startup/common setup excluded'),
  ('switching','Both input regimes execute on chosen task; measured restoration precedes native-after','requests.csv;episodes.csv;publication-cost.csv','No machine-wide pause bound'),
  ('safety','Same logical work completes; controls stay native; data/addresses/VMA restoration checked','checks.csv;samples.csv;native-work-matches.csv','Finite execution; native memory owner retained'),
  ('usefulness','Keep/refuse/monitor/rollback costs remain in actual episode comparison','models.csv;episode-totals.csv','Fixed scalar proposal and scripted input shift; future profit unproved')]])
 table='\n'.join(f"| {r['arm']} | {r['copy']} | {int(r['initial_keep'])} | {r['native_before_ns']/1e9:.3f} | {r['charged_agent_ns']/1e9:.3f} | {r['native_after_ns']/1e9:.3f} | {r['signed_saving_vs_faster_native_ns']/1e6:+.3f} |"for r in comparisons)
 totals_text='; '.join(f"{r['arm']}: {r['sum_signed_saving_vs_faster_native_ns']/1e9:+.3f}s signed sum"for r in totals)
 (out/'analysis.md').write_text(f'''# Matched work and charged guest agent episodes

Two new real KVM boots bracket each complete agent episode with native-before/native-after episodes on the same selected task. Every form executes the same four useful jobs: 1,048,576 legacy raw-hint allocations, 65,536 aligned allocations, 65,536 more aligned allocations, and a 64-unit raw-hint probe. The agent additionally performs its real qualification,changes input regime while retaining its chosen view,monitors,chooses rollback and restores native selection. [Input/count matches](native-work-matches.csv), [actual episode bounds](episodes.csv), [all decisions](models.csv). Original/proposal code and the 4ef task-entry kernel are retained;this measures the existing second bounded no-hook mmap component,not a new source search or new image coverage.

| Boot | Copy | Initial keep | Native before s | Charged agent s | Native after s | Signed saving vs faster native ms |
|---|---:|---:|---:|---:|---:|---:|
{table}

Cold graph loading is measured and charged once to the first consumed copy;final graph retirement,including observed program release,is charged once to the last. All initial qualification,useful work,monitoring,view selection,checks/reporting and native restoration between the agent's actual begin/end are charged. [Cost components](cost-components.csv) partition that wall without double-counting qualification or cold load. Lifecycle charges occur outside the continuous episode;they are explicit allocated costs,not a claim those intervals were contiguous. Native oracle episodes are measurement overhead and excluded from charged agent work. Host source composition,KVM startup and common shared-backing/fork setup remain excluded. The [phase scope](phase-scope.csv) retains the actual diagnostic harness build separately and marks unmeasured composition/setup; host and guest clocks are not added. Thus the result is a charged **guest episode**,not net agent-lifetime profit.

{counts['positive_signed_episodes']}/{len(comparisons)} episodes have positive signed differences after those charges;{totals_text}. [Every signed comparison](episode-comparisons.csv), [per-boot sums](episode-totals.csv). Fixed native-before/agent/native-after order,distinct loaded placements and shared-host/history effects remain. Reversing copy consumption supplies another observation,not randomization or causal attribution. Refusals,negative differences and both native neighbors remain in the tables;passing a local forecast cannot establish future profitability. The earlier [145ms steady gain versus 306ms qualification](../task-agent-regime/analysis.md) remains an adverse outcome.

The decision rule is unchanged:all three 4096-unit trials must each be more than 5% faster than both original neighbors,make fewer actual mmap calls,and project enough remaining saving to repay measured qualification. Early refusal stops only after a measured conjunct fails. Every accepted candidate still completes all three trials. Aligned monitoring loses the call-count benefit independently of timing;an initial refusal is separate from a post-deployment rollback. [Trials](trials.csv), [recomputed models](models.csv), [native/legacy steady spans](legacy-comparisons.csv).

All {counts['checks']:,} checks pass over {counts['allocation_units']:,} allocation units and {counts['mmap_calls']:,} actual mmap calls,with equal munmap counts. All 12 graph instances re-admit and release. The held unselected process retains native code and shared backing with a separate mm/VMA tree;complete work,contents,aligned addresses,PIDs,actual retries and restored VMA counts are checked. [Admissions](admissions.csv), [exports](exports.csv), [releases](releases.csv), [five research questions](research-questions.csv). This is finite tested behavior,not arbitrary state-sharing or a proof of policy correctness. Whole-image link and demonstration counts gain zero.

Ordinary-call cost and switching effects stay separate from workload benefit. [Selection API latency](publication-cost.csv) measures synchronous requests;graph retirement is a separate charged lifecycle component. Neither is a machine-wide pause bound. [The identical-input mmap study](../task-entry-identical/analysis.md) retains whole-syscall cost against native;isolated dispatch price remains unmeasured. The earlier [dense predicate-worker experiment](../switch-continuity-dense/analysis.md) used a different image/component and supplies no current mmap pause bound.

Both boots use CLOCK_MONOTONIC and actual TSC before/after, 4 CPUs/2 GiB, the same retained 4ef3acb80f74 image and one controller binary. Native mmap continues to own permissions,locking and lifetime validation. No new kernel,verifier,JIT,KOperation or budget. The inherited 2048-subprogram ceiling versus upstream 256 and million-instruction limit remain unchanged. Raw:`{raw.relative_to(ROOT)}/`:compressed tables/serial,real verifier/JIT exports,commands and prepared/source/guest-launch input archives. No canonical IR/BTF/image copied. Replay:`run.py --prepare`,then`--state STATE --arm forward` and`--arm reverse`;read with`report.py --raw RAW --out OUT`.
''')
 for name in ['reader-controls','retirement']:
  file=raw/(name+'.json.gz')
  if file.exists():
   data=json.loads(gzip.decompress(file.read_bytes()));records=data if name=='reader-controls'else data['removed']
   if name=='reader-controls':assert all(r['rejected']for r in records)
   base.reuse.write(out/(name+'.csv'),records)
   with(out/'analysis.md').open('a')as f:
    if name=='reader-controls':f.write('\nThe [host reader control](reader-controls.csv) removes the actual first-copy cold charge; extraction refuses it. This adds no KVM execution.\n')
    else:f.write('\nAfter result commit `'+data['result_commit']+'` was pushed, all '+str(data['archives_compared'])+' archived build members matched. The completed owned build and older regime full raw were removed after confirming their analysis/CSV were pushed. [Allocated-file retirements](retirement.csv) are not exclusive physical bytes freed. The latest shortcircuit/episode full raws, six frozen replay inputs and active census remain.\n')
 return counts
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()

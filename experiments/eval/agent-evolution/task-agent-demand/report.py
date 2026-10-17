#!/usr/bin/env python3
"""Audit incremental graph admission inside the actual charged qualification."""
from pathlib import Path
import argparse,gzip,importlib.util,json
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/eval/agent-evolution/task-agent-transport/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
rows=base.rows;write=base.write
PRIMARY=['eager-forward','demand-forward','demand-reverse','eager-reverse'];ARMS=PRIMARY+['observed']
def extract(raw,out,*,primary_arms=None):
 primary=PRIMARY if primary_arms is None else list(primary_arms);arms=primary+['observed']
 counts=base.extract(raw,out,primary_arms=primary,binary_only=True);placement=[];summaries=[]
 for arm in arms:
  f=raw/arm;s=json.loads(gzip.decompress((f/'summary.json.gz').read_bytes()));demand=arm.startswith('demand')or arm=='observed';assert s['demand_admission']==demand
  windows=rows(f/'admission-windows.csv.gz');aa=rows(f/'admissions.csv.gz');assert len(windows)==(3 if demand else 1)and len(aa)==12
  order=[2,1,0]if arm.endswith('reverse')else[0,1,2]
  decisions=rows(f/'decisions.csv.gz');ww=rows(f/'windows.csv.gz');episodes=rows(f/'episodes.csv.gz')if arm!='observed'else[]
  for position,r in enumerate(windows):
   before,after,ready_before,ready_after=[int(r[k])for k in ['graphs_before','graphs_after','ready_views_before','ready_views_after']]
   begin,end,wall=[int(r[k])for k in ['begin_ns','end_ns','wall_ns']];assert end-begin==wall>0
   copy=order[position]if demand else-1;first=2*copy if demand else 0;count=2 if demand else 6
   assert int(r['copy'])==copy and int(r['first_version'])==first and int(r['view_count'])==count
   assert before==(4*position if demand else 0)and after==before+2*count and ready_before==before//2 and ready_after==after//2
   expected=[x for x in aa if not demand or int(x['copy'])==copy];assert len(expected)==2*count
   assert all(int(x['view_fd'])>0 and x['load_rc']=='0'for x in expected)
   if not demand:
    assert int(s['proposal_wait_end_ns'])<begin<end<int(s['cold_end_ns']);charged='cold-first-copy'
   elif arm!='observed':
    decision=next(x for x in decisions if int(x['copy'])==copy and x['client']=='L');episode=next(x for x in episodes if int(x['copy'])==copy and x['phase']=='agent');first_trial=next(x for x in ww if int(x['copy'])==copy and x['phase']=='initial0-before')
    assert int(episode['begin_ns'])<int(decision['qualification_begin_ns'])<begin<end<int(first_trial['begin_ns'])<int(decision['decision_ns'])<int(episode['end_ns']);charged='initial-qualification'
   else:
    first_work=min(int(x['begin_ns'])for x in ww if int(x['copy'])==copy);assert end<first_work;charged='diagnostic-only'
    if position:assert max(int(x['end_ns'])for x in ww if int(x['copy'])==order[position-1])<begin
   placement.append(dict(arm=arm,demand=demand,position=position,copy=copy,first_version=first,view_count=count,graphs_before=before,graphs_after=after,ready_views_before=ready_before,ready_views_after=ready_after,begin_ns=begin,end_ns=end,admission_ns=wall,charged_within=charged,extra_charge_added_ns=0,scope='Actual admission interval; already inside cold or qualification, never added twice'))
  summaries.append(dict(arm=arm,demand=demand,load_operations=len(windows),graphs=12,views=6,admission_ns=sum(int(r['wall_ns'])for r in windows),pre_episode_cold_ns=int(s['cold_end_ns'])-int(s['cold_begin_ns']),graphs_loaded_before_first_decision=4 if demand else 12,scope='All 12 graphs eventually verified; later demand loads stay charged'))
 write(out/'admission-placement.csv',placement);write(out/'admission-totals.csv',summaries);write(out/'observed-requests.csv',rows(raw/'observed/requests.csv.gz'))
 # Split, rather than add, admissions already timed inside qualification.
 components=rows(out/'cost-components.csv');split=[]
 for r in components:
  if r['component']=='profile-live-proposal-admission':r['component']='profile-live-proposal-manager-and-eager-admission'
  if r['component']=='initial-qualification-without-cold':
   duration=sum(x['admission_ns']for x in placement if x['arm']==r['arm']and x['copy']==int(r['copy'])and x['charged_within']=='initial-qualification');assert 0<=duration<int(r['charged_ns'])
   split.append(dict(r,component='on-demand-admission-within-qualification',charged_ns=duration));split.append(dict(r,component='initial-trials-and-other-qualification',charged_ns=int(r['charged_ns'])-duration))
  else:split.append(r)
 for r in rows(out/'episode-comparisons.csv'):assert sum(int(x['charged_ns'])for x in split if x['arm']==r['arm']and int(x['copy'])==int(r['copy']))==int(r['charged_agent_ns'])
 write(out/'cost-components.csv',split)
 phases=rows(out/'phase-scope.csv')
 for r in phases:
  if r['phase']=='profile-live-proposal-admission':r['phase']='profile-live-proposal-manager-and-eager-admission';r['note']='Eager: all graphs in cold; demand: graphs loaded within each actual qualification and episode'
 write(out/'phase-scope.csv',phases)
 counts['demand_primary_admission_ns']=sum(r['admission_ns']for r in placement if r['arm']in primary and r['charged_within']=='initial-qualification');counts['eager_primary_admission_ns']=sum(r['admission_ns']for r in placement if r['arm']in primary and r['charged_within']=='cold-first-copy')
 checks=rows(raw/'observed/checks.csv.gz');refusals=[r for r in checks if r['check']in ['duplicate views refuse','outside manifest refuses']];assert len(refusals)==6 and all(r['passed']=='1'and int(r['actual'])<0 for r in refusals)
 counts['duplicate_and_outside_range_refusals']=len(refusals)
 write(out/'counts.csv',[dict(metric=k,value=v)for k,v in counts.items()])
 totals=rows(out/'episode-totals.csv');table='\n'.join(f"| {r['arm']} | {r['initial_keeps']}/3 | {r['post_deployment_rollbacks']} | {r['positive_signed_episodes']}/3 | {int(r['sum_signed_saving_vs_faster_native_ns'])/1e9:+.3f} |"for r in totals)
 loads='\n'.join(f"| {r['arm']} | {r['load_operations']} | {r['graphs_loaded_before_first_decision']} | {r['pre_episode_cold_ns']/1e6:.3f} | {r['admission_ns']/1e6:.3f} |"for r in summaries)
 signed_outcome='All four charged boot sums remain negative.'if all(int(r['sum_signed_saving_vs_faster_native_ns'])<0 for r in totals)else'All signed boot outcomes remain in the table.'
 demand_times='/'.join(f"{r['admission_ns']/1e6:.3f}"for r in summaries if r['arm']in primary and r['demand']);eager_times='/'.join(f"{r['admission_ns']/1e6:.3f}"for r in summaries if r['arm']in primary and not r['demand'])
 questions=[('coverage','Same two exports admit on demand and are witnessed at actual entry; no new names','admissions.csv;exports.csv;observed-entry.csv','No new coverage epoch or all-eBPF closure'),('overhead','Only four required graphs load at each demand qualification; every interval remains inside charged episode','admission-placement.csv;cost-components.csv','Deferred verification is still real cost; no ordinary-call price inferred'),('switching','Immutable views append at stable indices; chosen task selects only verified exports and later restores','requests.csv;admission-placement.csv;sharing.csv','No machine-wide pause bound or arbitrary shared-state compatibility'),('safety','Repeated/outside ranges refuse; all real graph metadata and releases persist across batches','observed-checks.csv;observed-admissions.csv;observed-releases.csv','Cold API checks do not replace verifier; native memory owner and finite inputs'),('usefulness','All signed eager/demand episodes and actual decisions retained','models.csv;episode-comparisons.csv;episode-totals.csv','Fixed template and sequential shared-host boots; no causal/future/lifetime profit')]
 write(out/'research-questions.csv',[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in questions])
 (out/'analysis.md').write_text(f'''# On-demand verification charged inside agent qualification

Raw: `{raw.relative_to(ROOT)}/`. Five real KVM boots use one controller, one unchanged 4ef3acb80f74 image, 4 CPUs/2 GiB, buffered binary proposal delivery and the same fixed scalar template. Four primary boots run eager-forward, demand-forward, demand-reverse, eager-reverse; one short demand boot observes actual compiled entries. The source proposal is still compiled only after native profiling and arrives in the same running kernel/PID. All five fresh objects are byte-identical and absent from initial guest filesystems. [Source commands](live-compilation.csv), [arrivals](live-arrival.csv), [native profile](native-profile.csv).

RT's generic cold component loader now supports an **append-only range of immutable views**, preserving their manifest indices and all real export metadata. Existing full `open` delegates to the full range. Filled slots refuse overwrite; outside/empty ranges refuse. The default full path is exercised by both eager primary boots; partial batches are exercised by both demand primaries and the separate observed boot. No function name enters this API, and no ordinary call gains code. Every export still uses the normal verifier, real compiled bodies and checked native boundaries. The metadata CSV appends across partial loads, retaining all twelve graph records. Unrequested slots have no graph or selected target; they are never placeholder bodies.

| Boot | Load operations | Graphs before first decision | Pre-episode cold ms | Actual admission ms |
|---|---:|---:|---:|---:|
{loads}

Eager loads all twelve graphs before any copy decision. Demand loads only that copy's two original/proposed mmap+munmap views (four graphs), at the beginning of its actual initial qualification. Later copy loads occur after the preceding copy has finished and restored native selection. [Every load interval](admission-placement.csv) checks exact before/after graph counts0→4→8→12,ready view counts0→2→4→6,stable versions,real metadata and placement inside the corresponding qualification/agent episode before its first trial. Demand therefore **moves cost into the episode; it does not remove cost**. The [cost partition](cost-components.csv) subtracts those exact admission intervals from initial qualification before displaying them separately,so its sum still equals each charged total. No extra admission charge is added twice. Eager admission stays inside its charged first-copy cold phase. Repeated native-BTF/manifest setup in partial batches is also timed.

| Boot | Initial keeps | Later rollbacks | Positive charged episodes | Signed sum vs faster native s |
|---|---:|---:|---:|---:|
{table}

{signed_outcome} Demand admission totals{demand_times}ms across its three batches, versus{eager_times}ms for eager admission; these sequential shared-host observations do not establish a causal cost difference. Loading fewer graphs before the first decision is a placement change, not a removal of verification cost or a demonstrated net-positive agent loop.

Each native-before, agent and native-after episode completes identical L/N/N/L useful work:1,048,576 raw-hint allocations,two65,536-unit aligned jobs and a64-unit raw probe. A keep still requires all three4096-unit trials to beat both original neighbors by more than5%,fewer actual mmap calls,and projected remaining saving above actual qualification plus the first common cold charge. The cost gate now naturally sees demand loading inside qualification. Early refusal follows a failed conjunct;the retained view spans a real input change,and new measurements cause restore. All decisions,refusals,negative signed differences and both native neighbors remain in [models](models.csv),[trials](trials.csv),[episode comparisons](episode-comparisons.csv) and [totals](episode-totals.csv). Different loaded placement,history,copy order and shared-host scheduling remain;these are not randomized causal gains or future/lifetime profit. The [earlier negative live-delivery sums](../task-agent-transport/analysis.md) remain independent results.

Native profile,host composition/transfer wait and manager setup are charged once to the first copy. Every subsequent qualification/load,useful job,monitor,selection,check/report and restore stays inside its actual guest CLOCK_MONOTONIC episode. Final graph retirement is charged once to the last copy. Host command clocks remain nested inside the wait and are never added across clocks. Installed tool/harness builds,startup and common backing/CLONE_VM setup remain excluded. [Phase scope](phase-scope.csv),[same-task work matches](native-work-matches.csv),[independent raw sum](raw-readback.csv). The held native control shares actual private CLONE_VM state but has its own stack,descriptor table,PID/group and raw-syscall-only worker;tasks execute sequentially. [Sharing](sharing.csv),[worker diagnostic](raw-control-code.csv).

All {counts['checks']:,} checks pass;all {counts['released_graphs']} real graph instances release. Primary plus diagnostic jobs complete {counts['allocation_units']:,} units,with {counts['native_profile_units']:,} charged native profiling units separately reported. The short demand boot explicitly restores native selection before each new admission, so control-plane loader calls cannot be counted as the chosen workload. [All diagnostic selections](observed-requests.csv). It observes960 compiled mmap and960 compiled munmap calls across all twelve exact slots,with no native-control hits;its instrumented times enter no benefit table. Three duplicate-range and three outside-range requests refuse without changing graph counts. [Diagnostic checks](observed-checks.csv),[all metadata](observed-admissions.csv),[entry witnesses](observed-entry.csv),[releases](releases.csv),[diagnostic releases](observed-releases.csv). Native Linux still owns locking,permissions and lifetime;these finite observations do not prove arbitrary policy or shared-state correctness.

[Five research questions](research-questions.csv) retain separate scopes. The existing memory component still has two exports;original algorithm demonstrations remain two and distinct link gains zero. [Matched ordinary mmap/munmap cost](../task-component-cost/analysis.md),[switching progress tails](../task-switch-matrix/analysis.md) and [selection API duration](publication-cost.csv) remain separate;the latter supplies no machine-wide pause bound. No new kernel,verifier,JIT,KOperation or budget;inherited2048 subprograms versus upstream256 and million instructions remain disclosed. Raw is compressed source/prepared/initial-guest/arrival archives,commands,serial,normal verifier metadata and full tables. No canonical IR/BTF/image copy. Replay `run.py --prepare`,each `--state STATE --arm ARM`,then `report.py --raw RAW --out OUT`.
''')
 for name in ['reader-controls','reader-attempts']:
  p=raw/(name+'.json.gz')
  if p.exists():
   records=json.loads(gzip.decompress(p.read_bytes()))
   if name=='reader-controls':assert all(r['rejected']for r in records)
   write(out/(name+'.csv'),records)
   with(out/'analysis.md').open('a')as f:f.write('\n[Offline '+name+']('+name+'.csv) retain host diagnostics;no new KVM result.\n')
 p=raw/'retirement.json.gz'
 if p.exists():
  r=json.loads(gzip.decompress(p.read_bytes()));write(out/'retirement.csv',r['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter result commit `'+r['result_commit']+'` was pushed, '+str(r['archives_compared'])+' archived build members matched;the completed own build and older live-proposal full raw were removed after pushed analysis/CSV readback. [Retirements](retirement.csv) count allocated file bytes,not net physical space freed. Latest transport/demand full raws and six minimal replay inputs remain with the active census.\n')
 p=raw/'post-retirement-readback.json.gz'
 if p.exists():
  r=json.loads(gzip.decompress(p.read_bytes()));write(out/'retirement-readback.csv',[r])
  retained=[k for k in r if k.startswith('retained_')and k.endswith('_generated_csvs_identical')];assert len(retained)==1;key=retained[0];study=key.removeprefix('retained_').removesuffix('_generated_csvs_identical')
  with(out/'analysis.md').open('a')as f:f.write('\n[Post-retirement reader check](retirement-readback.csv):all '+str(r['current_existing_csvs_identical'])+' preexisting current CSVs and '+str(r[key])+' generated retained-'+study+' CSVs reproduce byte-for-byte with the removed paths absent;no new KVM execution.\n')
 return counts

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()

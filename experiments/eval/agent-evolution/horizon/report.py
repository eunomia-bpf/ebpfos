#!/usr/bin/env python3
"""Retain pilot projections, full episode costs, and every forecast miss."""
from pathlib import Path
from collections import defaultdict
import argparse,csv,gzip,io,json,statistics
ROOT=Path(__file__).resolve().parents[4]
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(p,rows):
 with p.open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert p.stat().st_size<=1000000,p
def dist(v):return dict(minimum=min(v),median=statistics.median(v),maximum=max(v))
def extract(raw,out):
 out.mkdir(parents=True,exist_ok=True);episodes=[];decisions=[];checks=[];controls=[];entries=[];requests=[];loads=[];attempts=[];comparisons=[];exports=[];totals=[];models=[]
 for arm in ['forward','reverse']:
  f=raw/arm;summary=json.loads(gzip.decompress((f/'summary.json.gz').read_bytes()));assert int(gzip.decompress((f/'controller.rc.gz').read_bytes()))==summary['errors']==0
  assert bool(summary['reverse'])==(arm=='reverse') and summary['selected_pid']==1 and summary['control_pid']>1 and summary['clock']=='CLOCK_MONOTONIC'
  for key in ['clock-before','clock-after']:assert gzip.decompress((f/(key+'.gz')).read_bytes()).strip()==b'tsc'
  command=json.loads(gzip.decompress((raw/(arm+'-command.json.gz')).read_bytes()));assert command['image_sha256']=='9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d'
  attempts.append(dict(arm=arm,controller_rc=0,selected_pid=1,control_pid=summary['control_pid'],clock='CLOCK_MONOTONIC',actual_clock_before='tsc',actual_clock_after='tsc',image_sha256=command['image_sha256'],experiment_ns=summary['experiment_ns']))
  cs=[dict(arm=arm,**r)for r in read(f/'checks.csv.gz')];assert all(r['passed']=='1'for r in cs);checks.extend(cs)
  es=[dict(arm=arm,**r)for r in read(f/'entry-bytes.csv.gz')];assert len(es)==90 and all(r['matched']=='1'for r in es);entries.extend(es)
  rs=[dict(arm=arm,**r)for r in read(f/'requests.csv.gz')];assert all(r['rc']=='0'and int(r['end_ns'])-int(r['begin_ns'])==int(r['wall_ns'])for r in rs);requests.extend(rs)
  ls=[dict(arm=arm,**r)for r in read(f/'loads.csv.gz')];assert len(ls)==6 and all(r['rc']=='0'for r in ls);loads.extend(ls)
  data=read(f/'episodes.csv.gz');assert len(data)==45
  for r in data:
   assert r['pid']=='1'and r['pairs']==r['completed'] and r['error']==r['content_errors']==r['remaining_vmas']=='0'and r['range_before']=='1'
   proposed=r['actual_version']=='2';assert int(r['range_after'])==(3 if proposed else 1)
   assert (int(r['publication_ns'])>0) if proposed else (int(r['publication_ns'])==0)
   assert int(r['episode_ns'])>=sum(int(r[k])for k in ['setup_ns','workload_ns','teardown_ns','publication_ns'])
  episodes.extend(dict(arm=arm,**r)for r in data)
  ds=read(f/'decisions.csv.gz');assert len(ds)==9
  for r in ds:
   assert int(r['keep'])==int(float(r['projected_saving_ns'])>0 and int(r['extra_vmas'])<=int(r['vma_budget']))
   pilot={s['form']:s for s in data if s['copy']==r['copy']and s['phase']=='calibration'}
   b,a,p=[pilot[k]for k in ['native-before','native-after','proposal']]
   baseline=(int(b['workload_ns'])+int(a['workload_ns']))/40000;proposed=int(p['workload_ns'])/20000
   baseline_overhead=(int(b['episode_ns'])-int(b['workload_ns'])+int(a['episode_ns'])-int(a['workload_ns']))/2;proposal_overhead=int(p['episode_ns'])-int(p['workload_ns'])
   exact_projection=(baseline-proposed)*int(r['horizon'])+baseline_overhead-proposal_overhead
   assert int(r['keep'])==int(exact_projection>0 and int(p['range_after'])-int(b['range_after'])<=2)
   group=[s for s in data if s['copy']==r['copy']and s['phase']=='evaluation'and s['horizon']==r['horizon']];assert len(group)==4
   by={s['form']:s for s in group};before,after=by['native-before'],by['native-after'];proposal,agent=by['forced-proposal'],by['agent']
   assert agent['actual_version']==('2'if r['keep']=='1'else'0')
   assert len({(s['map_limit'],s['total_maps_before'],s['range_before'])for s in group})==1
   reference=(int(before['episode_ns'])+int(after['episode_ns']))/2;work_reference=(int(before['workload_ns'])+int(after['workload_ns']))/2
   actual_saving=reference-int(proposal['episode_ns']);agent_saving=reference-int(agent['episode_ns'])
   comparisons.append(dict(arm=arm,copy=r['copy'],horizon=r['horizon'],keep=r['keep'],map_limit=before['map_limit'],total_maps_before=before['total_maps_before'],range_before=before['range_before'],native_before_episode_ns=before['episode_ns'],native_after_episode_ns=after['episode_ns'],native_bracket_reference_ns=reference,proposal_episode_ns=proposal['episode_ns'],agent_episode_ns=agent['episode_ns'],proposal_work_saving_ns=work_reference-int(proposal['workload_ns']),proposal_episode_saving_ns=actual_saving,agent_episode_saving_ns=agent_saving,projected_saving_ns=r['projected_saving_ns'],recomputed_projected_saving_ns=exact_projection,forecast_disagrees_with_measured_sign=int((r['keep']=='1')!=(actual_saving>0)),scope='Descriptive adjacent native bracketing; no stationary-noise or future-workload guarantee'))
  decisions.extend(dict(arm=arm,**r)for r in ds)
  ct=[dict(arm=arm,**r)for r in read(f/'controls.csv.gz')];assert len(ct)==45
  assert all(int(r['pid'])==summary['control_pid']and r['pairs']==r['completed']=='64'and r['error']==r['content_errors']==r['remaining_vmas']=='0'and r['range_before']==r['range_after']=='1'for r in ct);controls.extend(ct)
  for copy in range(3):
   for form in ['original','proposed']:
    e=next(r for r in read(f/f'copy{copy}-{form}.exports.csv.gz')if r['function']=='is_mergeable_anon_vma');exports.append(dict(arm=arm,copy=copy,form=form,**e))
   pilot=sum(int(r['episode_ns'])for r in data if r['copy']==str(copy)and r['phase']=='calibration');agent=sum(int(r['episode_ns'])for r in data if r['copy']==str(copy)and r['form']=='agent');reference=sum(r['native_bracket_reference_ns']for r in comparisons if r['arm']==arm and r['copy']==str(copy))
   totals.append(dict(arm=arm,copy=copy,pilot_episode_ns=pilot,agent_evaluation_episode_ns=agent,paid_pilot_plus_agent_ns=pilot+agent,native_evaluation_bracket_reference_ns=reference,reference_minus_paid_pilot_and_agent_ns=reference-pilot-agent,scope='Pilot charged once per copy; excludes preloaded verification/composition and control/diagnostic episodes; descriptive reference'))
   pd={s['form']:s for s in data if s['copy']==str(copy)and s['phase']=='calibration'};b,a,p=[pd[k]for k in ['native-before','native-after','proposal']];bp=(int(b['workload_ns'])+int(a['workload_ns']))/40000;pp=int(p['workload_ns'])/20000;bo=(int(b['episode_ns'])-int(b['workload_ns'])+int(a['episode_ns'])-int(a['workload_ns']))/2;po=int(p['episode_ns'])-int(p['workload_ns'])
   models.append(dict(arm=arm,copy=copy,baseline_ns_per_pair=bp,proposed_ns_per_pair=pp,baseline_nonwork_ns=bo,proposed_nonwork_ns=po,estimated_break_even_pairs=(po-bo)/(bp-pp)if bp!=pp else 'undefined',scope='Linear single-pilot extrapolation; no future timing guarantee'))
  assert len({r['address']for r in exports if r['arm']==arm})==6
 summary=[]
 for arm in ['forward','reverse']:
  for horizon in ['32','8192','262144']:
   rs=[r for r in comparisons if r['arm']==arm and r['horizon']==horizon]
   summary.append(dict(arm=arm,horizon=horizon,copies=len(rs),kept=sum(int(r['keep'])for r in rs),proposal_work_saving_ns_median=statistics.median(r['proposal_work_saving_ns']for r in rs),proposal_episode_saving_ns_median=statistics.median(r['proposal_episode_saving_ns']for r in rs),agent_episode_saving_ns_median=statistics.median(r['agent_episode_saving_ns']for r in rs),forecast_sign_misses=sum(r['forecast_disagrees_with_measured_sign']for r in rs)))
 publication=[r for r in requests if r['operation']in ['cold-link','restore-native']]
 pauses=[dict(operation=op,samples=len(v),**{k+'_ns':x for k,x in dist(v).items()})for op in ['cold-link','restore-native']if(v:=[int(r['wall_ns'])for r in publication if r['operation']==op])]
 counts=dict(kvm_boots=2,selected_processes=1,held_processes_per_boot=2,body_loads=len(loads),selected_episodes=len(episodes),control_episodes=len(controls),selected_pairs=sum(int(r['completed'])for r in episodes),control_pairs=sum(int(r['completed'])for r in controls),checks=len(checks),failed_checks=0,entry_byte_checks=len(entries),publication_requests=len(publication),decisions=len(decisions),kept=sum(int(r['keep'])for r in decisions),forecast_sign_misses=sum(r['forecast_disagrees_with_measured_sign']for r in comparisons),new_whole_image_credit=0)
 for name,rows in [('episodes',episodes),('decisions',decisions),('checks',checks),('controls',controls),('entries',entries),('requests',requests),('loads',loads),('attempts',attempts),('exports',exports),('comparisons',comparisons),('pilot-models',models),('horizon-summary',summary),('paid-calibration',totals),('publication-latency',pauses),('counts',[dict(metric=k,value=v)for k,v in counts.items()])]:write(out/(name+'.csv'),rows)
 table='\n'.join('| '+' | '.join(str(r[k])for k in ['arm','horizon','kept','proposal_work_saving_ns_median','proposal_episode_saving_ns_median','agent_episode_saving_ns_median','forecast_sign_misses'])+' |'for r in summary)
 paid=dist([r['reference_minus_paid_pilot_and_agent_ns']for r in totals]);keep=counts['kept'];miss=counts['forecast_sign_misses']
 text=f'''# PoC8: workload horizon, publication cost and the agent decision

Two real KVM boots use three resident original/proposed pairs of the same full-source ordinary `mm/vma.c:is_mergeable_anon_vma` component as the [earlier agent loop](../analysis.md). One held process (PID1) is selected; the other remains original on the same kernel. The bounded proposal comes from the existing unmodified-full-source frontend plus its recorded policy patch, with no existing extension hook. Both real bodies verify before timing. The original router uses a never-selected TGID; the proposal targets PID1 through the checked current-task boundary. This remains a one-function evaluation on the frozen9fee image, not a newly closed subsystem or a current-compiler coverage gain.

The new decision accounts for workload horizon. Each copy first measures native/proposed/native20,000-pair pilots. It estimates baseline/proposed per-pair work and their measured non-work episode overhead, then keeps the proposal only if projected total savings are positive and its extra data VMAs fit budget2. The pilot precedes every evaluation decision. Horizons32,8192,262144 run in opposite orders across boots; proposal/agent order also reverses by copy. No best copy is selected. [Every pilot and episode](episodes.csv), [decisions](decisions.csv), [resident exports](exports.csv). The original compiled bodies are loaded but remain unselected here: native Linux is the baseline, while the earlier matched study separately prices unchanged compiled execution. [Recomputed pilot models](pilot-models.csv) retain exact input-derived projections beside the controller's rounded CSV display.

All intervals use the same `CLOCK_MONOTONIC` reader, actual TSC before/after. The loop timer covers ordinary RO/RW `mprotect` pairs. The full episode begins before cold publication and ends after native restoration and actual entry-byte readback; it includes allocation, metadata reads, checks and synchronous request/journal work. Output of its sample and the subsequent unselected control run are outside this interval. Preloading/verification, source composition and pilot calibration are not silently amortized into ordinary calls. Loaded managers remain cold-open between episodes. This is a measured controller protocol cost, not a universal minimal installation price or machine-wide pause.

Each forced-proposal and agent episode is bracketed by actual native episodes on fresh one-VMA data inputs with matching recorded map limit/total-map/range keys. Completed calls/content agree; proposal intentionally leaves three data VMAs versus native one, all released before the next episode. Native before/after timing differences and every signed comparison remain. Adjacent native averaging is descriptive, without a stationary-noise assumption, confidence interval or guaranteed forecast.

| Boot | Pairs | Kept /3 | Median proposal loop saving ns | Median proposal full-episode saving ns | Median agent full-episode saving ns | Forecast sign misses |
|---|---:|---:|---:|---:|---:|---:|
{table}

There are{keep}/18 keep decisions and{miss} disagreements between the pilot's keep decision and the subsequently measured forced-proposal full-episode benefit sign. A loop saving can coexist with a full-episode loss; all losses are retained. A skip is executed natively and is not a compiled-entry success. [Every comparison and both native brackets](comparisons.csv), [summary](horizon-summary.csv). The decision is a bounded deterministic agent policy using the already proposed change; this experiment does not demonstrate a new model-generated policy search or general mixed-version shared-state compatibility.

Calibration also consumes time. Charging the measured pilot once per copy and adding its actual agent evaluation episodes gives native-reference-minus-paid cost between{paid['minimum']} and{paid['maximum']}ns (median{paid['median']}ns). This includes the pilot cost even when the agent later skips short work. [Paid calibration](paid-calibration.csv) retains all six rows. Preloaded compilation/admission is still excluded, so this is not complete cold-start agent latency. [Whole controller experiment wall times](attempts.csv) additionally include forced diagnostic episodes and held-control work and should not be called application benefit.

The synchronous cold-link and native-restoration API distributions are separate in [publication latency](publication-latency.csv) and [all requests](requests.csv); neither supplies an ordinary predicate cost or whole-machine pause bound. Earlier [unchanged plain/routed ordinary-call controls](../call-cost-control/analysis.md) and [dense continuity](../switch-continuity-dense/analysis.md) remain separate measurements. This experiment adds no isolated binding/selector price.

All{counts['checks']} checks and{len(entries)} actual entry-byte observations pass. Selected work completes{counts['selected_pairs']} protection pairs; the same held unselected PID completes{counts['control_pairs']} pairs in90 fresh control episodes, always original one-VMA behavior with preserved bytes and released mappings. These controls run after native restoration: they check baseline behavior and cleanup, not unselected execution while the proposal is active, concurrent stalls or a timing subtraction. The earlier agent-loop experiments supply the separate active-version process-isolation observations. All6 original/proposed loads per boot pass real verification; no placeholders, verifier/limits changes, new KOperations or code-cache mechanism. Zero new whole-image names. [Checks](checks.csv), [controls](controls.csv), [counts](counts.csv).

Raw:`{raw.relative_to(ROOT)}/`;compressed plan, frozen source/prepared inputs, actual C++ build command, QEMU commands, serial, verifier/JIT exports, journals and all CSV records. Image9fee8d4a292c, Linux7.1.8#6, four CPUs/2GiB, unchanged million-instruction budget and inherited2048 versus upstream256 subprogram cap. No canonical IR/BTF/image copies. `run.py --prepare` reuses the three retained agent foundation inputs; run forward and reverse labels (`--reverse` for the latter), then `report.py --raw RAW --out OUT`. The full census continues independently with twelve-hour coverage refreshes.
'''
 (out/'analysis.md').write_text(text)
 questions=[dict(question=q,result=v,evidence=e,limit=l)for q,v,e,l in [('coverage','One existing no-hook predicate; zero new whole-image names','loads.csv;exports.csv','Frozen9fee image; separate current census'),('overhead','Whole episode includes cold publication and restoration; loop and lifecycle separately retained','episodes.csv;publication-latency.csv','No isolated function or selector price'),('switching','All selected episodes restore native and check actual entry bytes','entries.csv;requests.csv','Synchronous API time; no machine-pause bound'),('safety','Selected/control content and syscall completion; all fresh mappings released','checks.csv;controls.csv','Finite private-mapping contract; no general shared-state proof'),('usefulness','Horizon-aware keep/skip with pilot cost and forecast misses retained','decisions.csv;comparisons.csv;paid-calibration.csv','Deterministic bounded objective; no new policy-search claim')]]
 write(out/'research-questions.csv',questions)
 receipt=raw/'retirement.json.gz'
 if receipt.exists():
  retirement=json.loads(gzip.decompress(receipt.read_bytes()));assert retirement['result_commit']=='8f546222e'and retirement['archives_compared']>0
  write(out/'retirements.csv',retirement['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter result commit`8f546222e` was pushed, the owned horizon build and the older dense-continuity raw directory were retired. All prepared/source/guest archive members were compared against the build before deletion;the older analysis and CSVs matched origin/main before raw retirement. [Removed paths and allocated byte counts](retirements.csv) record regular-file allocation, not exclusive filesystem savings. The latest call-cost/horizon compressed raw runs and three essential foundation inputs remain; no canonical inputs or active census files were removed.\n')
 return counts
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Recompute pilot and all same-task holdouts before crediting final deployment."""
from pathlib import Path
from collections import Counter
import argparse,csv,gzip,io,json,statistics,tarfile
ROOT=Path(__file__).resolve().parents[4]
ARMS=['forward','reverse'];OBJECTIVES=['unchanged-legacy-client','optimized-native-client']
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(p,rs):
 with p.open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rs for k in r)),lineterminator='\n');w.writeheader();w.writerows(rs)
 assert p.stat().st_size<=1000000,p
def dist(v):return dict(samples=len(v),minimum_ns=min(v),median_ns=statistics.median(v),maximum_ns=max(v))
def extract(raw,out,arms=ARMS,payback=False):
 out.mkdir(parents=True,exist_ok=True);samples=[];checks=[];admissions=[];requests=[];releases=[];exports=[];attempts=[];pilots=[];brackets=[];finals=[];training=[]
 with tarfile.open(raw/'prepared-inputs.tar.gz')as t:
  obligations=json.load(t.extractfile('obligations.json'));assert obligations['accepted']and obligations['root']=='__x64_sys_mmap'and obligations['argument']==0
  with tarfile.open(ROOT/'results/wk-task-agent-20261017T100419Z/prepared-inputs.tar.gz')as previous:
   for name in ['v0.o','v1.o','task-manager.o','fields.tsv','policy-native.o']:assert t.extractfile(name).read()==previous.extractfile(name).read(),name
 for arm in arms:
  f=raw/arm;s=json.loads(gzip.decompress((f/'summary.json.gz').read_bytes()));assert s['holdout']and not s['native_only']and bool(s['reverse'])==(arm=='reverse')and s['errors']==0 and s['clock']=='CLOCK_MONOTONIC'and s['selected_pid']!=s['control_pid']
  assert int(gzip.decompress((f/'controller.rc.gz').read_bytes()))==0
  for phase in ['before','after']:assert gzip.decompress((f/f'clock-{phase}.gz').read_bytes()).strip()==b'tsc'
  cmd=json.loads(gzip.decompress((raw/f'{arm}-command.json.gz').read_bytes()));assert cmd['image_sha256']=='4ef3acb80f7487bdcdb7d29b26ae2fd1288bae04d8332f98b935861ff806ba0c'
  attempts.append(dict(arm=arm,controller_rc=0,selected_pid=s['selected_pid'],unselected_pid=s['control_pid'],clock=s['clock'],actual_guest_clock='tsc',image_sha256=cmd['image_sha256'],version=gzip.decompress((f/'version.gz').read_bytes()).decode().strip()))
  if payback:assert s['payback']
  cost_rows=read(f/'cost-decisions.csv.gz')if payback else[]
  cs=read(f/'checks.csv.gz');assert cs and all(r['passed']=='1'and r['actual']==r['expected']for r in cs);checks.extend(dict(arm=arm,**r)for r in cs)
  aa=read(f/'admission.csv.gz');rr=read(f/'requests.csv.gz');rel=read(f/'releases.csv.gz');data=read(f/'samples.csv.gz');ds=read(f/'decisions.csv.gz');hh=read(f/'holdouts.csv.gz')
  assert len(rr)==69 and len(aa)==len(rel)==6 and len(ds)==6 and len(hh)==18 and len(data)==246
  assert all(r['load_rc']=='0'and int(r['view_fd'])>0 for r in aa)and len({r['target']for r in aa})==6
  assert all(r['released']=='1'for r in rel)and {r['program_id']for r in aa}=={r['program_id']for r in rel}
  for r in rr:assert r['rc']=='0'and int(r['wall_ns'])==int(r['end_ns'])-int(r['begin_ns'])and int(r['wall_ns'])>0
  admissions.extend(dict(arm=arm,**r)for r in aa);requests.extend(dict(arm=arm,**r)for r in rr);releases.extend(dict(arm=arm,**r)for r in rel)
  for r in data:
   assert int(r['pid'])==s['selected_pid'if r['actor']=='0'else'control_pid']and r['errors']=='0'and r['completed']==r['units']and r['maps_before']==r['maps_after']and int(r['maps_before'])>0 and int(r['duration_ns'])>0
   retries=int(r['units'])if r['client']=='L'and r['version']!='1'else 0
   assert int(r['retries'])==retries and int(r['mmap_calls'])==int(r['munmap_calls'])==int(r['units'])+retries
   if r['actor']=='1':assert r['version']=='-1'
  samples.extend(dict(arm=arm,**r)for r in data)
  for copy in ['0','1','2']:
   group=[r for r in data if r['copy']==copy];train=[r for r in group if r['phase']=='training'];assert len(train)==40
   base=[r for r in train if r['actor']=='0'and r['version']=='0'and r['client']=='L'];proposal=[r for r in train if r['actor']=='0'and r['version']=='1'and r['client']=='L'];strong=[]
   for i,r in enumerate(train):
    if r['actor']=='0'and r['version']=='0'and r['client']=='N':
     c=train[i+1];assert c['actor']=='1'and c['client']=='N'and c['trial']==r['trial'];strong.append(c)
   assert len(base)==len(proposal)==len(strong)==5
   st=sum(int(r['duration_ns'])for r in train if r['actor']=='0');ct=sum(int(r['duration_ns'])for r in train if r['actor']=='1');training.append(dict(arm=arm,copy=copy,selected_training_ns=st,unselected_control_training_ns=ct,selected_holdout_ns=sum(int(r['duration_ns'])for r in group if r['actor']=='0'and r['phase'].startswith('holdout-')and r['phase']in ['holdout-before','holdout-proposal','holdout-after']),unselected_holdout_ns=sum(int(r['duration_ns'])for r in group if r['actor']=='1'and r['phase']in ['holdout-before','holdout-proposal','holdout-after']),all_selected_work_ns=sum(int(r['duration_ns'])for r in group if r['actor']=='0'),all_unselected_work_ns=sum(int(r['duration_ns'])for r in group if r['actor']=='1'),all_selection_api_ns=sum(int(r['wall_ns'])for r in rr if r['copy']==copy)))
   for objective in OBJECTIVES:
    client='N'if objective==OBJECTIVES[1]else'L';reference=strong if client=='N'else base;baseline=statistics.median(int(r['duration_ns'])for r in reference);candidate=statistics.median(int(r['duration_ns'])for r in proposal)
    bc=int(reference[0]['mmap_calls'])//int(reference[0]['units']);pc=int(proposal[0]['mmap_calls'])//int(proposal[0]['units']);faster=candidate*100<baseline*95;fewer=pc<bc;pilot=faster and fewer
    d=next(r for r in ds if r['copy']==copy and r['objective']==objective)
    assert int(d['keep'])==pilot and int(d['baseline_median_ns'])==baseline and int(d['proposal_median_ns'])==candidate and int(d['baseline_mmap_per_unit'])==bc and int(d['proposal_mmap_per_unit'])==pc and int(d['timing_improves'])==faster and int(d['fewer_mmap_calls'])==fewer and int(d['training_selected_ns'])==st and int(d['training_control_ns'])==ct
    pilots.append(dict(arm=arm,copy=copy,objective=objective,keep=pilot,baseline_ns=baseline,proposal_ns=candidate,proposal_over_baseline=candidate/baseline,baseline_mmap_per_unit=bc,proposal_mmap_per_unit=pc))
    passing=True
    for trial in ['0','1','2']:
     triple=[]
     for phase,version in [('holdout-before','0'),('holdout-proposal','1'),('holdout-after','0')]:
      pair=[r for r in group if r['phase']==phase and r['client']==client and r['trial']==trial];assert len(pair)==2 and pair[0]['actor']=='0'and pair[0]['version']==version and pair[1]['actor']=='1'and pair[0]['units']==pair[1]['units']=='32768';triple.append(pair[0])
     before,proposed,after=triple;assert len({r['maps_before']for r in triple})==1
     b,p,a=[int(r['duration_ns'])for r in triple];timing=p*100<min(b,a)*95;calls=int(proposed['mmap_calls'])<min(int(before['mmap_calls']),int(after['mmap_calls']));passed=timing and calls;passing=passing and passed
     h=next(r for r in hh if r['copy']==copy and r['objective']==objective and r['round']==trial);assert [int(h[k])for k in ['before_ns','proposal_ns','after_ns','timing_improves','fewer_mmap_calls','passing']]==[b,p,a,int(timing),int(calls),int(passed)]
     brackets.append(dict(arm=arm,copy=copy,objective=objective,round=trial,before_ns=b,proposal_ns=p,after_ns=a,proposal_over_before=p/b,proposal_over_after=p/a,proposal_over_bracket_mean=2*p/(b+a),over_5_percent_faster_than_both=timing,fewer_mmap_calls=calls,passed=passed))
    keep=pilot and passing
    if payback:
     c=next(r for r in cost_rows if r['copy']==copy and r['objective']==objective)
     times={k:int(c[k])for k in ['qualification_begin_ns','decision_ns','cold_setup_ns','qualification_ns','minimum_saving_per32768_ns','remaining_units','timing_keep','cost_fits','final_keep']}
     assert times['timing_keep']==keep and times['remaining_units']==65536
     bs=[r for r in brackets if r['arm']==arm and r['copy']==copy and r['objective']==objective]
     saving=max(0,min(min(r['before_ns'],r['after_ns'])-r['proposal_ns']for r in bs));assert saving==times['minimum_saving_per32768_ns']
     assert times['qualification_ns']==times['decision_ns']-times['qualification_begin_ns']+times['cold_setup_ns']and times['qualification_ns']>0
     assert(times['cold_setup_ns']>0)==(copy=='0')
     own_requests=[r for r in rr if r['copy']==copy]
     assert times['qualification_begin_ns']<=min(int(r['begin_ns'])for r in own_requests if r['phase']=='training')
     hold_requests=[r for r in own_requests if r['phase']=='holdout-after'];last=hold_requests[2 if objective==OBJECTIVES[0]else 5];assert int(last['end_ns'])<times['decision_ns']
     fits=saving*65536>times['qualification_ns']*32768
     keep=keep and fits;assert times['cost_fits']==fits and times['final_keep']==keep
    final=[r for r in group if r['phase']in ['holdout-kept-evaluation','holdout-rollback-evaluation']and r['client']==client];assert len(final)==2;selected,control=final;assert selected['actor']=='0'and control['actor']=='1'and int(selected['version'])==int(keep)and selected['units']==control['units']=='65536'
    req=[r for r in rr if r['copy']==copy and r['phase']in ['holdout-keep','holdout-rollback']];assert len(req)==2;request=req[OBJECTIVES.index(objective)];assert int(request['version'])==int(keep)
    if payback:assert times['decision_ns']<int(request['begin_ns'])
    finals.append(dict(arm=arm,copy=copy,objective=objective,pilot_keep=pilot,all_holdouts_pass=passing,final_keep=keep,post_pilot_rollback=pilot and not keep,selected_version=selected['version'],selected_ns=selected['duration_ns'],native_control_ns=control['duration_ns'],selected_over_control=int(selected['duration_ns'])/int(control['duration_ns']),selected_mmap_calls=selected['mmap_calls'],control_mmap_calls=control['mmap_calls'],units=selected['units']))
   probe=[r for r in group if r['phase']=='rollback-legacy-probe'];assert len(probe)==2 and all(r['retries']==r['units']=='64'for r in probe)
   for version in range(2):
    e=next(r for r in read(f/f'copy{copy}-version{version}.exports.csv.gz')if r['function']=='__x64_sys_mmap');exports.append(dict(arm=arm,copy=copy,version=version,**e))
 counts=dict(kvm_boots=len(arms),body_loads=len(admissions),checks=len(checks),failed_checks=0,sample_rows=len(samples),allocation_units=sum(int(r['completed'])for r in samples),mmap_calls=sum(int(r['mmap_calls'])for r in samples),munmap_calls=sum(int(r['munmap_calls'])for r in samples),pilot_keeps=sum(r['keep']for r in pilots),holdout_brackets=len(brackets),passing_legacy_brackets=sum(r['passed']for r in brackets if r['objective']==OBJECTIVES[0]),legacy_brackets=9*len(arms),final_legacy_keeps=sum(r['final_keep']for r in finals if r['objective']==OBJECTIVES[0]),strong_native_keeps=sum(r['final_keep']for r in finals if r['objective']==OBJECTIVES[1]),post_pilot_rollbacks=sum(r['post_pilot_rollback']for r in finals),rejected_pilots_with_passing_holdouts=sum(not r['pilot_keep']and r['all_holdouts_pass']for r in finals),released_graphs=len(releases),new_whole_image_credit=0)
 if payback:counts.update(cost_gate_rollbacks=sum(r['pilot_keep']and r['all_holdouts_pass']and not r['final_keep']for r in finals))
 latency=[dict(phase=phase,**dist([int(r['wall_ns'])for r in requests if r['phase']==phase]),scope='Synchronous selection API; outside work timer; not machine-wide pause')for phase in sorted({r['phase']for r in requests})]
 summaries=[]
 for arm in arms:
  for obj in OBJECTIVES:
   pp=[r for r in pilots if r['arm']==arm and r['objective']==obj];ff=[r for r in finals if r['arm']==arm and r['objective']==obj];bb=[r for r in brackets if r['arm']==arm and r['objective']==obj];summaries.append(dict(arm=arm,objective=obj,pilot_keeps=sum(r['keep']for r in pp),final_keeps=sum(r['final_keep']for r in ff),post_pilot_rollbacks=sum(r['post_pilot_rollback']for r in ff),brackets_passing=sum(r['passed']for r in bb),minimum_bracket_ratio=min(r['proposal_over_bracket_mean']for r in bb),median_bracket_ratio=statistics.median(r['proposal_over_bracket_mean']for r in bb),maximum_bracket_ratio=max(r['proposal_over_bracket_mean']for r in bb)))
 for name,rs in [('attempts',attempts),('checks',checks),('admissions',admissions),('exports',exports),('samples',samples),('pilot-decisions',pilots),('holdouts',brackets),('final-decisions',finals),('training-cost',training),('requests',requests),('selection-latency',latency),('releases',releases),('summary',summaries),('counts',[dict(metric=k,value=v)for k,v in counts.items()])]:write(out/(name+'.csv'),rs)
 questions=[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in [('coverage','Same two real bodies re-admitted on two boots; zero new image names','admissions.csv;exports.csv','Not whole module or closure coverage'),('overhead','Full aligned allocation loops and separate selection latency','samples.csv;selection-latency.csv','Not isolated ordinary-call/dispatch cost'),('switching','Pilot decision rechecked; same held task keeps or rolls back after three original/proposal/original trials','final-decisions.csv;requests.csv','Temporary candidate windows required even for refused pilots; extra validation cost retained'),('safety','Alignment, exact addresses, contents, call counts, no retained VMAs and graph release checked','checks.csv;releases.csv','Native allocator remains owner; general mixed-state compatibility open'),('usefulness','Matched same-task holdouts qualify prior different-task control','holdouts.csv;training-cost.csv','Deterministic existing-policy template selection; timing variability not causal proof or universal gain')]];write(out/'research-questions.csv',questions)
 table='\n'.join(f"| {r['arm']} | {r['objective']} | {r['pilot_keeps']} | {r['final_keeps']} | {r['post_pilot_rollbacks']} | {r['brackets_passing']}/9 | {r['minimum_bracket_ratio']:.3f}/{r['median_bracket_ratio']:.3f}/{r['maximum_bracket_ratio']:.3f} |"for r in summaries)
 (out/'analysis.md').write_text(f'''# Same-task holdouts for the per-process agent loop

Two real KVM boots re-admit the exact original/proposal `__x64_sys_mmap` objects from [the preceding source-composed agent study](../task-agent/analysis.md), three resident copies of each per boot. No new policy/source compilation or whole-image admission credit. The prior study retained a kept long window1.070× its different-process native control. This experiment replaces that timing reference with original/proposal/original windows on the **same selected task**, followed by automatic keep or rollback.

Five2048-unit windows per version/client still form the pilot. For each copy/objective, three additional holdout trials each run32768 units under original, proposal and original code. Inputs are fixed: one shared32KiB backing,28KiB requested buffer,raw hint0x4000012345,expected32KiB alignment,protection3,MAP_SHARED,offset0 and unchanged client binary. The task runs each version sequentially with baseline VMA count unchanged. The held unselected process runs after every selected window while that selected view remains active;its native behavior validates scoped routing,but its timings do not decide the holdout. All time brackets use checked CLOCK_MONOTONIC.

Keep requires the original pilot **and all three holdout trials** to pass. Every trial's proposal must be more than5% faster than **both** adjacent original windows,reduce actual mmap calls and pass alignment/content/resource checks. A favorable mean cannot hide a slower neighboring baseline. The prealigned client has no retry to eliminate,so the fewer-call criterion refuses it even if a timing ratio looks favorable. This is conservative bounded template selection,not a new LLM search or general statistical profitability proof. Order of original/proposal training reverses by copy and boot;holdouts deliberately retain the same original/proposal/original order and may retain history/order effects.

| Boot | Objective | Pilot keeps /3 | Final keeps /3 | Post-pilot rollback | Passing trials | Proposal/bracket-mean min/median/max |
|---|---|---:|---:|---:|---:|---|
{table}

One pilot rejected in reverse order later passes all three holdouts,but remains rejected under the declared pilot-and-holdout rule. This retained false negative shows that stricter qualification can discard a useful candidate;the study does not claim optimal decisions.

The [host reader](report.py) recomputes every pilot,bracket,call-count predicate and final selected version from actual samples,then checks the issued selection requests. [All holdouts](holdouts.csv) retain each ratio to before/after as well as the descriptive interpolated bracket mean;the mean is not the decision rule. [Final decisions](final-decisions.csv) retain all regressions/refusals. A final65536-unit workload executes the chosen view,then the prealigned objective restores original code and a64-unit legacy probe confirms original retry behavior. Both held PIDs survive until native restoration;all12 loaded graph instances release after their view/manager owners close. Real allocation results/content,not placeholder execution,counter every required retry:legacy original/native need2 mmap+2 munmap per unit;the proposal needs1+1;prealigned versions both need1+1.

All{counts['checks']:,} checks pass over{counts['allocation_units']:,} units,{counts['mmap_calls']:,} mmap calls and equal munmaps. Pilot keeps:{counts['pilot_keeps']}/12;post-pilot rollbacks:{counts['post_pilot_rollbacks']};final legacy keeps:{counts['final_legacy_keeps']}/6,strong-native keeps:{counts['strong_native_keeps']}/6. [Counts](counts.csv), [all samples](samples.csv), [admissions/exports](admissions.csv), [checks](checks.csv), [research questions](research-questions.csv). This extends an existing no-hook function loop;the demonstration count stays two,not a third component/module.

Selection API latency is reported [separately](selection-latency.csv),not amortized into an ordinary-call price or called a machine-wide pause. Work timing includes policy/retry calculation,mmap,content checks and munmap. [Training cost](training-cost.csv),all holdout windows and all selection requests remain visible. Frozen source composition,initial native profiling,verification/preload,KVM startup and transport remain excluded from steady ratios;this is not full cold-start agent profit. [Matched ordinary-call controls](../task-placement/analysis.md), [native dispatch controls](../native-entry-cost/analysis.md) and [dense switch continuity](../switch-continuity-dense/analysis.md) retain their different scopes. Finite same-task brackets improve matching but do not remove shared-host interference,history or future uncertainty;no causal compiler speedup or universal native advantage follows.

Raw:`{raw.relative_to(ROOT)}/` contains exact derived objects,controller/source,build and QEMU commands,serial,exports,verifier/JIT logs and complete samples. Frozen image4ef3acb80f74 is used in place with4 CPUs/2GiB;actual clock remainsTSC. Inherited2048-subprogram ceiling versus upstream256 and million-instruction budget stay unchanged. The generic pure-scalar composition checker and native checked mmap boundary remain unchanged;no new verifier/JIT/kernel/KOperation. Native allocator/state ownership,shared-mm/general mixed-version invariants,asynchronous propagation and layout migration remain open. No canonical IR/BTF/image copied. Replay:`run.py --prepare`,then`--state STATE --label forward`,then`--label reverse --reverse`;`report.py --raw RAW --out OUT` extracts the result.
''')
 controls=raw/'reader-controls.json.gz'
 if controls.exists():
  rows=json.loads(gzip.decompress(controls.read_bytes()));assert len(rows)==2 and all(r['rejected']for r in rows);write(out/'reader-controls.csv',rows)
  with(out/'analysis.md').open('a')as f:f.write('\nTwo host-only [reader mutation controls](reader-controls.csv) alter a final selection version or selected PID in actual receipts;both refuse extraction. They validate deployment-claim readback,not new KVM execution or verifier safety.\n')
 receipt=raw/'retirement.json.gz'
 if receipt.exists():
  retired=json.loads(gzip.decompress(receipt.read_bytes()));assert retired['archives_compared']>0;write(out/'retirements.csv',retired['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter result commit`'+retired['result_commit']+'` was pushed,the completed holdout build and older native-entry-cost raw were retired. '+str(retired['archives_compared'])+' current prepared/source/guest archive members were byte-compared before build deletion;older analysis/CSV matched origin/main before raw deletion. [Retirements](retirements.csv) count regular-file allocation,not exclusive filesystem savings. Latest task-agent/holdout raw,three older frozen foundation inputs,borrowed images/SDK and the sole active census remain;no canonical inputs removed.\n')
 return counts
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()

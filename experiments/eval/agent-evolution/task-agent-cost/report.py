#!/usr/bin/env python3
"""Charge the already measured same-task agent's qualification interval."""
from pathlib import Path
import csv,gzip,json
ROOT=Path(__file__).resolve().parents[4];BASE=ROOT/'experiments/eval/agent-evolution/task-agent-holdout';OUT=Path(__file__).resolve().parent
def rows(name):return list(csv.DictReader((BASE/(name+'.csv')).open()))
def write(name,rs):
 p=OUT/(name+'.csv')
 with p.open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),lineterminator='\n');w.writeheader();w.writerows(rs)
 assert p.stat().st_size<=1000000
requests=rows('requests');holds=rows('holdouts');final=rows('final-decisions');samples=rows('samples');out=[]
for f in final:
 if f['objective']!='unchanged-legacy-client':continue
 group=[r for r in requests if r['arm']==f['arm']and r['copy']==f['copy']];start=min(int(r['begin_ns'])for r in group if r['phase']=='training');deploy=next(r for r in group if r['phase']in ['holdout-keep','holdout-rollback']);end=int(deploy['end_ns']);cost=end-start;assert cost>0
 data=[r for r in samples if r['arm']==f['arm']and r['copy']==f['copy']];selected=[r for r in data if r['actor']=='0'and(r['phase']=='training'or(r['phase']in ['holdout-before','holdout-proposal','holdout-after']and r['client']=='L'))];work=sum(int(r['duration_ns'])for r in selected);assert 0<work<cost
 h=[r for r in holds if r['arm']==f['arm']and r['copy']==f['copy']and r['objective']==f['objective']];assert len(h)==3
 gain=min(min(int(r['before_ns']),int(r['after_ns']))-int(r['proposal_ns'])for r in h);remaining=int(f['units']);assert remaining==65536 and all(r['units']=='32768'for r in data if r['phase'].startswith('holdout-')and r['phase']in ['holdout-before','holdout-proposal','holdout-after'])
 saving=max(0,gain)*remaining//32768;break_even=cost*32768//gain+1 if gain>0 else '';kept=f['final_keep']=='True'
 out.append(dict(arm=f['arm'],copy=f['copy'],historical_keep=kept,qualification_begin_ns=start,qualification_end_ns=end,qualification_wall_ns=cost,selected_work_floor_ns=work,minimum_saving_per_32768_units_ns=gain,remaining_units=remaining,projected_remaining_saving_ns=saving,projected_saving_exceeds_qualification=saving>cost,payback_units=break_even,qualification_minus_projected_saving_ns=cost-saving,cold_preload_included=False,scope='posthoc projection from actual same-task brackets; wall includes native controls and reporting; not measured counterfactual profit'))
assert len(out)==6 and sum(r['historical_keep']for r in out)==4 and not any(r['projected_saving_exceeds_qualification']for r in out)
write('qualification',out);counts=dict(existing_KVM_boots=2,new_KVM_boots=0,historical_keeps=4,keeps_covering_qualification_at_actual_remaining_work=0,remaining_units=65536);write('counts',[dict(metric=k,value=v)for k,v in counts.items()])
kept=[r for r in out if r['historical_keep']];low=min(r['qualification_wall_ns']for r in kept)/1e9;high=max(r['qualification_wall_ns']for r in kept)/1e9;pay_low=min(r['payback_units']for r in kept);pay_high=max(r['payback_units']for r in kept)
(OUT/'analysis.md').write_text(f'''# Qualification cost of the existing task-agent decisions

The preceding [same-task holdout](../task-agent-holdout/analysis.md) kept four legacy-client candidates based on lower steady allocation cost. Its actual qualification intervals take **{low:.3f}–{high:.3f} seconds** for those keeps. Only65,536 allocation units remain after each decision. Even extending each candidate's slowest observed positive holdout gain to every remaining unit projects too little saving to repay that already measured qualification charge. This is a posthoc calculation from two existing KVM boots,not another execution or a reclassification of the historical issued decisions.

For each copy,the interval begins at the first training selection request and ends at the actual legacy keep/rollback request. Both timestamps come from the same selected process's CLOCK_MONOTONIC. It includes actual training,three original/proposal/original trials,their sequential unselected controls,reporting and selections. [Qualification rows](qualification.csv) retain the measured parent wall interval and the selected work alone as a smaller accounting floor. No entire other-process workload is silently assigned zero cost. Cold graph loading/view creation,host composition/native profiling,KVM startup,and final workload/restoration are outside that interval,so this is neither complete cold-start cost nor a product-optimized calibration estimate.

The descriptive future-saving rate is the minimum of all three trials' `min(original_before,original_after)-proposal` divided by32,768 units. A nonpositive trial supplies no positive payback forecast. Applying that rate to the four kept copies gives a break-even horizon of **{pay_low:,}–{pay_high:,} units**,versus65,536 actually remaining. The strict formula is `floor(qualification_wall_ns*32768/minimum_positive_gain_ns)+1`. This extrapolates observed finite windows;it is not a measured long-run counterfactual,profit or confidence bound. Host interference/history/future drift remain. [All inputs](../task-agent-holdout/samples.csv), [selections](../task-agent-holdout/requests.csv), [holdouts](../task-agent-holdout/holdouts.csv), [counts](counts.csv).

The historical four keeps remain valid under their declared timing-and-call-count objective;none demonstrates net agent profit for this short remaining workload. This motivates charging measured setup/qualification before publishing a future cost-aware keep. The stronger prealigned native-client refusal and actual retry reduction remain distinct findings. No new body,coverage,KVM run,verifier change or budget. Ordinary-call cost and switching continuity retain their separate [matched-cost](../task-placement/analysis.md) and [worker](../switch-continuity-dense/analysis.md) scopes.

Raw evidence originated in `results/wk-task-agent-holdout-20261017T102558Z/` and may retire after its analysis/extracts are pushed. This reader needs only the committed CSV receipts;it stores an optional compressed source copy only while that raw directory exists. It never recreates a retired evidence directory. Canonical inputs and build trees are untouched.
''')
raw=ROOT/'results/wk-task-agent-holdout-20261017T102558Z'
if raw.is_dir():(raw/'qualification-cost-reader.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
print(json.dumps(counts));print('kept qualification seconds',low,high,'projected payback units',pay_low,pay_high)

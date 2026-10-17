#!/usr/bin/env python3
"""Compare measured resolution under paced/unpaced and shared/separate inputs."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json,statistics
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('continuity',ROOT/'experiments/eval/agent-evolution/task-switch-continuity/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
spec=importlib.util.spec_from_file_location('matrix_run',HERE/'run.py');run=importlib.util.module_from_spec(spec);spec.loader.exec_module(run)
def rows(path):
 with path.open()as f:return list(csv.DictReader(f))
def extract(raw,out):
 counts=base.extract(raw,out,arms=run.ARMS,emit_analysis=False);intervals=rows(out/'intervals.csv');distributions=rows(out/'worker-distributions.csv');tails=rows(out/'worker-tails.csv');configs=[];arms=[]
 for arm in run.ARMS:
  pacing,sharing,order=arm.split('-');s=json.loads(gzip.decompress((raw/arm/'summary.json.gz').read_bytes()));period=20000 if pacing=='paced'else 0;assert s['requested_period_ns']==period and bool(s['separate_backing'])==(sharing=='separate')
  same=(s['parent_backing_dev'],s['parent_backing_ino'])==(s['worker_backing_dev'],s['worker_backing_ino']);assert same==(sharing=='shared')
  configs.append(dict(arm=arm,pacing=pacing,sharing=sharing,order=order,requested_period_ns=period,yield_every_pairs=32,parent_backing_dev=s['parent_backing_dev'],parent_backing_ino=s['parent_backing_ino'],worker_backing_dev=s['worker_backing_dev'],worker_backing_ino=s['worker_backing_ino'],actual_same_file=same,worker_samples=s['worker_samples'],worker_maps_before=s['worker_maps_before'],worker_maps_after=s['worker_maps_after']))
  ii=[r for r in intervals if r['arm']==arm];selected=[r for r in ii if int(r['copy'])>=0];life=[r for r in ii if r['phase']in['cold-cohort-load','graph-retirement']];cadence=next(r for r in distributions if r['arm']==arm and r['measurement']=='actual-start-to-start-cadence');pair=next(r for r in distributions if r['arm']==arm and r['measurement']=='native-mmap-write-unmap');top=max((r for r in tails if r['arm']==arm),key=lambda r:int(r['full_completion_gap_ns']));walls=[int(r['wall_ns'])for r in selected]
  arms.append(dict(arm=arm,pacing=pacing,sharing=sharing,order=order,worker_pairs=s['worker_samples'],cadence_median_ns=float(cadence['median_ns']),cadence_p99_ns=int(cadence['p99_ns']),cadence_maximum_ns=int(cadence['maximum_ns']),pair_median_ns=float(pair['median_ns']),pair_maximum_ns=int(pair['maximum_ns']),selections=len(selected),windows_with_complete_pairs=sum(int(r['complete_pairs'])>0 for r in selected),selection_completions=sum(int(r['completions'])for r in selected),windows_with_completions=sum(int(r['completions'])>0 for r in selected),request_minimum_ns=min(walls),request_median_ns=statistics.median(walls),request_maximum_ns=max(walls),maximum_clipped_selection_gap_ns=max(int(r['maximum_clipped_completion_gap_ns'])for r in selected),largest_full_completion_gap_ns=int(top['full_completion_gap_ns']),largest_gap_overlapping_phases=top['overlapping_request_phases'],lifecycle_windows=len(life),lifecycle_windows_with_complete_pairs=sum(int(r['complete_pairs'])>0 for r in life)))
 matrix=[]
 for pacing,sharing in [('paced','shared'),('unpaced','shared'),('unpaced','separate'),('paced','separate')]:
  data=[r for r in arms if r['pacing']==pacing and r['sharing']==sharing];assert len(data)==2 and{r['order']for r in data}=={'forward','reverse'}
  matrix.append(dict(pacing=pacing,sharing=sharing,boots=2,worker_pairs=sum(r['worker_pairs']for r in data),selections=sum(r['selections']for r in data),windows_with_complete_pairs=sum(r['windows_with_complete_pairs']for r in data),selection_completions=sum(r['selection_completions']for r in data),windows_with_completions=sum(r['windows_with_completions']for r in data),cadence_median_min_ns=min(r['cadence_median_ns']for r in data),cadence_median_max_ns=max(r['cadence_median_ns']for r in data),largest_full_completion_gap_ns=max(r['largest_full_completion_gap_ns']for r in data),maximum_clipped_selection_gap_ns=max(r['maximum_clipped_selection_gap_ns']for r in data),lifecycle_windows=sum(r['lifecycle_windows']for r in data),lifecycle_windows_with_complete_pairs=sum(r['lifecycle_windows_with_complete_pairs']for r in data)))
 for name,data in [('configurations',configs),('arm-summary',arms),('matrix-summary',matrix)]:base.reuse.write(out/(name+'.csv'),data)
 builds=[]
 for name in ['initial-controller-build','controller-build']:
  d=json.loads(gzip.decompress((raw/(name+'.json.gz')).read_bytes()));assert d['rc']==0;builds.append(dict(stage=name,rc=d['rc'],wall_ns=d['wall_ns'],new_KVM_calls=0,note='Host diagnostic; only final controller executes in guests'))
 base.reuse.write(out/'build-attempts.csv',builds)
 base.reuse.write(out/'research-questions.csv',[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in [
  ('coverage','Same six graph instances per boot re-admit/release; no new canonical names','admissions.csv;releases.csv','Zero new whole-image credit'),
  ('overhead','Pacing/backing controls change observer load; actual cadence and API tails retained','arm-summary.csv;worker-distributions.csv','Not isolated ordinary-call or framework cost'),
  ('switching','Complete/partial/absent worker progress distinguished for every request','matrix-summary.csv;intervals.csv;worker-tails.csv','Not a machine-wide pause bound'),
  ('safety','Actual inode/device identity, all contents, full work and VMA restoration checked','configurations.csv;checks.csv;samples.csv','Finite executions; separate mm and disjoint bytes'),
  ('usefulness','Resolution control qualifies interpretation of current mmap agent switching','matrix-summary.csv;arm-summary.csv','No new policy benefit, component or lifetime-profit measurement')]])
 table='\n'.join(f"| {r['pacing']} | {r['sharing']} | {r['windows_with_complete_pairs']}/{r['selections']} | {r['selection_completions']} | {r['cadence_median_min_ns']/1000:.3f}–{r['cadence_median_max_ns']/1000:.3f} | {r['largest_full_completion_gap_ns']/1e6:.3f} |"for r in matrix)
 armtable='\n'.join(f"| {r['arm']} | {r['windows_with_complete_pairs']}/24 | {r['request_median_ns']/1000:.3f} | {r['request_maximum_ns']/1000:.3f} | {r['largest_full_completion_gap_ns']/1e6:.3f} | {r['largest_gap_overlapping_phases']or'outside request windows'} |"for r in arms)
 largest=max(arms,key=lambda r:r['largest_full_completion_gap_ns']);missing_lifecycle=counts['lifecycle_windows']-counts['lifecycle_windows_with_complete_pairs']
 (out/'analysis.md').write_text(f'''# Switching observer resolution and backing-file controls

Eight new real KVM boots test the [unresolved short selections](../task-switch-continuity/analysis.md) without changing the component objects or kernel. One controller binary runs a 2×2 matrix: 20µs requested worker cadence versus continuous sampling,and shared backing with disjoint pages versus independent backing files. Unpaced sampling removes the clock wait;every arm retains reporting and a yield every32 pairs. Every configuration runs both copy-consumption orders;the reverse half also reverses configuration order. Loading always creates three resident original/proposal pairs. Actual device/inode pairs verify file identity rather than relying only on the arm label. [Configurations](configurations.csv), [per-boot outcomes](arm-summary.csv).

| Worker pacing | Backing files | Selections with complete worker pair | In-window completions | Measured median cadence µs,boot range | Largest full completion gap ms |
|---|---|---:|---:|---:|---:|
{table}

Overall,{counts['selection_windows_with_complete_pairs']}/{counts['actual_selection_windows']} selections contain a complete pair;{counts['selection_windows_without_complete_pairs']} remain without one. There are {counts['selection_completions']} completions inside {counts['selection_windows_with_completions']} selection windows,including pairs that began before the request. Lifecycle progress is observed in {counts['lifecycle_windows_with_complete_pairs']}/{counts['lifecycle_windows']} cold-load/retirement windows;{missing_lifecycle} has no complete pair and remains unresolved. Higher pair density does not guarantee more complete-pair observations inside a few-microsecond request.

The worker remains pinned to CPU1 and forks before any manager or compiled view exists. Parent work stays on CPU0 with exactly the same 3072 complete allocation units and 24 actual selections per boot. File-shared variants map/write only page 7 in the worker while the selected process maps pages 0..6 and writes page 0. Independent-file variants retain the same page sizes,offsets and expected contents on a different memfd. [All selected samples](samples.csv), [all checks](checks.csv). Neither mode establishes arbitrary mixed-version shared-state compatibility.

| Boot | Complete-pair windows | Selection median µs | Selection maximum µs | Full gap maximum ms | Maximum-gap overlap |
|---|---:|---:|---:|---:|---|
{armtable}

All {counts['actual_selection_windows']} selection windows retain their complete-pair,completion,partial-overlap and zero-observation cells. A completion inside a request may have begun before it;that is not a complete pair wholly inside it. [Every interval](intervals.csv). The full neighboring-completion gap includes work,reporting,yield and scheduling. The clipped gap records only its intersection with a request and cannot bound the full gap or attribute it to publication. [Full tails](worker-tails.csv), [all cadence/pair distributions](worker-distributions.csv), [matrix totals](matrix-summary.csv). Cold loading and graph retirement remain separate lifecycle intervals rather than being amortized into ordinary-call cost.

This is an observer/input control,not a kernel or compiler speedup. Different pacing creates different CPU,syscall and shared-file pressure;different boots retain placement,history and shared-host variation. The table reports observations,not a causal estimate of a file lock or publication pause. The earlier 41.209ms full gap and 0/48 complete-pair result remain in their original report;this matrix cannot erase them. Missing observations stay unresolved;no zero-cost or machine-wide pause bound follows from a favorable cadence or short API interval.

The largest full gap here is {largest['largest_full_completion_gap_ns']/1e6:.3f}ms in `{largest['arm']}`,overlapping `{largest['largest_gap_overlapping_phases']or'no request window'}`. It occurs with independent backing files in a native baseline,so a shared-file/publication explanation alone is unsupported. The other long cold-load and baseline tails also remain. Neither a short clipped selection gap nor removal of the requested clock wait bounds these full gaps.

All {counts['checks']:,} controller checks pass across {counts['native_worker_pairs']:,} worker pairs and {counts['selected_allocation_units']:,} selected allocation units. All 48 real original/proposal graph instances admit and release;they are repeated versions/copies,not 48 new functions. The worker inherits native selection before any view is created,holds no compiled view descriptor,and restores its VMA count with zero content/address errors. Native mmap retains permission,locking and lifetime ownership. [Admissions](admissions.csv), [exports](exports.csv), [releases](releases.csv), [five research questions](research-questions.csv). No new agent proposal or usefulness gain is measured.

[Identical-input ordinary mmap cost](../task-entry-identical/analysis.md), [charged guest-episode benefit/loss](../task-agent-episode/analysis.md),and these observer effects remain separate. All boots use the same CLOCK_MONOTONIC reader,actual TSC before/after, 4 CPUs/2 GiB and retained 4ef3acb80f74 image. Forced TSC is not a measured cross-CPU synchronization proof. No new verifier,JIT,kernel,KOperation or budget;the inherited 2048-subprogram ceiling versus upstream 256 and million-instruction limit stay unchanged.

Raw:`{raw.relative_to(ROOT)}/`:full compressed worker series,commands/serial,real verifier/JIT outputs,and prepared/source/all-eight-guest launch input archives. No canonical IR/BTF/image copied. [Actual KVM attempts](attempts.csv), [host build attempts](build-attempts.csv), [preparation](preparation.md). Replay:`run.py --prepare`,then`--state STATE --arm ARM` for the declared eight arms;read with`report.py --raw RAW --out OUT`.
''')
 for name in ['interval-readback','retirement']:
  p=raw/(name+'.json.gz')
  if p.exists():
   data=json.loads(gzip.decompress(p.read_bytes()));records=data if name=='interval-readback'else data['removed']
   if name=='interval-readback':assert all(r['passed']for r in records)
   base.reuse.write(out/(name+'.csv'),records)
   with(out/'analysis.md').open('a')as f:
    if name=='interval-readback':f.write('\nAn [independent full-gap walk](interval-readback.csv) reproduces all224 interval projections and their complete-pair/completion counts. This host readback adds no KVM execution.\n')
    else:f.write('\nAfter result commit `'+data['result_commit']+'` was pushed, all '+str(data['archives_compared'])+' archived build members matched. The completed matrix build and older guest-episode full raw were removed after confirming their analysis/CSV were pushed. [Allocated-file retirements](retirement.csv) are not exclusive physical bytes freed. The latest task-continuity/matrix full raws, six frozen replay inputs and active census remain.\n')
 return counts
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Report observed worker progress and unresolved short switching windows."""
from pathlib import Path
import argparse,bisect,gzip,importlib.util,json,math,statistics,tarfile
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('reuse',ROOT/'experiments/eval/agent-evolution/task-agent-reuse/report.py');reuse=importlib.util.module_from_spec(spec);spec.loader.exec_module(reuse)
def dist(values):
 v=sorted(values);return dict(samples=len(v),minimum_ns=v[0],median_ns=statistics.median(v),p99_ns=v[math.ceil(.99*len(v))-1],maximum_ns=v[-1])
def extract(raw,out,arms=('forward','reverse'),emit_analysis=True):
 out.mkdir(parents=True,exist_ok=True);tables={};intervals=[];distributions=[];tails=[];exports=[];attempts=[];all_pulses=checks=parent_units=0
 with tarfile.open(raw/'prepared-inputs.tar.gz')as prepared,tarfile.open(raw/'guest-launch-inputs.tar.gz')as guests,tarfile.open(ROOT/'results/wk-task-agent-20261017T100419Z/prepared-inputs.tar.gz')as base:
  for name in ['v0.o','v1.o','task-manager.o','fields.tsv','policy-native.o']:assert prepared.extractfile(name).read()==base.extractfile(name).read(),name
  for arm in arms:
   for name in ['controller','v0.o','v1.o','task-manager.o','fields.tsv']:assert prepared.extractfile(name).read()==guests.extractfile(f'guest/{arm}-guest/fs/{name}').read(),(arm,name)
 for arm in arms:
  f=raw/arm;s=json.loads(gzip.decompress((f/'summary.json.gz').read_bytes()));assert s['errors']==s['worker_errors']==int(gzip.decompress((f/'controller.rc.gz').read_bytes()))==0 and bool(s['reverse'])==arm.endswith('reverse')and s['selected_pid']!=s['worker_pid']and s['clock']=='CLOCK_MONOTONIC'
  assert s['worker_maps_before']==s['worker_maps_after']>0 and s['requested_period_ns']in[0,20000]
  for when in ['before','after']:assert gzip.decompress((f/f'clock-{when}.gz').read_bytes()).strip()==b'tsc'
  command=json.loads(gzip.decompress((raw/(arm+'-command.json.gz')).read_bytes()));assert command['image_sha256']=='4ef3acb80f7487bdcdb7d29b26ae2fd1288bae04d8332f98b935861ff806ba0c'
  data={name:reuse.rows(f/(name+'.csv.gz'))for name in ['checks','requests','samples','admissions','releases']}
  for name,rows in data.items():tables.setdefault(name,[]).extend(dict(arm=arm,**r)for r in rows)
  cc,rr,ss,aa,release=[data[name]for name in ['checks','requests','samples','admissions','releases']]
  assert all(r['passed']=='1'and r['actual']==r['expected']for r in cc)
  assert len(rr)==28 and len(ss)==48 and len(aa)==len(release)==6
  assert len({r['target']for r in aa})==6 and all(r['load_rc']=='0'and int(r['view_fd'])>0 for r in aa)and all(r['released']=='1'for r in release)and{r['program_id']for r in aa}=={r['program_id']for r in release}
  order=['2','1','0']if arm.endswith('reverse')else['0','1','2'];phases=['original','proposal','original-restored','native-restored'];chosen=[r for r in rr if int(r['copy'])>=0]
  assert[(r['copy'],int(r['round']),r['phase'])for r in chosen]==[(copy,n,phase)for copy in order for n in range(2)for phase in phases]
  for r in rr:assert r['rc']=='0'and int(r['wall_ns'])==int(r['end_ns'])-int(r['begin_ns'])>0
  assert all(int(b['begin_ns'])>int(a['end_ns'])for a,b in zip(rr,rr[1:]))
  assert[r['phase']for r in rr if int(r['copy'])<0]==['baseline-before','cold-cohort-load','graph-retirement','baseline-after']
  for r in ss:
   version=1 if r['phase']=='proposal'else-1 if r['phase']=='native-restored'else 0;assert int(r['version'])==version and int(r['pid'])==s['selected_pid']and r['completed']==r['units']=='64'and r['errors']=='0'and r['maps_before']==r['maps_after']and int(r['maps_before'])>0 and int(r['duration_ns'])>0
   retry=64 if r['client']=='L'and version!=1 else 0;assert r['client']in['L','N']and int(r['retries'])==retry and int(r['mmap_calls'])==int(r['munmap_calls'])==64+retry
  for r in chosen:
   matching=[x for x in ss if all(x[k]==r[k]for k in ['copy','round','phase','version'])];assert len(matching)==2 and{x['client']for x in matching}=={'L','N'}
  pulses=reuse.rows(f/'pulses.csv.gz');assert len(pulses)==s['worker_samples']>1;all_pulses+=len(pulses);checks+=len(cc);parent_units+=sum(int(r['completed'])for r in ss)
  begins=[];ends=[];durations=[]
  for sequence,r in enumerate(pulses):
   begin,end=int(r['begin_ns']),int(r['end_ns']);assert int(r['sequence'])==sequence and int(r['pid'])==s['worker_pid']and r['cpu']=='1'and r['errors']=='0'and end-begin==int(r['duration_ns'])>0
   if ends:assert begin>ends[-1]
   begins.append(begin);ends.append(end);durations.append(end-begin)
  for name,values in [('native-mmap-write-unmap',durations),('actual-start-to-start-cadence',[b-a for a,b in zip(begins,begins[1:])]),('actual-completion-gaps',[b-a for a,b in zip(ends,ends[1:])])]:distributions.append(dict(arm=arm,measurement=name,**dist(values)))
  for r in rr:
   begin,end=int(r['begin_ns']),int(r['end_ns']);lo=bisect.bisect_left(ends,begin);hi=bisect.bisect_right(ends,end);completion_times=ends[lo:hi];cuts=[begin,*completion_times,end];clipped=max(b-a for a,b in zip(cuts,cuts[1:]));inside=[i for i in range(lo,hi)if begins[i]>=begin]
   overlaps=range(max(0,bisect.bisect_right(ends,begin)),bisect.bisect_left(begins,end));overlap_durations=[durations[i]for i in overlaps]
   intervals.append(dict(arm=arm,**r,complete_pairs=len(inside),completions=len(completion_times),overlapping_pairs=len(overlap_durations),maximum_overlapping_pair_ns=max(overlap_durations)if overlap_durations else'',maximum_clipped_completion_gap_ns=clipped,completion_before_window=lo>0,completion_after_window=hi<len(ends),no_complete_pair=not inside,scope='One unselected native worker; sampled progress, not machine-wide pause or attribution'))
  for i in sorted(range(1,len(ends)),key=lambda i:ends[i]-ends[i-1],reverse=True)[:50]:
   overlap=[r['phase']for r in rr if int(r['begin_ns'])<ends[i]and int(r['end_ns'])>ends[i-1]]
   tails.append(dict(arm=arm,preceding_completion_ns=ends[i-1],following_completion_ns=ends[i],full_completion_gap_ns=ends[i]-ends[i-1],following_pair_ns=durations[i],overlapping_request_phases=';'.join(overlap),scope='Full observed gap includes reporting/yield/preemption; overlap is not causation'))
  for copy in range(3):
   for version in range(2):exports.append(dict(arm=arm,copy=copy,version=version,**next(r for r in reuse.rows(f/f'copy{copy}-version{version}.exports.csv.gz')if r['function']=='__x64_sys_mmap')))
  attempts.append(dict(stage='KVM',arm=arm,rc=0,new_KVM_calls=1,image_sha256=command['image_sha256'],clock='CLOCK_MONOTONIC',actual_before='tsc',actual_after='tsc'))
 for name,rows in tables.items():reuse.write(out/(name+'.csv'),rows)
 for name,rows in [('intervals',intervals),('worker-distributions',distributions),('worker-tails',tails),('exports',exports),('attempts',attempts)]:reuse.write(out/(name+'.csv'),rows)
 build=json.loads(gzip.decompress((raw/'controller-build.json.gz').read_bytes()));assert build['rc']==0;reuse.write(out/'preparation.csv',[dict(stage='host-controller-build',rc=0,wall_ns=build['wall_ns'],new_KVM_calls=0)])
 summaries=[]
 for phase in ['cold-cohort-load','original','proposal','original-restored','native-restored','graph-retirement','baseline-before','baseline-after']:
  rows=[r for r in intervals if r['phase']==phase];summaries.append(dict(phase=phase,windows=len(rows),windows_with_complete_pair=sum(r['complete_pairs']>0 for r in rows),complete_pairs=sum(r['complete_pairs']for r in rows),maximum_clipped_completion_gap_ns=max(r['maximum_clipped_completion_gap_ns']for r in rows),request_minimum_ns=min(int(r['wall_ns'])for r in rows),request_median_ns=statistics.median(int(r['wall_ns'])for r in rows),request_maximum_ns=max(int(r['wall_ns'])for r in rows)))
 reuse.write(out/'progress-summary.csv',summaries)
 selections=[r for r in intervals if int(r['copy'])>=0];lifecycle=[r for r in intervals if r['phase']in['cold-cohort-load','graph-retirement']]
 counts=dict(kvm_boots=len(arms),checks=checks,failed_checks=0,loaded_bodies=6*len(arms),released_graphs=6*len(arms),selected_allocation_units=parent_units,native_worker_pairs=all_pulses,actual_selection_windows=len(selections),selection_windows_with_complete_pairs=sum(r['complete_pairs']>0 for r in selections),selection_windows_without_complete_pairs=sum(r['complete_pairs']==0 for r in selections),selection_completions=sum(r['completions']for r in selections),selection_windows_with_completions=sum(r['completions']>0 for r in selections),lifecycle_windows=len(lifecycle),lifecycle_windows_with_complete_pairs=sum(r['complete_pairs']>0 for r in lifecycle),new_whole_image_credit=0,new_component_demonstrations=0)
 reuse.write(out/'counts.csv',[dict(metric=k,value=v)for k,v in counts.items()])
 reuse.write(out/'research-questions.csv',[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in [
  ('coverage','Original/proposal graph copies re-admit and release; no new names','admissions.csv;releases.csv','No whole-image gain'),
  ('overhead','Actual native worker cadence and synchronous selection times retained','worker-distributions.csv;intervals.csv','Observer workload is present; no isolated ordinary-call price'),
  ('switching','Count actual complete worker pairs inside each request and lifecycle interval','progress-summary.csv;intervals.csv','Zero-pair windows unresolved; no machine-wide pause bound'),
  ('safety','Native child starts before any compiled view; disjoint backing pages retain contents and VMAs','checks.csv;samples.csv','Finite executions, separate mm; not arbitrary shared-state compatibility'),
  ('usefulness','Fills progress scope missing from the current mmap agent episode','progress-summary.csv;worker-tails.csv','No new agent benefit measurement')]])
 if not emit_analysis:return counts
 table='\n'.join(f"| {r['phase']} | {r['windows_with_complete_pair']}/{r['windows']} | {r['complete_pairs']:,} | {r['request_median_ns']/1000:.3f} | {r['maximum_clipped_completion_gap_ns']/1000:.3f} |"for r in summaries)
 cadence=[r for r in distributions if r['measurement']=='actual-start-to-start-cadence'];cadence_text='; '.join(f"{r['arm']} median {r['median_ns']/1000:.3f}µs, p99 {r['p99_ns']/1000:.3f}µs, maximum {r['maximum_ns']/1000:.3f}µs"for r in cadence)
 (out/'analysis.md').write_text(f'''# Worker progress during mmap task-entry publication

Two new real KVM boots measure an unselected native mmap worker during cold graph loading, 24 actual task-view selections per boot,and final graph retirement on the same 4ef task-entry image used by the [matched agent episodes](../task-agent-episode/analysis.md). This supplies current-component observations that the earlier predicate/different-image continuity study cannot provide. Same original/proposal objects and one controller binary;copy consumption reverses in the second boot. No new component or whole-image link credit.

| Phase | Windows with a complete worker pair | Complete pairs | Request median µs | Largest clipped completion gap µs |
|---|---:|---:|---:|---:|
{table}

{counts['selection_windows_with_complete_pairs']}/48 selections contain a complete native mmap/write/unmap pair;{counts['selection_windows_without_complete_pairs']} have no complete pair and remain unresolved at that granularity. There are {counts['selection_completions']} completions inside {counts['selection_windows_with_completions']} selection windows;they are not complete pairs wholly inside those requests. Completions and partially overlapping pairs are separate in [every interval](intervals.csv). Cold load and graph retirement retain their actual counts rather than being hidden in per-call cost. The clipped gap is the largest part of that interval with no recorded completion,including its edges;it is not time attributed to publication or a machine-wide stall bound. [Summary](progress-summary.csv).

The largest full worker completion gap is {max(r['full_completion_gap_ns']for r in tails)/1e6:.3f}ms and overlaps several selection windows. A short request can sit inside a much longer native operation/gap;clipping each window cannot bound that full gap or establish which work caused it. The actual short selection requests are also frequently below one ordinary worker pair's duration. No complete-pair observation is fabricated from a favorable median cadence.

The worker requests 20µs cadence using a userspace clock wait with a yield every 32 pairs. Actual start-to-start cadence: {cadence_text}. [Worker distributions](worker-distributions.csv) retain pair duration,completion gaps and all tails; [largest 50 full completion gaps per boot](worker-tails.csv) include any interval overlap without treating overlap as cause. Reporting,yield,ordinary mmap work,scheduling and shared-host preemption all remain in these gaps. Clock-interface readbacks and CPU affinity are recorded;forcing TSC is not an independently measured cross-CPU synchronization proof.

The controller is pinned to CPU0; the worker forks and pins CPU1 **before the manager or any compiled graph exists**,so it inherits native selection and holds no view descriptors. Both map one shared backing file with separate mm trees. The selected workload maps pages 0..6 and writes page 0;the worker maps/writes page 7. Disjoint byte ownership avoids a fixture race while retaining real shared-file allocation/locking paths. The parent exercises both legacy and already-aligned clients after every selection;original/native legacy work retries 64 times while the proposal removes those retries. [All checks](checks.csv), [functional samples](samples.csv). This does not establish arbitrary mixed-version shared-state compatibility.

All {checks:,} controller checks pass;the selected process completes {parent_units:,} allocation units and the native worker completes {all_pulses:,} mapped/write/unmap pairs with no content/address error or retained VMA. All 12 real body instances admit and release. [Admissions/exports](admissions.csv), [exports](exports.csv), [releases](releases.csv), [five research questions](research-questions.csv). The worker stops only after the final native baseline;all measured pairs remain in compressed raw output,with no source work cap. Native mmap owns locking,permissions and lifetime validation.

These are switching-progress measurements with an extra CPU1 observer workload. They do not establish improved call cost or repeat the earlier workload-benefit result. [Identical-input ordinary mmap cost](../task-entry-identical/analysis.md) and [charged guest-episode benefit/loss](../task-agent-episode/analysis.md) retain their separate scopes. Both boots use CLOCK_MONOTONIC,actual TSC before/after, 4 CPUs/2 GiB and retained 4ef3acb80f74 image. No new verifier,JIT,kernel,KOperation or budget;the inherited 2048-subprogram ceiling versus upstream 256 and million-instruction limit are unchanged.

Raw:`{raw.relative_to(ROOT)}/`:full compressed worker series,commands/serial,actual verifier/JIT outputs,and prepared/source/all-guest launch input archives. No canonical IR/BTF/image copied. [Attempts](attempts.csv), [host preparation](preparation.md). Replay:`run.py --prepare`,then`--state STATE --arm forward` and`--arm reverse`;extract with`report.py --raw RAW --out OUT`.
''')
 for name in ['interval-readback','retirement']:
  file=raw/(name+'.json.gz')
  if file.exists():
   data=json.loads(gzip.decompress(file.read_bytes()));records=data if name=='interval-readback'else data['removed']
   if name=='interval-readback':assert all(r['passed']for r in records)
   reuse.write(out/(name+'.csv'),records)
   with(out/'analysis.md').open('a')as f:
    if name=='interval-readback':f.write('\nAn [independent walk of every full completion gap](interval-readback.csv) reproduces all56 interval projections,complete-pair and completion counts. This host readback adds no KVM execution.\n')
    else:f.write('\nAfter result commit `'+data['result_commit']+'` was pushed, all '+str(data['archives_compared'])+' archived build members matched. The completed owned build and older shortcircuit full raw were removed after confirming their analysis/CSV were pushed. [Allocated-file retirements](retirement.csv) do not state exclusive physical bytes freed. The latest episode/task-continuity full raws, six frozen replay inputs and active census remain.\n')
 return counts
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()

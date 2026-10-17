#!/usr/bin/env python3
"""Separate synchronous publication latency from concurrent worker progress."""
from pathlib import Path
from collections import defaultdict
from bisect import bisect_left,bisect_right
import argparse,csv,gzip,io,json,statistics
ROOT=Path(__file__).resolve().parents[4]
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(p,rs):
 with p.open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rs for k in r)),lineterminator='\n');w.writeheader();w.writerows(rs)
 assert p.stat().st_size<=1000000,p
def distribution(v):
 v=sorted(v)
 return dict(samples=len(v),minimum_ns=v[0]if v else'',median_ns=statistics.median(v)if v else'',p95_ns=v[min(len(v)-1,int(.95*len(v)))]if v else'',maximum_ns=v[-1]if v else'')
def extract(raw,out):
 out.mkdir(parents=True,exist_ok=True);checks=[];entries=[];loads=[];requests=[];intervals=[];attempts=[];exports=[];worker=[];extremes=[]
 total_pulses=0;modes=set()
 for arm in ['replay-0','replay-1']:
  folder=raw/arm;s=json.loads(gzip.decompress((folder/'summary.json.gz').read_bytes()));rc=int(gzip.decompress((folder/'controller.rc.gz').read_bytes()));assert rc==s['errors']==0 and s['clock']=='CLOCK_MONOTONIC';dense=bool(s.get('dense',False));modes.add(dense)
  for name in ['clock-before','clock-after']:assert gzip.decompress((folder/(name+'.gz')).read_bytes()).strip()==b'tsc'
  pulses=read(folder/'pulses.csv.gz');assert len(pulses)==s['pulses'] and pulses;total_pulses+=len(pulses)
  begins=[int(p['begin_ns'])for p in pulses];ends=[int(p['end_ns'])for p in pulses]
  for i,p in enumerate(pulses):
   assert int(p['index'])==i and p['rc']==p['content_errors']=='0'and p['cpu_before']==p['cpu_after']=='1'and int(p['pid'])>1
   assert int(p['end_ns'])>=int(p['begin_ns'])
   if i:assert int(p['begin_ns'])>=int(pulses[i-1]['end_ns'])
  attempts.append(dict(arm=arm,controller_rc=rc,worker_pid=pulses[0]['pid'],controller_cpu=0,worker_cpu=1,pulses=len(pulses),clock='CLOCK_MONOTONIC',actual_clock_before='tsc',actual_clock_after='tsc'))
  for name,dest in [('checks',checks),('entry-bytes',entries),('loads',loads)]:dest.extend(dict(arm=arm,**r)for r in read(folder/(name+'.csv.gz')))
  for copy in range(3):
   for form in ['original','proposed']:
    r=next(r for r in read(folder/f'copy{copy}-{form}.exports.csv.gz')if r['function']=='is_mergeable_anon_vma');exports.append(dict(arm=arm,copy=copy,form=form,**r))
  arm_requests=read(folder/'requests.csv.gz');assert len(arm_requests)==18
  windows=read(folder/'windows.csv.gz')
  for kind,rs in [('request',arm_requests),('control',windows)]:
   for r in rs:
    lo,hi=int(r['begin_ns']),int(r['end_ns']);assert hi>lo
    if kind=='request':assert r['rc']=='0'and int(r['wall_ns'])==hi-lo;requests.append(dict(arm=arm,**r))
    # Bound only gaps between observed completion timestamps, clipped to the
    # request/control interval. Intentional sleeps and host scheduling remain.
    completions=ends[bisect_left(ends,lo):bisect_right(ends,hi)]
    edges=[lo,*completions,hi];gaps=[b-a for a,b in zip(edges,edges[1:])]
    left,right=bisect_left(begins,lo),bisect_right(ends,hi)
    durations=[ends[i]-begins[i]for i in range(left,right)]
    overlap=max(0,bisect_left(begins,hi)-bisect_right(ends,lo))
    scope='dense unselected worker; pair is two ordinary mprotect calls; 20us requested clock wait and periodic yield'if dense else'periodic unselected worker; pair is two ordinary mprotect calls; gaps include deliberate 200us sleeps'
    intervals.append(dict(arm=arm,kind=kind,copy=r['copy'],round=r['round'],operation=r['operation'],begin_ns=lo,end_ns=hi,wall_ns=hi-lo,completed_pairs=len(durations),completions=len(completions),overlapping_pairs=overlap,maximum_clipped_completion_gap_ns=max(gaps),pair_median_ns=statistics.median(durations)if durations else'',pair_maximum_ns=max(durations)if durations else'',scope=scope))
  # Keep the raw full series compressed; commit bounded tails and aggregate data.
  for metric in ['pair_duration','start_gap']:
   candidates=[]
   for i,p in enumerate(pulses):
    if metric=='start_gap'and not i:continue
    value=int(p['end_ns'])-int(p['begin_ns'])if metric=='pair_duration'else int(p['begin_ns'])-int(pulses[i-1]['begin_ns'])
    candidates.append((value,p))
   worker.append(dict(arm=arm,metric=metric,**distribution([v for v,p in candidates])))
   for value,p in sorted(candidates,key=lambda x:x[0],reverse=True)[:16]:extremes.append(dict(arm=arm,metric=metric,value_ns=value,**p))
 assert len(modes)==1
 assert all(r['passed']=='1'for r in checks)and all(r['matched']=='1'for r in entries)and all(r['original_rc']==r['proposed_rc']=='0'for r in loads)
 assert len(entries)==36 and len(loads)==6
 for arm in ['replay-0','replay-1']:assert len({r['address']for r in exports if r['arm']==arm})==6
 pauses=[];progress=[]
 for op in ['cold-link','hot-switch','restore-native']:
  selected=[r for r in intervals if r['kind']=='request'and r['operation']==op];assert len(selected)==12
  pauses.append(dict(operation=op,**distribution([r['wall_ns']for r in selected]),scope='synchronous controller API wall time; not machine pause'))
 for op in ['native-baseline','sleep-control','pre-request','post-request','cold-link','hot-switch','restore-native']:
  selected=[r for r in intervals if r['operation']==op];progress.append(dict(operation=op,intervals=len(selected),intervals_with_completed_pair=sum(r['completed_pairs']>0 for r in selected),completed_pairs=sum(r['completed_pairs']for r in selected),minimum_pairs_per_interval=min(r['completed_pairs']for r in selected),maximum_clipped_completion_gap_ns=max(r['maximum_clipped_completion_gap_ns']for r in selected),maximum_observed_pair_ns=max((r['pair_maximum_ns']for r in selected if r['pair_maximum_ns']!=''),default=''),scope='sampled progress of one pinned unselected process; no universal stall bound'))
 counts=dict(kvm_boots=2,check_rows=len(checks),failed_checks=0,entry_byte_checks=len(entries),resident_bodies_per_boot=6,publication_requests=len(requests),worker_pairs=total_pulses,worker_syscalls=2*total_pulses,worker_content_comparisons=3*total_pulses,new_whole_image_linked_credit=0)
 for name,rs in [('attempts',attempts),('checks',checks),('entries',entries),('loads',loads),('exports',exports),('requests',requests),('intervals',intervals),('switch-latency',pauses),('worker-progress',progress),('worker-distributions',worker),('worker-tails',extremes),('counts',[dict(metric=k,value=v)for k,v in counts.items()])]:write(out/(name+'.csv'),rs)
 latency_table='\n'.join('| '+' | '.join(str(r[k])for k in ['operation','samples','median_ns','maximum_ns'])+' |'for r in pauses)
 progress_table='\n'.join('| '+' | '.join(str(r[k])for k in ['operation','intervals','intervals_with_completed_pair','completed_pairs','maximum_clipped_completion_gap_ns'])+' |'for r in progress)
 restore=next(r for r in progress if r['operation']=='restore-native')
 cadence=[r['median_ns']/1e6 for r in worker if r['metric']=='start_gap']
 sampling_text=f'''The worker requests a200µs sleep after each pair,but actual median start-to-start cadence is{cadence[0]:.3f}/{cadence[1]:.3f}ms. A requested sleep is not a sampling-resolution guarantee. These samples cannot resolve most1–2ms cold/hot windows:zeros remain explicitly unmeasured continuity,not evidence of a stop. Completion gaps include deliberate sleeps,guest scheduling and shared-host noise;they are not pure patch pauses. Each maximum clips adjacent completion timestamps to the measured interval,including its first/last edges. This sampled process does not establish a machine-wide or worst-case stall bound. [Every interval](intervals.csv),[worker distribution](worker-distributions.csv),[largest tails](worker-tails.csv). Adjacent native and pre/post windows plus a200ms controller sleep control retain baseline interruptions. Pins constrain guest CPUs,not host CPU placement or clock synchronization;no cross-process sub-microsecond attribution is claimed.'''
 if dense:
  cold=next(r for r in progress if r['operation']=='cold-link');hot=next(r for r in progress if r['operation']=='hot-switch')
  sampling_text=f'''The [earlier sleeping worker](../switch-continuity/analysis.md) actually sampled at4ms and left most cold/hot intervals unresolved. Here the worker waits in userspace on the same monotonic clock until20µs from each pair's start and calls sched_yield every32 pairs. Actual median start-to-start cadence is{cadence[0]*1000:.3f}/{cadence[1]*1000:.3f}µs. This is a different,more active load profile,not a causal before/after kernel optimization. The requested period remains a target,not a worst-case bound.

Complete pairs now occur in{cold['intervals_with_completed_pair']}/{cold['intervals']} cold-link and{hot['intervals_with_completed_pair']}/{hot['intervals']} hot-switch intervals. Their largest clipped completion gaps are{cold['maximum_clipped_completion_gap_ns']/1e3:.3f}/{hot['maximum_clipped_completion_gap_ns']/1e3:.3f}µs. A larger{next(r['maximum_clipped_completion_gap_ns'] for r in progress if r['operation']=='pre-request')/1e6:.3f}ms gap occurs in a pre-request window;it is retained without blaming publication. All intervals,including zeros,remain in the CSV. This measures progress of one held unselected process,not a whole-machine or worst-case pause bound. Completion gaps include the deliberate clock wait,yields,guest scheduling and shared-host noise;they are not pure patch pauses. Each maximum clips adjacent completion timestamps to the measured interval,including its first/last edges. [Every interval](intervals.csv),[worker distribution](worker-distributions.csv),[largest tails](worker-tails.csv). Adjacent native and pre/post windows plus a200ms controller sleep control retain baseline interruptions. Pins constrain guest CPUs,not host CPU placement or clock synchronization;no cross-process sub-microsecond attribution is claimed.'''
 text=f'''# PoC8 continuation: caller latency versus unselected progress

Two real KVM replays investigate the [matched run's long native-restoration request](../matched/analysis.md). One selected PID1 controller on guest CPU0 performs cold linking,hot switching and restoration;one held unselected process on guest CPU1 executes ordinary `mprotect` read-only/read-write pairs on its own three-page data arena. Both use the inherited `clock_gettime(CLOCK_MONOTONIC)` helper. All {counts['publication_requests']} requests succeed and all {len(entries)} entry-byte checks match. No tracing observer is attached. This is a bounded switching measurement for the already-executing no-hook `mm/vma.c:is_mergeable_anon_vma`,not completion of the general composition acceptance PoCs.

**Synchronous caller latency**,including request transport,journal work,kernel patch/drain and guest/host scheduling:

| Operation | Requests | Median ns | Maximum ns |
|---|---:|---:|---:|
{latency_table}

**Concurrent progress**,separate from API wall time:

| Interval | Windows | With a complete pair | Completed pairs | Largest clipped completion gap ns |
|---|---:|---:|---:|---:|
{progress_table}

All{restore['intervals']} restoration intervals contain completed worker pairs ({restore['completed_pairs']} total,minimum{restore['minimum_pairs_per_interval']} per request). Their largest clipped gap is{restore['maximum_clipped_completion_gap_ns']/1e6:.3f}ms,versus native-baseline{next(r['maximum_clipped_completion_gap_ns'] for r in progress if r['operation']=='native-baseline')/1e6:.3f}ms. Thus the controller's full restoration wait is not a continuous stop of this worker in these executions. This does not identify the wait's kernel cause or show that affinity/concurrency repaired the earlier long tail;the experiment and scheduling conditions changed.

{sampling_text}

The child's policy remains original throughout:when the entry is linked it executes the real unchanged compiled path selected by its non-PID1 TGID;when restored it executes native. No claim that the child always executes native machine code is made. The final child data region merges to one VMA,all{counts['worker_content_comparisons']:,} sentinel comparisons pass and unmapping succeeds. PID1's fresh arena after each switch has the expected1/3/1 VMAs for unchanged/proposed/native code and matching17/29/43 bytes. There are{counts['worker_pairs']:,} worker pairs,{counts['worker_syscalls']:,} ordinary syscalls and{len(checks)} passing checks. Samples at both CPU endpoints are1,with no dropped records. No work truncation or ignored syscall failure supplies success.

Three independent original/proposal pairs (six resident bodies) are loaded before timing in each boot and remain until worker completion and restoration. Each pair receives two cycles,in reversed original/proposal order. Real source-derived bodies,the checked TGID selector and field metadata are reused from the [agent loop](../analysis.md);normal verification/load logs and distinct JIT exports are retained. This run changes the experiment controller only. No new full-C compilation,current-compiler coverage,placeholder,verifier/JIT/kernel change,KOperation or budget change. Zero new whole-image names. The earlier matched ordinary-call cost and workload benefit stay in their own report;this continuation adds no usefulness or isolated per-call price claim.

Raw:`{raw.relative_to(ROOT)}/`;plan,exact source/tools/prepared inputs,host build receipt,actual QEMU command,serial,verifier/JIT,journal and full compressed pulse CSV. Borrowed9fee8d4a292c image,Linux7.1.8#6,four CPUs/2GiB,actual TSC before/after;unchanged million-instruction budget,inherited2048 versus upstream256 subprogram cap. No canonical IR/BTF/image copy. There is no separate all-native boot here;the matched experiment supplies the earlier native functional oracle,while these boots retain native-entry baseline windows. Reproduce:`report.py --raw {raw.relative_to(ROOT)} --out OUT`. Restore archived inputs into owned scratch then use`run.py --state STATE --label replay-0` and`replay-1`;`run.py --prepare` rebuilds from retained frozen foundation archives. Coverage remains on the12-hour schedule.
'''
 if dense:
  text=text.replace('# PoC8 continuation: caller latency versus unselected progress','# PoC8: dense unselected progress during publication')
  text=text.replace('This run changes the experiment controller only.','This run changes the experiment controller only;its shared sample capacity is524,288 rows and overflow is a failure,never silently dropped evidence.')
  text=text.replace('`report.py --raw ','`../switch-continuity/report.py --raw ').replace('`run.py --state STATE --label replay-0`','`../switch-continuity/run.py --state STATE --label replay-0`').replace('`run.py --prepare`','`../switch-continuity/run.py --prepare --dense`')
  questions=[dict(question='coverage',result='One previously executing ordinary memory predicate; two held processes; one selected; zero new whole-image credit',evidence='entries.csv;exports.csv',limit='Frozen 9fee image; current census and RT cohort remain separate'),dict(question='overhead',result='Same monotonic reader; prior matched ordinary syscall costs remain separate from current API latency and worker gaps',evidence='../matched/ordinary-call-cost.csv;switch-latency.csv;worker-distributions.csv',limit='No isolated binding/router price or causal dense-versus-sleeping speed comparison'),dict(question='switching',result=f"36 successful requests; complete worker pairs in {cold['intervals_with_completed_pair']}/12 cold and {hot['intervals_with_completed_pair']}/12 hot intervals",evidence='requests.csv;intervals.csv;worker-progress.csv',limit='One sampled unselected process; not machine-wide or worst-case pause bounds'),dict(question='safety',result=f"{len(checks)} controller checks;36 entry checks;{counts['worker_content_comparisons']} sentinel comparisons pass",evidence='checks.csv;entries.csv;counts.csv',limit='Finite data continuity; not arbitrary shared-state compatibility or a state inverse'),dict(question='usefulness',result='Existing no-hook agent proposal has separate matched workload and pressure-triggered keep/rollback evidence',evidence='../matched/workload-costs.csv;../pressure/decisions.csv',limit='This dense continuation adds no application benefit or new agent decision')]
  write(out/'research-questions.csv',questions);text+='\n[Five research questions](research-questions.csv) keeps these bounded switching observations alongside the separate ordinary-cost,usefulness and agent-decision evidence.\n'
 if (raw/'retirement.json.gz').exists():
  receipt=json.loads(gzip.decompress((raw/'retirement.json.gz').read_bytes()));r=receipt['retirement'];write(out/'retirement.csv',[r]);text+=f"\nAfter analysis/CSV push,{r['archived_members_byte_compared']} archived members were byte-compared before retiring`{r['path']}`:{r['regular_files']} files/{r['allocated_file_bytes']} allocated bytes (not exclusive reclamation). These extracts reproduce after build deletion. [Retirement](retirement.csv).\n"
  old=receipt.get('older_raw_retirements',[])
  if old:
   write(out/'raw-retirement.csv',old)
   if dense:text+='\n[Older raw retirement](raw-retirement.csv) records removal of the completed matched raw run and obsolete original-agent payloads only after all corresponding analyses and CSVs matched origin/main. Their extracts remain;their raw commands now describe historical inputs. The original foundation retains only prepared-inputs.tar.gz,controller-source.tar.gz and controller-final-build.json.gz,which the replay preparer still consumes. The two newest sleeping/dense continuity raw runs and the active whole-image census remain.\n'
   else:text+='\n[Older raw retirement](raw-retirement.csv) records three completed order/pressure/call-span raw directories removed only after every corresponding analysis and CSV matched origin/main. Their committed extracts remain;their raw replay commands now describe historical inputs. The two newest matched/continuity runs and the frozen original agent input foundation remain,as does the active whole-image census.\n'
 (out/'analysis.md').write_text(text);return counts
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve())))
if __name__=='__main__':main()

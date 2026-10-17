#!/usr/bin/env python3
"""Native-path controls across the retained original and task-entry images."""
from pathlib import Path
from collections import defaultdict
import argparse,csv,gzip,io,json,statistics
ROOT=Path(__file__).resolve().parents[4]
ARMS=[('original-forward','original',False),('task-forward','task',False),('task-reverse','task',True),('original-reverse','original',True)]
IMAGES={'original':'aa8331b8475b57d0676b27329adc333513a81245f5b35337f5c82a2bd6f7ad83','task':'4ef3acb80f7487bdcdb7d29b26ae2fd1288bae04d8332f98b935861ff806ba0c'}
KEY=['page_size','raw_hint','expected_hint','length','prot','flags','offset','backing_fd','map_limit','maps_before']
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(p,rs):
 with p.open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rs for k in r)),lineterminator='\n');w.writeheader();w.writerows(rs)
 assert p.stat().st_size<=1000000,p
def dist(v):return dict(samples=len(v),minimum_ns=min(v),median_ns=statistics.median(v),maximum_ns=max(v))
def extract(raw,out):
 out.mkdir(parents=True,exist_ok=True);queries=[];allocations=[];checks=[];attempts=[];clocks=[];query_windows=[];alloc_windows=[];matches=[];query_contrasts=[];alloc_contrasts=[];teardown=[]
 for arm,image,reverse in ARMS:
  f=raw/arm;s=json.loads(gzip.decompress((f/'summary.json.gz').read_bytes()));assert int(gzip.decompress((f/'controller.rc.gz').read_bytes()))==s['errors']==s['bpf_loads']==s['task_selections']==0 and bool(s['reverse'])==reverse and s['clock']=='CLOCK_MONOTONIC'
  for k in ['clock-before','clock-after']:assert gzip.decompress((f/(k+'.gz')).read_bytes()).strip()==b'tsc'
  cmd=json.loads(gzip.decompress((raw/(arm+'-command.json.gz')).read_bytes()));assert cmd['image_sha256']==IMAGES[image]
  attempts.append(dict(arm=arm,image=image,pid=s['pid'],rc=0,image_sha256=cmd['image_sha256'],clock='CLOCK_MONOTONIC',actual_clock_before='tsc',actual_clock_after='tsc',version=gzip.decompress((f/'version.gz').read_bytes()).decode().strip()))
  cs=[dict(arm=arm,**r)for r in read(f/'checks.csv.gz')];assert all(r['passed']=='1'for r in cs);checks.extend(cs)
  qs=[dict(arm=arm,image=image,**r)for r in read(f/'queries.csv.gz')];assert len(qs)==496
  for r in qs:assert r['bad_results']==r['first_errno']==r['cpu_before']==r['cpu_after']=='0'and int(r['end_ns'])>int(r['begin_ns'])and int(r['end_ns'])-int(r['begin_ns'])==int(r['total_ns'])
  queries.extend(qs);groups=defaultdict(list)
  for r in qs:groups[r['case'],r['batch_size']].append(r)
  assert len(groups)==16 and all(len(rs)==31 for rs in groups.values())
  for (case,batch),rs in groups.items():query_windows.append(dict(arm=arm,image=image,case=case,syscall=rs[0]['syscall'],policy=rs[0]['policy'],expected=rs[0]['expected'],batch_size=batch,**dist([int(r['total_ns'])/int(batch)for r in rs]),scope='Elapsed libc syscall/result-check loop divided by batch size; clock brackets included'))
  aa=[dict(arm=arm,image=image,**r)for r in read(f/'allocations.csv.gz')];assert len(aa)==186
  for r in aa:
   assert r['errno']==r['content_errors']==r['unmap_rc']==r['cpu_before']==r['cpu_after']=='0'and r['remaining_maps']==r['maps_before']and r['result']==r['expected_hint']==r['argument']and int(r['maps_before'])>0
   assert int(r['end_ns'])>int(r['begin_ns'])and int(r['end_ns'])-int(r['begin_ns'])==int(r['operation_ns'])
  allocations.extend(aa)
  cc=read(f/'clock.csv.gz');assert len(cc)==1 and cc[0]['libc_monotonic']=='1'and int(cc[0]['libc_second_ns'])>int(cc[0]['libc_first_ns'])
  clocks.append(dict(arm=arm,image=image,**cc[0],**dist([int(r['clock_bracket_ns'])for r in qs+aa]),scope='Checked libc clock; direct syscall availability diagnosed separately; empty bracket not subtracted'))
  teardown.append(dict(arm=arm,**dist([int(r['teardown_ns'])for r in aa]),scope='Separately measured successful munmap; outside policy-plus-mmap timer'))
 for policy in ['0','1']:
  for case in ['0','1','2']:
   by={arm:[r for r in allocations if r['arm']==arm and r['policy']==policy and r['case']==case]for arm,_,_ in ARMS};common=set.intersection(*[{tuple(r[k]for k in KEY)for r in rs}for rs in by.values()])
   for arm,rs in by.items():
    selected=[r for r in rs if tuple(r[k]for k in KEY)in common]
    for r in rs:r['matched_input']=tuple(r[k]for k in KEY)in common
    for key in sorted({tuple(r[k]for k in KEY)for r in rs}):matches.append(dict(arm=arm,policy=policy,case=case,**dict(zip(KEY,key)),common_to_all_four_boots=key in common,samples=sum(tuple(r[k]for k in KEY)==key for r in rs)))
    if selected:alloc_windows.append(dict(arm=arm,image=selected[0]['image'],policy=policy,case=case,length=selected[0]['length'],**dist([int(r['operation_ns'])for r in selected]),scope='Native policy calculation plus successful mmap; matched recorded key across all four boots'))
 for direction in ['forward','reverse']:
  for case in ['0','1','2','3']:
   for batch in ['1','16','256','4096']:
    a=next(r for r in query_windows if r['arm']=='original-'+direction and r['case']==case and r['batch_size']==batch);b=next(r for r in query_windows if r['arm']=='task-'+direction and r['case']==case and r['batch_size']==batch)
    assert all(a[k]==b[k]for k in ['syscall','policy','expected','batch_size'])
    query_contrasts.append(dict(direction=direction,case=case,syscall=a['syscall'],policy=a['policy'],batch_size=batch,original_median_ns=a['median_ns'],task_median_ns=b['median_ns'],task_minus_original_ns=b['median_ns']-a['median_ns'],task_over_original=b['median_ns']/a['median_ns'],scope='Different frozen kernels/boots; native code only; descriptive comparison, not isolated table-load price'))
  for policy in ['0','1']:
   for case in ['0','1','2']:
    a=next((r for r in alloc_windows if r['arm']=='original-'+direction and r['policy']==policy and r['case']==case),None);b=next((r for r in alloc_windows if r['arm']=='task-'+direction and r['policy']==policy and r['case']==case),None)
    if a and b:alloc_contrasts.append(dict(direction=direction,policy=policy,case=case,length=a['length'],original_median_ns=a['median_ns'],task_median_ns=b['median_ns'],task_minus_original_ns=b['median_ns']-a['median_ns'],task_over_original=b['median_ns']/a['median_ns'],scope='Same recorded mapping input key; different frozen kernels/boots; native code only'))
 large=[r for r in query_contrasts if r['batch_size']=='4096'];small=[r for r in query_contrasts if r['batch_size']=='1']
 counts=dict(kvm_boots=4,bpf_loads=0,task_selections=0,compiled_functions_executed=0,query_windows=len(queries),query_syscalls=sum(int(r['batch_size'])for r in queries),successful_mappings=len(allocations),matched_mappings=sum(r['matched_input']for r in allocations),unmatched_mappings=sum(not r['matched_input']for r in allocations),checks=len(checks),failed_checks=0,new_whole_image_credit=0)
 control_note='Host timing-mutation controls are unrun for this replay.'
 if(raw/'extractor-controls.json.gz').exists():
  controls=json.loads(gzip.decompress((raw/'extractor-controls.json.gz').read_bytes()));assert len(controls)==2 and all(r['rejected']for r in controls);write(out/'extractor-controls.csv',controls)
  control_note='Two host-only mutations of real CSV timing rows (zero duration and backward clock) are both rejected. [Controls](extractor-controls.csv) are extractor diagnostics, not extra KVM executions.'
 for name,rs in [('queries',queries),('allocations',allocations),('checks',checks),('attempts',attempts),('clock-controls',clocks),('query-windows',query_windows),('query-contrasts',query_contrasts),('allocation-windows',alloc_windows),('allocation-contrasts',alloc_contrasts),('matched-inputs',matches),('teardown',teardown),('counts',[dict(metric=k,value=v)for k,v in counts.items()])]:write(out/(name+'.csv'),rs)
 table='\n'.join('| '+' | '.join(f'{r[k]:.3f}'if k in ['original_median_ns','task_median_ns','task_minus_original_ns']else str(r[k])for k in ['direction','case','policy','original_median_ns','task_median_ns','task_minus_original_ns'])+' |'for r in large)
 alloc_table='\n'.join('| '+' | '.join(str(r[k])for k in ['direction','policy','length','original_median_ns','task_median_ns','task_minus_original_ns'])+' |'for r in alloc_contrasts)
 low=min(r['task_minus_original_ns']for r in large);high=max(r['task_minus_original_ns']for r in large);single_low=min(r['task_minus_original_ns']for r in small);single_high=max(r['task_minus_original_ns']for r in small)
 (out/'analysis.md').write_text(f'''# PoC8: native-path cost before and after task-entry support

Four real KVM boots execute only native Linux code: preceding original / task-entry / task-entry / preceding original, with case/batch/policy order reversed in the last two. The same static C++ controller and native policy object run on both retained images; no BPF object, observer, component version or task-view selection is loaded. This is the negative control missing from the [matched native/compiled task-entry study](../task-placement/analysis.md), where both forms already contained the new framework. It measures the native-path distributions on two actual retained kernels, not an isolated price for the table-pointer load or indirect call.

**Ordinary native calls:** each boot measures31 windows at each of1/16/256/4096 calls for four identical scheduler-priority query inputs: case0 max/SCHED_RR99,case1 min/SCHED_RR1,case2 max/SCHED_OTHER0,case3 min/SCHED_OTHER0. Expected values are consumed and checked inside the timed loop; only its final error check is outside. All repeated calls use libc's actual syscall entry. The table below divides the complete4096-call window by4096, including the shared clock bracket and result-check loop. [Every raw window](queries.csv), [all batch sizes/distributions](query-windows.csv).

| Direction | Case | Policy | Original median ns/call | Task-entry median ns/call | Signed delta ns/call |
|---|---:|---:|---:|---:|---:|
{table}

The large-batch signed deltas span{low:.3f}..{high:.3f}ns/call;single-call-window deltas span{single_low}..{single_high}ns. Table rounding is display only; the CSV retains exact division, not a claim of sub-nanosecond measurement accuracy. [All signed query comparisons](query-contrasts.csv) retain order and batch sensitivity. These are observed elapsed-loop differences, not exact kernel-function prices or proof that equal rounded medians mean zero overhead. Larger batches amortize the clock reader but can include more interruptions; their maxima remain separately visible. No clock or sham timing is subtracted, no best batch is selected, and no stationary-noise model or confidence interval is inferred from31 windows.

**Successful allocation:** the same two native scalar hint policies used by RT are computed inside the same monotonic bracket as each native mmap call. Backing pages are populated beforehand, and exact hint/length/prot/flags/offset/fd/map-limit/pre-call-VMA keys match across all four boots for{counts['matched_mappings']} calls;{counts['unmatched_mappings']} unmatched calls remain explicit. Every map succeeds at the exact adjusted address, backing bytes are checked/changed/restored outside the operation timer, then successful munmap is separately timed. Sizes are12,288/28,672/2,093,056 bytes. [Full allocation rows](allocations.csv), [matching keys](matched-inputs.csv), [teardown](teardown.csv).

| Direction | Policy | Length | Original median ns | Task-entry median ns | Signed delta ns |
|---|---:|---:|---:|---:|---:|
{alloc_table}

All primary intervals use checked `clock_gettime(CLOCK_MONOTONIC)` with actual TSC readbacks;return errors terminate the controller and extraction rejects nonpositive/backward primary intervals. The separate direct clock syscall diagnosis is in [clock controls](clock-controls.csv). RT's earlier same-mm fixture logged zero intervals; here every direct CLOCK_MONOTONIC syscall returns success. This does not test that fixture's different RAW clock/raw-worker path or establish its failure cause. Clock ID, call interface and actual result remain distinct, and zero timers are never accepted. Empty brackets and their tails remain without subtraction. CPU affinity and both endpoints are guest CPU0; host placement/frequency, scheduling and kernel state remain uncontrolled. {control_note}

The kernels differ as frozen bundles. The preceding aa83 image has Linux's earlier syscall dispatcher; task-entry4ef3 uses its table-pointer/indexed indirect-call path even for native targets. Both are retained L1 Linux7.1.8 builds, not unmodified upstream-stock kernels, and both share the inherited verifier extensions/2048 versus upstream256 subprogram ceiling (no verification is requested here). Other relink/layout/state changes in those bundles and cross-boot variation prevent attributing every signed difference to one instruction. [Exact image identities and versions](attempts.csv). This native-only control cannot price compiled bodies, demonstrate process selection, or add an agent policy benefit. The earlier task-entry and [horizon-aware agent](../horizon/analysis.md) evidence retains those separate scopes.

All{counts['checks']} checks pass across{counts['query_syscalls']} real query syscalls and{counts['successful_mappings']} successful mappings. All mapping counts restore, with preserved backing contents. There are zero BPF loads, task selections, compiled executions or new whole-image names. No kernel, JIT, verifier, budget, policy compiler or KOperation changes. [Counts](counts.csv), [checks](checks.csv). Current whole-image census/RT list publication and the twelve-hour coverage cadence continue independently.

Raw:`{raw.relative_to(ROOT)}/`;compressed controller/source/native policy, exact build commands, real QEMU image commands/serial, actual return/clock diagnostics and every timing/check row. Four CPUs/2GiB in every boot. No canonical IR/BTF/image copies. Reproduce with`run.py --prepare`,then the four labels/images and reversal flags in the frozen plan,then`report.py --raw RAW --out OUT`.
''')
 questions=[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in [('coverage','Native-only baseline; no compiled-name credit','counts.csv','Separate census continues'),('overhead','Native distributions on preceding/task-entry kernels; query batch controls and successful matched allocations','query-contrasts.csv;allocation-contrasts.csv','Different frozen bundles/boots; no isolated framework instruction price'),('switching','No BPF/task selection; prior task-entry request measurements remain separate','../task-placement/selections.csv','No new publication or pause observation'),('safety','Exact query outputs, successful addresses, backing contents and complete unmap','checks.csv;allocations.csv','Finite original-native workload, not a verifier proof'),('usefulness','Negative control for inherited native-path cost; existing agent objective remains separate','../horizon/paid-calibration.csv','No new policy/application benefit')]]
 write(out/'research-questions.csv',questions)
 receipt=raw/'retirement.json.gz'
 if receipt.exists():
  retirement=json.loads(gzip.decompress(receipt.read_bytes()));assert retirement['result_commit']=='6c1c28696'and retirement['archives_compared']>0
  write(out/'retirements.csv',retirement['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter result commit`6c1c28696` was pushed, the owned native-entry build and older horizon raw directory were retired. Prepared/guest archive members were byte-compared against the owned build;older analysis and CSVs matched origin/main before removal. [Retirements](retirements.csv) record regular-file allocation, not exclusive filesystem savings. The latest task-placement/native-entry compressed raw runs, required frozen agent inputs, borrowed images/SDK and active census remain.\n')
 return counts
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()

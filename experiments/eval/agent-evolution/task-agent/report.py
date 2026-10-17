#!/usr/bin/env python3
"""Measured keeps and rollbacks with an explicit stronger native-client control."""
from pathlib import Path
from collections import defaultdict
import argparse,csv,gzip,io,json,statistics
ROOT=Path(__file__).resolve().parents[4]
ARMS=[('native-profile-fixed',True,False),('forward-fixed',False,False),('reverse-fixed',False,True)]
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(p,rs):
 with p.open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rs for k in r)),lineterminator='\n');w.writeheader();w.writerows(rs)
 assert p.stat().st_size<=1000000,p
def dist(v):return dict(samples=len(v),minimum_ns=min(v),median_ns=statistics.median(v),maximum_ns=max(v))
def extract(raw,out):
 out.mkdir(parents=True,exist_ok=True);samples=[];checks=[];admissions=[];requests=[];decisions=[];releases=[];attempts=[];models=[];evaluations=[];training=[];exports=[]
 proposal=json.loads(gzip.decompress((raw/'proposal.json.gz').read_bytes()));assert not proposal['source_modified']and not proposal['automated_policy_search']
 obligations=json.loads(gzip.decompress((raw/'obligations.json.gz').read_bytes()));assert obligations['accepted']and obligations['argument']==0 and obligations['root']=='__x64_sys_mmap'
 for arm,native,reverse in ARMS:
  f=raw/arm;s=json.loads(gzip.decompress((f/'summary.json.gz').read_bytes()));assert int(gzip.decompress((f/'controller.rc.gz').read_bytes()))==s['errors']==0 and bool(s['native_only'])==native and bool(s['reverse'])==reverse and s['clock']=='CLOCK_MONOTONIC'and s['selected_pid']!=s['control_pid']
  for k in ['clock-before','clock-after']:assert gzip.decompress((f/(k+'.gz')).read_bytes()).strip()==b'tsc'
  cmd=json.loads(gzip.decompress((raw/(arm+'-command.json.gz')).read_bytes()));assert cmd['image_sha256']=='4ef3acb80f7487bdcdb7d29b26ae2fd1288bae04d8332f98b935861ff806ba0c'
  attempts.append(dict(arm=arm,rc=0,native_profile=native,reverse=reverse,selected_pid=s['selected_pid'],control_pid=s['control_pid'],clock='CLOCK_MONOTONIC',actual_clock_before='tsc',actual_clock_after='tsc',image_sha256=cmd['image_sha256'],version=gzip.decompress((f/'version.gz').read_bytes()).decode().strip()))
  cs=[dict(arm=arm,**r)for r in read(f/'checks.csv.gz')];assert all(r['passed']=='1'for r in cs);checks.extend(cs)
  data=read(f/'samples.csv.gz');assert len(data)==(20 if native else 138)
  for r in data:
   assert r['completed']==r['units']and r['errors']=='0'and r['maps_before']==r['maps_after']and int(r['maps_before'])>0 and int(r['duration_ns'])>0
   assert int(r['pid'])==s['selected_pid'if r['actor']=='0'else'control_pid']
   retry=int(r['units'])if r['client']=='L'and r['version']!='1'else 0
   assert int(r['retries'])==retry and int(r['mmap_calls'])==int(r['munmap_calls'])==int(r['units'])+retry
   if r['actor']=='1':assert r['version']=='-1'
  samples.extend(dict(arm=arm,**r)for r in data)
  aa=[dict(arm=arm,**r)for r in read(f/'admission.csv.gz')];assert len(aa)==(0 if native else 6)and all(r['load_rc']=='0'and int(r['view_fd'])>0 for r in aa);admissions.extend(aa)
  rr=[dict(arm=arm,**r)for r in read(f/'requests.csv.gz')];assert all(r['rc']=='0'and int(r['end_ns'])-int(r['begin_ns'])==int(r['wall_ns'])for r in rr);requests.extend(rr)
  rel=[dict(arm=arm,**r)for r in read(f/'releases.csv.gz')];assert len(rel)==(0 if native else 6)and all(r['released']=='1'for r in rel);releases.extend(rel)
  ds=read(f/'decisions.csv.gz');assert len(ds)==(0 if native else 6);decisions.extend(dict(arm=arm,**r)for r in ds)
  if native:continue
  assert len({r['target']for r in aa})==6 and {r['program_id']for r in aa}=={r['program_id']for r in rel}
  for copy in ['0','1','2']:
   group=[r for r in data if r['copy']==copy];train=[r for r in group if r['phase']=='training'];assert len(train)==40
   def selection(actor,version,client):
    selected=[r for r in train if r['actor']==actor and r['version']==version and r['client']==client];assert len(selected)==5;return selected
   base=selection('0','0','L');proposed=selection('0','1','L');strong=[r for r in train if r['actor']=='1'and r['client']=='N'and r['trial']in ['0','1','2','3','4']]
   # The controller's stronger-reference sample uses only original-version
   # training windows; join its immediately following control rows explicitly.
   original_control=[]
   for i,r in enumerate(group):
    if r['phase']=='training'and r['actor']=='0'and r['version']=='0'and r['client']=='N':
     c=group[i+1];assert c['actor']=='1'and c['phase']=='training'and c['client']=='N'and c['trial']==r['trial'];original_control.append(c)
   assert len(original_control)==5;strong=original_control
   baseline=statistics.median(int(r['duration_ns'])for r in base);candidate=statistics.median(int(r['duration_ns'])for r in proposed);native_reference=statistics.median(int(r['duration_ns'])for r in strong)
   selected_training=sum(int(r['duration_ns'])for r in train if r['actor']=='0');control_training=sum(int(r['duration_ns'])for r in train if r['actor']=='1')
   training.append(dict(arm=arm,copy=copy,selected_training_ns=selected_training,unselected_control_training_ns=control_training,scope='All measured training work retained; preloading/composition/publication and host/KVM startup excluded'))
   assert len({r['maps_before']for r in base+proposed})==1
   for d in [r for r in ds if r['copy']==copy]:
    optimized=d['objective']=='optimized-native-client';ref=strong if optimized else base;reference=native_reference if optimized else baseline
    base_calls={int(r['mmap_calls'])/int(r['units'])for r in ref};new_calls={int(r['mmap_calls'])/int(r['units'])for r in proposed};assert len(base_calls)==len(new_calls)==1;bc=base_calls.pop();pc=new_calls.pop();faster=candidate*100<reference*95;fewer=pc<bc;keep=faster and fewer
    assert int(d['baseline_median_ns'])==reference and int(d['proposal_median_ns'])==candidate and float(d['baseline_mmap_per_unit'])==bc and float(d['proposal_mmap_per_unit'])==pc and int(d['keep'])==keep and int(d['timing_improves'])==faster and int(d['fewer_mmap_calls'])==fewer and int(d['training_selected_ns'])==selected_training and int(d['training_control_ns'])==control_training
    models.append(dict(arm=arm,copy=copy,objective=d['objective'],keep=keep,baseline_median_ns=reference,proposal_median_ns=candidate,proposal_over_baseline=candidate/reference,baseline_mmap_per_unit=bc,proposal_mmap_per_unit=pc,at_least_5_percent_faster=faster,fewer_mmap_calls=fewer,scope='Five 2048-unit training windows; bounded strict objective, no model-generated policy search'))
    final=[r for r in group if r['phase']in ['kept-evaluation','rollback-evaluation']and r['client']==('N'if optimized else'L')];assert len(final)==2
    selected,control=final;assert selected['actor']=='0'and control['actor']=='1'and int(selected['version'])==(1 if keep else 0)
    evaluations.append(dict(arm=arm,copy=copy,objective=d['objective'],keep=keep,client=selected['client'],units=selected['units'],selected_version=selected['version'],selected_ns=selected['duration_ns'],native_control_ns=control['duration_ns'],selected_mmap_calls=selected['mmap_calls'],native_control_mmap_calls=control['mmap_calls'],selected_retries=selected['retries'],native_control_retries=control['retries'],selected_over_control=int(selected['duration_ns'])/int(control['duration_ns']),scope='Sequential different held processes; same logical request; native control is not a clean timing subtraction'))
   probe=[r for r in group if r['phase']=='rollback-legacy-probe'];assert len(probe)==2 and all(int(r['retries'])==int(r['units'])==64 for r in probe)
   for version in range(2):
    e=next(r for r in read(f/f'copy{copy}-version{version}.exports.csv.gz')if r['function']=='__x64_sys_mmap');exports.append(dict(arm=arm,copy=copy,version=version,**e))
 summaries=[]
 for arm in ['forward-fixed','reverse-fixed']:
  for objective in ['unchanged-legacy-client','optimized-native-client']:
   rs=[r for r in models if r['arm']==arm and r['objective']==objective];summaries.append(dict(arm=arm,objective=objective,copies=3,kept=sum(r['keep']for r in rs),minimum_proposal_over_baseline=min(r['proposal_over_baseline']for r in rs),median_proposal_over_baseline=statistics.median(r['proposal_over_baseline']for r in rs),maximum_proposal_over_baseline=max(r['proposal_over_baseline']for r in rs),baseline_mmap_per_unit=rs[0]['baseline_mmap_per_unit'],proposal_mmap_per_unit=rs[0]['proposal_mmap_per_unit']))
 latency=[]
 for phase in sorted({r['phase']for r in requests}):latency.append(dict(phase=phase,**dist([int(r['wall_ns'])for r in requests if r['phase']==phase]),scope='Synchronous task-selection API latency; outside workload timer; not machine pause'))
 all_attempts=[]
 for arm in ['native-profile','forward','fault-detail','fault-mapping']+[r[0]for r in ARMS]:
  f=raw/arm
  if not f.exists():continue
  rc=int(gzip.decompress((f/'controller.rc.gz').read_bytes()));all_attempts.append(dict(arm=arm,controller_rc=rc,primary=arm in {r[0]for r in ARMS},scope='Earlier successful native profile and SIGBUS diagnostics, when present, are excluded from primary results'))
 kept_evaluations=[r for r in evaluations if r['keep']];slower=[r for r in kept_evaluations if r['selected_over_control']>1]
 counts=dict(kvm_boots=3,total_attempted_kvm_boots=len(all_attempts),diagnostic_boots=sum(not r['primary']for r in all_attempts),profile_boots=1,compiled_boots=2,body_loads=len(admissions),sample_rows=len(samples),alignment_allocation_units=sum(int(r['completed'])for r in samples),mmap_calls=sum(int(r['mmap_calls'])for r in samples),munmap_calls=sum(int(r['munmap_calls'])for r in samples),checks=len(checks),failed_checks=0,decisions=len(decisions),kept=sum(r['keep']=='1'for r in decisions),kept_long_windows_slower_than_native_control=len(slower),released_graphs=len(releases),new_whole_image_credit=0)
 for name,rs in [('samples',samples),('checks',checks),('admissions',admissions),('requests',requests),('decisions',decisions),('releases',releases),('attempts',attempts),('all-attempts',all_attempts),('models',models),('evaluations',evaluations),('training-cost',training),('exports',exports),('summary',summaries),('selection-latency',latency),('counts',[dict(metric=k,value=v)for k,v in counts.items()])]:write(out/(name+'.csv'),rs)
 table='\n'.join('| '+' | '.join(f'{r[k]:.3f}'if k in ['minimum_proposal_over_baseline','median_proposal_over_baseline','maximum_proposal_over_baseline']else str(r[k])for k in ['arm','objective','kept','minimum_proposal_over_baseline','median_proposal_over_baseline','maximum_proposal_over_baseline','baseline_mmap_per_unit','proposal_mmap_per_unit'])+' |'for r in summaries)
 long_low=min(r['selected_over_control']for r in kept_evaluations)if kept_evaluations else'no keep';long_high=max(r['selected_over_control']for r in kept_evaluations)if kept_evaluations else'no keep'
 historical='The preceding successful native profile and three failed compiled diagnostics remain in [all attempts](all-attempts.csv), excluded from primary timing/keep counts. Their userspace SIGBUS came from a narrow variadic mmap offset, proven by the actual huge file offset and native machine stores. The typed caller fixes it without changing BPF objects. [ABI diagnosis/CSV](abi-width-analysis.md) preserves failures and byte-identical BPF readback;successful admission is separate from those failed executions.'if counts['diagnostic_boots']else'This replay contains only the three final primary boots. The earlier [ABI diagnosis](abi-width-analysis.md) remains historical evidence, not an invented new diagnostic execution.'
 (out/'analysis.md').write_text(f'''# A no-hook agent loop through native per-task entries

Three final real KVM boots move the evaluation's bounded agent loop onto RT's actual [per-task entry mechanism](../../../rt-live/task-views-analysis.md). The target is ordinary `__x64_sys_mmap`, not an opt-in policy hook. A native profile runs first: an unchanged client with unaligned hints must map/unmap/retry before getting its required32KiB-aligned28KiB shared buffer; a stronger native client aligns its hint before the first call. The profile records every legacy allocation retrying and every prealigned allocation succeeding without retry. Only then the controller pipeline compiles the proposed pure size-aligned hint transform into the retained, original unmodified-source mmap IR using the existing generic [scalar composition checker](../../../../tools/componentizer/component_link/call_argument_policy.cpp). Linux source/IR is read in place, not copied or rewritten by a text generator. Fresh LLVM18 BPF original/proposal objects are emitted; the added policy preserves original signature/instructions, alters only the scalar hint argument and leaves native allocation validation, locks, ownership and permission checks in place.

The agent is deliberately bounded: it chooses an existing pure scalar policy template from actual native-profile counters, not a new LLM policy search. The proposal and native clients are recorded before compiled training; objectives require **at least5% lower median training time, fewer actual mmap calls and no errors/extra retained VMAs**. Five2048-unit windows per client/version/copy establish the medians and observed call counts. Three independent copies of each real body remain resident in both compiled boots. Original/proposal order reverses by copy and across boots. The unchanged client body/request remains fixed through its original/candidate comparison. [Models recomputed from actual rows](models.csv), [all decisions](decisions.csv), [training costs](training-cost.csv), [real admissions/exports](admissions.csv).

| Boot | Objective/reference | Kept /3 | Min proposal/reference | Median | Max | Reference mmap/unit | Proposal mmap/unit |
|---|---|---:|---:|---:|---:|---:|---:|
{table}

Every data-buffer result is aligned at the exact required address with preserved backing contents. The legacy client obtains a reduced retry/call count without changing its userspace binary. The stronger native client already needs one mmap: that objective can reject the proposal even if a noisy timing happens to look favorable, since it has no lower call count. This control prevents promoting an avoidable userspace retry into a universal OS advantage. It does not establish a benefit over all native client implementations, the full allocator or a production application. [All timing/counter rows](samples.csv), [summary](summary.csv).

The kept long selected/native-control workload ratios span{long_low}..{long_high};{len(slower)} of{len(kept_evaluations)} kept long windows are slower than their sequential native control despite the favorable training decision. Those adverse windows remain in [final evaluations](evaluations.csv). The holdout uses different processes rather than bracketing the same selected process with original-code windows,so it neither establishes a causal regression nor validates a general profitable forecast. The current loop records this loss;it does not demonstrate an automatic post-holdout timing rollback. Actual call-count reduction and the strict stronger-native rejection remain distinct findings.

**Actual keep/rollback:** after each decision the same selected process publishes the chosen verified view, then executes262144 more allocation units. The held unselected process runs the same client while the selected view remains active, always through native code. Legacy selected proposal behavior needs one mmap/unit while native legacy behavior needs two; actual return-address/retry differences establish scoped routing without probes. Under the optimized-client objective the original compiled view is restored. A final64-unit raw-hint probe on that same process confirms original retry behavior again. Both PIDs stay alive until native selection is restored;all12 graph instances disappear after their view/task owners release. [Final evaluations](evaluations.csv), [selections](requests.csv), [release observations](releases.csv). Selection occurs at the existing native bpf boundary; the component has no added current-task helper, TGID load/branch or per-call version service. Existing native entry dispatch still has its table-pointer load/indirect call, whose isolated price is not proved zero.

Workload timing uses checked `CLOCK_MONOTONIC` for complete client loops (policy/retry computation, mmap, byte checks and munmap);selection API wall times remain [separate](selection-latency.csv). This is workload usefulness, not an isolated ordinary mmap or binding price;[matched per-call controls](../task-placement/analysis.md) and [native-path controls](../native-entry-cost/analysis.md) retain those distinct scopes. Training cost is retained for both processes and is not hidden in the reported steady ratio. Source composition, real verification/preload, native profiling, host/KVM startup and evaluation transport are also excluded from that ratio;the result is not complete cold-start agent profit. The [earlier horizon study](../horizon/analysis.md) separately charges calibration/publication for its different policy. Sequential native controls share the host but use a different mm;they are behavioral references, not a clean causal timing subtraction or confidence interval. Every copy,loss and stronger-native comparison stays visible.

All{counts['checks']} checks pass over{counts['alignment_allocation_units']} aligned allocation units, with{counts['mmap_calls']} actual mmap calls and the same number of munmaps. Both compiled guests admit all six fresh real bodies. There are{counts['kept']}/{counts['decisions']} keep decisions;graph release is12/12. No placeholder body, new kernel/JIT/verifier, budget, KOperation or per-function native override. The scalar proposal has no new pointer/state/callback access;Linux's existing native mmap boundary remains the stateful owner. Separate processes share one backing file but have distinct mm/VMA trees;general mixed-mm invariants, asynchronous version propagation and state/layout migration remain open. This is one additional function-level no-hook loop, not another complete module. Zero new whole-image names;the census/RT list continues independently on its twelve-hour refresh cadence. [Counts](counts.csv), [checks](checks.csv), [five research questions](research-questions.csv).

{historical}

Raw:`{raw.relative_to(ROOT)}/`;native-profile receipt, proposal, checked composition obligations, exact build commands, frozen derived objects/controller/source, actual QEMU commands/serial and complete samples/verifier/JIT/selection exports. Image4ef3acb80f74, four CPUs/2GiB, actual TSC before/after, inherited2048 versus upstream256 subprogram ceiling and million-instruction limit unchanged. No canonical IR/BTF/image copies. `run.py --prepare`; run native-profile-fixed with`--native`; `--compose` consumes its actual counters; run forward-fixed/reverse-fixed compiled labels (latter`--reverse`); then`report.py --raw RAW --out OUT`. A new corrected replay omits the historical diagnostic attempts rather than inventing them.
''')
 questions=[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in [('coverage','Additional ordinary mmap function loop; zero new whole-image names','admissions.csv;exports.csv','Frozen task-entry image; no all-eBPF closure claim'),('overhead','Complete client workload and separate task-selection API intervals','models.csv;selection-latency.csv','Not isolated call price or complete cold-start agent profit'),('switching','Actual same-task verified-view keep/rollback; final legacy probe; every graph released','requests.csv;evaluations.csv;releases.csv','Syscall-root route; no arbitrary interior/asynchronous propagation'),('safety','Pure scalar effect checker plus actual verifier/type publication; all alignment/content/resource checks','checks.csv;admissions.csv','Original native owner semantics retained; no general mixed-state proof'),('usefulness','Legacy-client retry reduction; stronger prealigned native client retains a measured rejection objective','models.csv;decisions.csv;evaluations.csv','Bounded template-selection agent; no new LLM search or universal native advantage')]]
 write(out/'research-questions.csv',questions)
 receipt=raw/'retirement.json.gz'
 if receipt.exists():
  retirement=json.loads(gzip.decompress(receipt.read_bytes()));assert retirement['result_commit']=='435167490'and retirement['archives_compared']>0
  write(out/'retirements.csv',retirement['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter result commit`435167490` was pushed, the owned task-agent build and older task-placement raw directory were retired. Current prepared/source/guest archive members were byte-compared against the build;older analysis/CSV extracts matched origin/main before raw deletion. [Retirements](retirements.csv) record regular-file allocation,not exclusive filesystem savings. Initial failed binaries/source and mapping diagnostics remain compressed in this latest run. The latest native-entry/task-agent raw runs,required frozen inputs,borrowed images/SDK and active census remain;no canonical inputs were removed.\n')
 return counts
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()

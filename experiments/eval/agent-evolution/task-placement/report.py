#!/usr/bin/env python3
"""Same-input, successful native/compiled mmap policy costs; no noise subtraction."""
from pathlib import Path
from collections import defaultdict
import argparse,csv,gzip,io,json,statistics
ROOT=Path(__file__).resolve().parents[4]
FORMS=['native-policy-before','compiled-policy','native-prepared','native-policy-after']
KEY=['pid','page_size','raw_hint','expected_hint','length','prot','flags','offset','backing_fd','map_limit','total_maps_before']
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(p,rs):
 with p.open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rs for k in r)),lineterminator='\n');w.writeheader();w.writerows(rs)
 assert p.stat().st_size<=1000000,p
def dist(values):
 v=sorted(values);return dict(samples=len(v),minimum_ns=v[0],median_ns=statistics.median(v),p95_ns=v[min(len(v)-1,int(.95*len(v)))],maximum_ns=v[-1])
def extract(raw,out):
 out.mkdir(parents=True,exist_ok=True);windows=[];contrasts=[];admissions=[];selections=[];releases=[];attempts=[];exports=[];parts=[];clocks=[];lifecycle=[];all_samples=[];all_checks=[];matches=[]
 for arm in ['forward','reverse']:
  f=raw/arm;s=json.loads(gzip.decompress((f/'summary.json.gz').read_bytes()));assert int(gzip.decompress((f/'controller.rc.gz').read_bytes()))==s['errors']==0 and bool(s['reverse'])==(arm=='reverse') and s['clock']=='CLOCK_MONOTONIC'
  for key in ['clock-before','clock-after']:assert gzip.decompress((f/(key+'.gz')).read_bytes()).strip()==b'tsc'
  cmd=json.loads(gzip.decompress((raw/(arm+'-command.json.gz')).read_bytes()));assert cmd['image_sha256']=='4ef3acb80f7487bdcdb7d29b26ae2fd1288bae04d8332f98b935861ff806ba0c'
  attempts.append(dict(arm=arm,rc=0,pid=s['pid'],clock=s['clock'],actual_clock_before='tsc',actual_clock_after='tsc',image_sha256=cmd['image_sha256'],version=gzip.decompress((f/'version.gz').read_bytes()).decode().strip()))
  cs=[dict(arm=arm,**r)for r in read(f/'checks.csv.gz')];assert all(r['passed']=='1'for r in cs);all_checks.extend(cs);write(out/f'checks-{arm}.csv',cs)
  rows=read(f/'samples.csv.gz');assert len(rows)==2232;groups=defaultdict(list)
  for r in rows:
   assert r['errno']==r['content_errors']==r['unmap_rc']=='0'and r['remaining_maps']==r['total_maps_before']and r['cpu_before']==r['cpu_after']=='0'and int(r['pid'])==s['pid']and r['page_size']=='4096'
   assert r['result']==r['expected_hint']and int(r['expected_hint'])!=(int(r['raw_hint'])&~4095)
   assert int(r['compiled'])==int(r['form']=='compiled-policy')
   assert r['argument']==(r['raw_hint']if r['form']=='compiled-policy'else r['expected_hint'])
   groups[(r['copy'],r['policy'],r['case'],r['form'])].append(r)
  assert len(groups)==72 and all(len(rs)==31 for rs in groups.values())
  annotated=[]
  for copy in ['0','1','2']:
   for policy in ['0','1']:
    for case in ['0','1','2']:
     by={form:groups[copy,policy,case,form]for form in FORMS};common=set.intersection(*[{tuple(r[k]for k in KEY)for r in rs}for rs in by.values()]);assert len(common)==1
     matched={form:[r for r in rs if tuple(r[k]for k in KEY)in common]for form,rs in by.items()};assert all(len(rs)==31 for rs in matched.values())
     key=next(iter(common));matches.append(dict(arm=arm,copy=copy,policy=policy,case=case,**dict(zip(KEY,key)),matched_calls=sum(len(rs)for rs in matched.values()),unmatched_calls=0))
     medians={}
     for form,rs in matched.items():
      d=dist([int(r['ordinary_operation_ns'])for r in rs]);windows.append(dict(arm=arm,copy=copy,policy=policy,case=case,form=form,length=rs[0]['length'],**d));medians[form]=d['median_ns'];annotated.extend(dict(arm=arm,matched_input=True,**r)for r in rs)
     before,compiled,prepared,after=[medians[k]for k in FORMS];reference=(before+after)/2
     contrasts.append(dict(arm=arm,copy=copy,policy=policy,case=case,length=by[FORMS[0]][0]['length'],native_policy_before_median_ns=before,native_policy_after_median_ns=after,native_policy_bracket_reference_ns=reference,compiled_median_ns=compiled,native_prepared_median_ns=prepared,compiled_minus_native_policy_reference_ns=compiled-reference,compiled_over_native_policy_reference=compiled/reference,native_before_after_delta_ns=after-before,scope='Successful policy-plus-mmap operation; userspace native policy versus inlined compiled policy; not isolated function/dispatch price'))
  assert len(annotated)==2232;write(out/f'samples-{arm}.csv',annotated);all_samples.extend(annotated);parts.append(dict(arm=arm,samples=f'samples-{arm}.csv',sample_rows=len(annotated),checks=f'checks-{arm}.csv',check_rows=len(cs)))
  ls=[dict(arm=arm,**r)for r in read(f/'admission.csv.gz')];assert len(ls)==6 and all(r['load_rc']=='0'and int(r['view_fd'])>0 for r in ls);assert len({r['target']for r in ls})==6;admissions.extend(ls)
  ss=[dict(arm=arm,**r)for r in read(f/'selection.csv.gz')];assert len(ss)==24 and all(r['rc']=='0'and int(r['end_ns'])-int(r['begin_ns'])==int(r['wall_ns'])for r in ss);selections.extend(ss)
  rr=[dict(arm=arm,**r)for r in read(f/'released.csv.gz')];assert len(rr)==6 and all(r['released']=='1'for r in rr);releases.extend(rr)
  assert {r['program_id']for r in ls}=={r['program_id']for r in rr}
  for copy in range(3):
   for policy in range(2):
    e=next(r for r in read(f/f'copy{copy}-policy{policy}.exports.csv.gz')if r['function']=='__x64_sys_mmap');exports.append(dict(arm=arm,copy=copy,policy=policy,**e))
  clocks.append(dict(arm=arm,**dist([int(r['clock_bracket_ns'])for r in rows]),scope='Empty same-reader bracket retained without subtraction'))
  for form in FORMS:lifecycle.append(dict(arm=arm,form=form,**dist([int(r['teardown_ns'])for r in rows if r['form']==form]),scope='Separately timed successful munmap after measured mapping operation'))
 aggregates=[];signed=[]
 for arm in ['forward','reverse']:
  for policy in ['0','1']:
   for case in ['0','1','2']:
    rs=[r for r in contrasts if r['arm']==arm and r['policy']==policy and r['case']==case];signed.append(dict(arm=arm,policy=policy,case=case,length=rs[0]['length'],minimum_copy_delta_ns=min(r['compiled_minus_native_policy_reference_ns']for r in rs),maximum_copy_delta_ns=max(r['compiled_minus_native_policy_reference_ns']for r in rs),scope='All three signed resident-copy contrasts retained'))
   for form in ['native-policy','compiled-policy','native-prepared']:
    rs=[r for r in all_samples if r['arm']==arm and r['policy']==policy and (r['form']in ['native-policy-before','native-policy-after']if form=='native-policy'else r['form']==form)]
    aggregates.append(dict(arm=arm,policy=policy,form=form,**dist([int(r['ordinary_operation_ns'])for r in rs]),scope='Pooled three fixed lengths; per-case/per-copy cells remain in windows.csv'))
 costs=[dict(selection='compiled'if descriptor else'native',**dist([int(r['wall_ns'])for r in selections if (int(r['descriptor'])>=0)==descriptor]))for descriptor in [False,True]]
 counts=dict(kvm_boots=2,copies_per_policy=3,policies=2,loads=len(admissions),samples=len(all_samples),successful_mappings=len(all_samples),compiled_policy_mappings=sum(r['compiled']=='1'for r in all_samples),matched_input_strata=len(matches),unmatched_calls=0,checks=len(all_checks),failed_checks=0,selection_requests=len(selections),released_graphs=len(releases),new_whole_image_credit=0)
 for name,rs in [('parts',parts),('windows',windows),('contrasts',contrasts),('admissions',admissions),('selections',selections),('releases',releases),('attempts',attempts),('exports',exports),('input-matches',matches),('clock-controls',clocks),('teardown',lifecycle),('ordinary-cost',aggregates),('signed-copy-ranges',signed),('selection-latency',costs),('counts',[dict(metric=k,value=v)for k,v in counts.items()])]:write(out/(name+'.csv'),rs)
 table='\n'.join('| '+' | '.join(str(r[k])for k in ['arm','policy','form','samples','median_ns','p95_ns','maximum_ns'])+' |'for r in aggregates)
 low=min(r['compiled_minus_native_policy_reference_ns']for r in contrasts);high=max(r['compiled_minus_native_policy_reference_ns']for r in contrasts)
 (out/'analysis.md').write_text(f'''# PoC8: matched successful allocations through per-task entries

Two four-CPU/2GiB KVM boots measure RT's existing [page-rounded and size-segregated mmap policies](../../../rt-live/placement/analysis.md) through its actual per-task native entry API. The previous sample adjusted the native argument outside timing but timed the inlined compiled adjustment. This study places native policy computation inside the same `CLOCK_MONOTONIC` bracket as its successful mmap syscall. Compiled policy computation remains inside the actual compiled entry. A separately labeled native-prepared form keeps adjustment outside timing to expose that different scope. Every mapping succeeds at its exact expected adjusted address; all actual addresses differ from native Linux's unadjusted raw-hint floor. No opt-in allocation hook or direct test invocation calls the component.

One retained real object per policy is independently loaded and admitted three times, yielding six distinct JIT addresses resident before timing in each boot. One held caller uses native-policy-before / compiled-policy / native-prepared / native-policy-after phases. Policy order reverses by copy and across boots. Every phase has31 trials per fixed length (12,288/28,672/2,093,056bytes), the same raw hint and expected address, shared memfd/prot/flags/offset, map limit and pre-call VMA count. The backing pages are populated before all windows; field enumeration and expected-address calculation warm inputs outside every timer. This measures warmed successful mappings, not cold faults, full allocator behavior or arbitrary shared-object equivalence. [Matched strata](input-matches.csv), [all samples/checks](parts.csv), [all resident copies](exports.csv).

| Boot | Policy (0 rounded/1 segregated) | Form | Samples | Median ns | p95 ns | Maximum ns |
|---|---:|---|---:|---:|---:|---:|
{table}

The table pools the same three fixed sizes; [all per-size/per-copy windows](windows.csv) and signed native brackets remain authoritative. Compiled-minus-adjacent-native-policy median contrasts range{low}..{high}ns. [Signed copy ranges](signed-copy-ranges.csv), [every contrast](contrasts.csv). Native policy is a userspace function call, while the compiled adjustment is inlined and followed by the native checked allocation boundary. Thus this is equivalent policy-plus-mapping operation cost, not an isolated compiler, selector, boundary or framework price. Native-prepared's shorter work definition is retained but is not silently substituted for native-policy. Shared-host placement/frequency, chronology and independent JIT placement remain uncontrolled; no best copy, sham subtraction, stationary-noise model or confidence interval is used. Full maxima and empty clock brackets remain without assigning tails to publication or subtracting clock cost. [Clock controls](clock-controls.csv).

This guest already has RT's per-task dispatch table in both native and compiled phases. It does not compare adding that framework to an earlier Linux kernel. The native task table selects Linux's unchanged wrapper; the compiled phase selects the actual verified wrapper with its inlined policy and checked native `ksys_mmap_pgoff` call. No helper/TGID selector is added inside these component calls. Input pointers, native shared backing owner, mapping lifetime and permission validation remain Linux's existing responsibility; the scalar policy retains RT's recorded compatibility obligations. There is no new layout, verifier, JIT, budget, KOperation or boundary-semantic change.

The{counts['selection_requests']} successful task-selection API intervals are separately retained in [selection latency](selection-latency.csv) and [requests](selections.csv). Publication and cold load/export durations are separate in [admissions](admissions.csv); the latter include userspace libbpf/BTF and diagnostic export work, not only kernel verification. Successful munmap is outside the ordinary allocation timer and retained in [teardown](teardown.csv). These times are synchronous caller latencies, not whole-machine pauses. Every view and program lease releases afterward:12/12 graph IDs disappear. [Release observations](releases.csv).

All{counts['checks']} checks pass across{len(all_samples)} matched successful mappings, including{counts['compiled_policy_mappings']} compiled-policy mappings; bytes are read, changed and restored on the shared backing before unmap, and total process VMA counts return exactly. These finite successful-placement observations establish the scoped outcome, not a new agent benefit or arbitrary mixed-mm invariant proof. The earlier [horizon-aware no-hook agent](../horizon/analysis.md) supplies separate measured keep/skip usefulness evidence. This study contributes zero new whole-image function names;the current census and its twelve-hour cadence continue independently. [Five research questions](research-questions.csv).

Raw:`{raw.relative_to(ROOT)}/`;compressed frozen source/objects/controller, exact C++ build command, real QEMU image identity/commands, serial, verifier/JIT exports, selections and samples. Image4ef3acb80f74 is the retained task-entry kernel, not the9fee agent-loop or aa83 whole-image census kernel. Actual version and TSC before/after are in [attempts](attempts.csv); inherited2048 versus upstream256 subprogram cap and million-instruction budget are unchanged. The original component policies/objects are reused from RT's checked replay archive; no full-source recompilation/current-rule admission gain is claimed. No canonical IR/BTF/images copied. Reproduce with`run.py --prepare`, then forward/reverse labels (`--reverse` for the latter), then`report.py --raw RAW --out OUT`.
''')
 questions=[dict(question=q,result=r,evidence=e,limit=l)for q,r,e,l in [('coverage','One existing ordinary mmap entry; six resident graphs per guest; zero new names','admissions.csv;exports.csv','Frozen task-entry image; independent whole-image census'),('overhead','Matched successful native policy-plus-mmap and compiled policy-plus-mmap; separate prepared-native comparator','windows.csv;contrasts.csv','Common per-task substrate; no isolated framework price'),('switching','Actual per-task selection and final native restoration; every graph released','selections.csv;releases.csv','Synchronous caller latency; not machine pause'),('safety','Exact adjusted addresses and shared content; every mapping released; real BPF admission','parts.csv;admissions.csv','Finite shared backing; no arbitrary shared-mm proof'),('usefulness','Repairs mismatched scope in prior placement sample; earlier agent policy loop remains separate','contrasts.csv;../horizon/decisions.csv','No new application benefit or agent-generated proposal')]]
 write(out/'research-questions.csv',questions)
 receipt=raw/'retirement.json.gz'
 if receipt.exists():
  retirement=json.loads(gzip.decompress(receipt.read_bytes()));assert retirement['result_commit']=='c6897293f'and retirement['archives_compared']>0
  write(out/'retirements.csv',retirement['removed'])
  with(out/'analysis.md').open('a')as f:f.write('\nAfter result commit`c6897293f` was pushed, the owned task-placement build and the older call-cost-control raw directory were retired. Prepared/source/guest archive members were compared against the owned build;older analysis and CSVs matched origin/main before removal. [Retirements](retirements.csv) record regular-file allocation, not exclusive filesystem savings. The latest horizon/task-placement compressed raw runs, frozen agent foundation inputs, borrowed RT SDK/images and active census remain.\n')
 return counts
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve()),indent=2))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Retain measured spans, input strata, exclusions and unsuccessful switches."""
from pathlib import Path
from collections import defaultdict
import argparse,csv,gzip,io,json,statistics
ROOT=Path(__file__).resolve().parents[4]
def rows(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(p,data):
 with p.open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in data for k in r)),lineterminator='\n');w.writeheader();w.writerows(data)
 assert p.stat().st_size<=1000000
def quantile(v,q):return sorted(v)[min(len(v)-1,int(len(v)*q))]
def extract(raw,out):
 attempts=[];checks=[];loads=[];entries=[];work=[];exclusions=[];misses=[];spans=[];exports=[]
 primary=['plain-final','observed-detached']
 for arm in ['plain-corrected','observed','observed-detached','plain-final']:
  folder=raw/arm;rc=int(gzip.decompress((folder/'controller.rc.gz').read_bytes()));summary=json.loads(gzip.decompress((folder/'summary.json.gz').read_bytes()))
  assert rc==(10 if arm=='observed'else 0)
  for name in ['clock-before','clock-after']:assert gzip.decompress((folder/(name+'.gz')).read_bytes()).strip()==b'tsc'
  attempts.append(dict(arm=arm,primary=arm in primary,controller_rc=rc,errors=summary['errors'],role='native-probe coexistence refusal'if arm=='observed'else'primary'if arm in primary else'earlier unobserved diagnostic'))
  for name,dest in [('checks',checks),('loads',loads),('entry-bytes',entries)]:dest.extend(dict(arm=arm,**r)for r in rows(folder/(name+'.csv.gz')))
  actual=[r for r in checks if r['arm']==arm]
  if arm!='observed':assert summary['errors']==0 and all(r['passed']=='1'for r in actual)
  else:assert sum(r['passed']=='0'for r in actual)==12
  if arm in primary:
   for name,dest in [('workload',work),('exclusions',exclusions),('observer-misses',misses),('spans',spans)]:dest.extend(dict(arm=arm,**r)for r in rows(folder/(name+'.csv.gz')))
   for form in ['plain-compiled','routed-original']:
    for copy in range(3):
     root=next(r for r in rows(folder/(form+str(copy)+'.exports.csv.gz'))if r['function']=='is_mergeable_anon_vma');exports.append(dict(arm=arm,form=form,copy=copy,**root))
   assert len({r['address']for r in exports if r['arm']==arm})==6
 assert len(work)==130 and all(r['content_errors']=='0'and r['vmas']=='1'and r['pairs']=='2000'for r in work)
 assert all(r['load_rc']==r['watch_rc']=='0'for r in loads)
 assert all(r['matched']=='1'for r in entries if r['arm']!='observed')
 assert not [r for r in spans if r['arm']=='plain-final']
 strata=defaultdict(list);groups=defaultdict(list);totals={}
 for r in spans:
  key=(r['form'],int(r['copy']),int(r['window']),int(r['state']),int(r['cpu']));strata[key].append(int(r['duration_ns']));groups[r['form'],int(r['state'])].append(int(r['duration_ns']));totals[key]=int(r['total'])
 stratum_rows=[]
 for key,vs in sorted(strata.items()):
  form,copy,window,state,cpu=key;stratum_rows.append(dict(form=form,copy=copy,window=window,state=state,cpu=cpu,observed_calls=totals[key],retained_samples=len(vs),median_ns=statistics.median(vs),p95_ns=quantile(vs,.95),p99_ns=quantile(vs,.99),minimum_ns=min(vs),maximum_ns=max(vs)))
 distributions=[]
 for (form,state),vs in sorted(groups.items()):
  native=groups['native',state];distributions.append(dict(form=form,state=state,relation=state//4,merge_next=(state//2)%2,returned_true=state%2,retained_samples=len(vs),observed_calls=sum(v for k,v in totals.items()if k[0]==form and k[3]==state),retained_median_ns=statistics.median(vs),retained_p95_ns=quantile(vs,.95),retained_p99_ns=quantile(vs,.99),native_retained_median_ns=statistics.median(native),scope='unweighted retained reservoirs; input-state/CPU/window strata remain in strata.csv; probes and checked body/callee work included'))
 workload=[]
 for arm in primary:
  for form in ['native','plain-compiled','routed-original']:
   selected=[r for r in work if r['arm']==arm and r['form']==form];vs=[int(r['duration_ns'])/int(r['pairs'])for r in selected]
   workload.append(dict(arm=arm,form=form,windows=len(vs),pairs=sum(int(r['pairs'])for r in selected),median_ns_per_pair=statistics.median(vs),minimum_ns_per_pair=min(vs),maximum_ns_per_pair=max(vs),scope='whole syscall pair; serial guest/cohort and probe disturbance; no call-count division or subtraction'))
 counts=dict(primary_kvm_boots=2,earlier_kvm_diagnostics=2,earlier_unlaunched_staging_failures=1,source_functions=1,resident_body_copies_per_form=3,primary_windows=len(work),primary_protection_pairs=sum(int(r['pairs'])for r in work),primary_sentinel_comparisons=3*sum(int(r['pairs'])for r in work),primary_check_rows=sum(r['arm']in primary for r in checks),primary_failed_checks=0,primary_matching_entry_checks=sum(r['arm']in primary for r in entries),actual_body_loads=sum(r['arm']in primary for r in loads),sampled_calls=sum(totals.values()),retained_call_spans=len(spans),input_return_strata=len({r['state']for r in spans}),entry_lost=sum(int(r['entry_lost'])for r in exclusions),unpaired=sum(int(r['unpaired'])for r in exclusions),migrated=sum(int(r['migrated'])for r in exclusions),switched=sum(int(r['switched'])for r in exclusions),observer_recursion_misses=sum(int(r['recursion_misses'])for r in misses),new_whole_image_linked_credit=0,binding_or_router_price_isolated=False)
 out.mkdir(exist_ok=True,parents=True)
 for name,data in [('attempts',attempts),('checks',checks),('loads',loads),('entries',entries),('workload',work),('exclusions',exclusions),('observer-misses',misses),('exports',exports),('strata',stratum_rows),('distributions',distributions),('workload-costs',workload),('counts',[dict(metric=k,value=v)for k,v in counts.items()])]:write(out/(name+'.csv'),data)
 table=[]
 for r in distributions:table.append('| '+' | '.join(str(r[k])for k in ['form','state','observed_calls','retained_samples','retained_median_ns','retained_p95_ns','retained_p99_ns'])+' |')
 text=f'''# Real-entry call spans for one original predicate and its router

**One predicate, {counts['sampled_calls']:,} accepted call spans, {counts['retained_call_spans']:,} retained reservoir samples.** Native and compiled code execute ordinary `mprotect` calls at `mm/vma.c:is_mergeable_anon_vma`. Three compiled copies per form stay resident: the unmodified plain compiled body and the existing TGID router's original-code branch. The router compares against4294967295 while the held caller is PID1; the real proposed body remains present but is never selected. There is no placeholder body or claim about its changed behavior. All windows retain the original one-VMA behavior and17/29/43 bytes.

Observed retained-reservoir distributions (ns):

| Form | State | Accepted calls | Retained | p50 | p95 | p99 |
|---|---:|---:|---:|---:|---:|---:|
'''+ '\n'.join(table)+f'''

State encoding is anon relation×4 + merge_next×2 + returned_true; relation3 is shared non-NULL anon_vma. Input fields are read before the entry timestamp, warming the measured data. Spans include tracing return/entry, checked body/callee work and timer resolution. These are **not isolated binding or TGID-selector prices**; equal rounded medians do not establish zero overhead. The table describes unweighted retained reservoirs across CPU/window strata, not exact call-population quantiles. [Each stratum](strata.csv), [distributions](distributions.csv), [all exclusions](exclusions.csv), [recursion misses](observer-misses.csv). Raw compressed per-call samples remain available;64 samples per input-state/CPU/window cannot establish a precise p99 or confidence interval.

The two primary KVM boots use the same final controller: one without probes, one with removable probes. They pass all {counts['primary_check_rows']} checks across130 windows/260,000 protection pairs/780,000 sentinel comparisons and24 entry-byte checks. Six real bodies load and link in each boot, with native restoration and binding release between forms. Native windows interleave both form orders; all six compiled bodies stay loaded until teardown to retain copy variation. [Whole-pair disturbance controls](workload-costs.csv) retain separate guest/placement/workload effects and cannot be subtracted from individual call spans. No new whole-image name or general per-process capability is credited.

Earlier diagnostics are retained in [attempts](attempts.csv). The initial observer build used tools UAPI before native kernel UAPI, pulled libc's unavailable stubs-32.h and failed; guest staging then stopped on the missing object before KVM launched. Correct header ordering builds the same observer. An initial unobserved KVM passes. The first observed KVM admits all six body/probe pairs but refuses all six direct-entry switches at-EINVAL while the native fentry observer remains attached;no compiled timings are credited there. Detaching the native observer before publication and reattaching after native restoration makes all six switches succeed, without changing kernel, verifier, compiled objects or permissions. The failed controller/tools and raw receipts remain alongside the corrected ones.

Primary exclusions: entry_lost{counts['entry_lost']}, unpaired{counts['unpaired']}, migrated{counts['migrated']}, switched{counts['switched']}; observer recursion misses{counts['observer_recursion_misses']}. Interrupted/migrated spans are excluded, so this is not full interrupted-call tail latency. No source rewrite, verifier/JIT/kernel change, budget increase or new KOperation is used.

Raw:`{raw.relative_to(ROOT)}/`; actual command/serial/output exports, compiled/probe load logs, JIT exports and entry journals, failed build/staging and switch diagnostics, frozen source and prepared tools/derived inputs. Reproduce extracts with `report.py --raw {raw.relative_to(ROOT)} --out OUT`;restore prepared inputs into owned scratch and use `run.py --state STATE --label NEW_LABEL` with or without`--observed`. Borrowed9fee8d4a292c image, Linux7.1.8#6, four CPUs/2GiB, actual before/after TSC; million-instruction budget and inherited2048-versus-upstream256 subprogram cap unchanged. No canonical IR/BTF/image copy. Coverage refreshes remain twice daily;the whole-image census continues separately.
'''
 retired=raw/'retirement.json.gz'
 if retired.exists():
  r=json.loads(gzip.decompress(retired.read_bytes()))['retirement'];write(out/'retirement.csv',[r]);text+=f"\nAfter analysis/CSVs were pushed, {r['archived_members_byte_compared']} archived members were byte-compared before retiring `{r['path']}`: {r['regular_files']} files/{r['allocated_file_bytes']} allocated file bytes. [Retirement](retirement.csv). Extracts reproduce after deletion;allocated file bytes are not exclusive physical reclamation.\n"
 (out/'analysis.md').write_text(text);return counts
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve())))
if __name__=='__main__':main()

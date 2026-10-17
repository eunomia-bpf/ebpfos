#!/usr/bin/env python3
from pathlib import Path
from collections import defaultdict
import argparse,csv,gzip,io,json,statistics
ROOT=Path(__file__).resolve().parents[4]
def rows(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(p,data):
 with p.open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in data for k in r)),lineterminator='\n');w.writeheader();w.writerows(data)
 assert p.stat().st_size<=1000000
def summary(v):
 v=sorted(v);return dict(samples=len(v),minimum_ns=v[0],median_ns=statistics.median(v),p95_ns=v[min(len(v)-1,int(.95*len(v)))],maximum_ns=v[-1])
def extract(raw,out):
 data={k:[]for k in ['samples','checks','loads','requests','entry-bytes']};attempts=[];exports=[]
 for arm in ['native','compiled']:
  folder=raw/arm;rc=int(gzip.decompress((folder/'controller.rc.gz').read_bytes()));s=json.loads(gzip.decompress((folder/'summary.json.gz').read_bytes()));assert rc==s['errors']==0 and s['clock']=='CLOCK_MONOTONIC'
  for n in ['clock-before','clock-after']:assert gzip.decompress((folder/(n+'.gz')).read_bytes()).strip()==b'tsc'
  attempts.append(dict(arm=arm,controller_rc=rc,clock='CLOCK_MONOTONIC',actual_clock_before='tsc',actual_clock_after='tsc'))
  for name,dest in data.items():dest.extend(dict(arm=arm,**r)for r in rows(folder/(name+'.csv.gz')))
  if arm=='compiled':
   for copy in range(3):
    for form in ['original','proposed']:
     e=next(r for r in rows(folder/(f'copy{copy}-{form}.exports.csv.gz'))if r['function']=='is_mergeable_anon_vma');exports.append(dict(copy=copy,form=form,**e))
 assert len({r['address']for r in exports})==6
 samples=data['samples'];checks=data['checks'];requests=data['requests'];entries=data['entry-bytes'];loads=data['loads']
 assert len(samples)==680 and all(r['passed']=='1'for r in checks)and all(r['matched']=='1'for r in entries)
 assert all(r['original_rc']==r['proposed_rc']=='0'for r in loads)
 for r in samples:
  assert r['content_errors']==r['first_errno']==r['remaining_vmas']=='0'and r['requested_calls']==r['completed_calls']
  assert int(r['range_before'])==(3 if r['kind']=='fresh-call'else 1)
  expected=3 if r['arm']=='compiled'and r['actual_version']=='2'else 1
  assert int(r['range_after'])==expected
  expected_version=0 if r['arm']=='native'or r['form']=='native'else 1 if r['form']=='unchanged-compiled'else 2
  assert int(r['actual_version'])==expected_version
 for r in requests:assert r['rc']=='0'and int(r['wall_ns'])==int(r['end_ns'])-int(r['begin_ns'])
 # Require exact equality of the recorded logical input key, retaining all
 # unmatched rows instead of folding them into the matched call comparison.
 forms=['native','unchanged-compiled','changed-compiled'];key_fields=['map_limit','total_maps_before','range_before']
 fresh=[r for r in samples if r['arm']=='compiled'and r['kind']=='fresh-call']
 keys={f:{tuple(r[k]for k in key_fields)for r in fresh if r['form']==f}for f in forms};common=set.intersection(*keys.values());assert common
 matched=[];ordinary=[];copy_costs=[]
 for r in fresh:matched.append(dict(**r,matched_input=tuple(r[k]for k in key_fields)in common))
 for key in sorted(common):
  for f in forms:
   selected=[r for r in fresh if r['form']==f and tuple(r[k]for k in key_fields)==key];values=[int(r['ordinary_call_ns'])for r in selected]
   ordinary.append(dict(form=f,**dict(zip(key_fields,key)),**summary(values),scope='one ordinary mprotect RW syscall; same CLOCK_MONOTONIC reader; requested permissions/content and recorded mapping state matched; not predicate-only price'))
   for copy in sorted({r['copy']for r in selected},key=int):
    rs=[r for r in selected if r['copy']==copy];copy_costs.append(dict(form=f,copy=copy,**dict(zip(key_fields,key)),**summary([int(r['ordinary_call_ns'])for r in rs])))
 workload=[]
 for arm in ['native','compiled']:
  for f in forms:
   selected=[r for r in samples if r['arm']==arm and r['kind']=='steady-pairs'and r['form']==f]
   for metric in ['workload_ns','setup_ns','teardown_ns','measured_lifecycle_ns']:
    values=[sum(int(r[k])for k in ['setup_ns','workload_ns','teardown_ns'])if metric=='measured_lifecycle_ns'else int(r[metric])for r in selected]
    workload.append(dict(arm=arm,form=f,metric=metric,pairs_per_window=20000,**summary(values),scope='same requested protection-pair workload; changed VMA work is real policy effect; lifecycle sum excludes input-reading/check/report time'))
 pauses=[]
 for op in ['cold-link','hot-switch','restore-native']:
  rs=[r for r in requests if r['operation']==op];assert len(rs)==3;pauses.append(dict(operation=op,**summary([int(r['wall_ns'])for r in rs]),scope='synchronous selected-caller API latency; map transport/drain/patch included; no whole-machine or concurrent-client pause bound'))
 counts=dict(kvm_boots=2,component_functions=1,resident_compiled_bodies=6,samples=len(samples),fresh_syscalls=sum(int(r['completed_calls'])for r in samples if r['kind']=='fresh-call'),steady_protection_pairs=sum(int(r['completed_calls'])for r in samples if r['kind']=='steady-pairs'),content_comparisons=3*len(samples),check_rows=len(checks),failed_checks=0,entry_byte_checks=len(entries),matched_fresh_calls=sum(r['matched_input']for r in matched),unmatched_fresh_calls=sum(not r['matched_input']for r in matched),matched_input_keys=len(common),publication_intervals=sum(r['operation']in ['cold-link','hot-switch','restore-native']for r in requests),new_whole_image_linked_credit=0,isolated_predicate_or_binding_cost=False)
 out.mkdir(parents=True,exist_ok=True)
 for name,rs in [('samples',samples),('checks',checks),('loads',loads),('requests',requests),('entries',entries),('exports',exports),('attempts',attempts),('matched-calls',matched),('ordinary-call-cost',ordinary),('copy-costs',copy_costs),('workload-costs',workload),('switch-pause',pauses),('counts',[dict(metric=k,value=v)for k,v in counts.items()])]:write(out/(name+'.csv'),rs)
 table='\n'.join('| '+' | '.join(str(r[k])for k in ['form','total_maps_before','samples','median_ns','p95_ns'])+' |'for r in ordinary)
 pause_table='\n'.join('| '+' | '.join(str(r[k])for k in ['operation','samples','median_ns','maximum_ns'])+' |'for r in pauses)
 steady_table='\n'.join('| '+' | '.join(str(r[k])for k in ['form','metric','samples','median_ns'])+' |'for r in workload if r['arm']=='compiled')
 text=f'''# PoC8: matched ordinary-call cost, publication pause and usefulness

One already-executing ordinary memory predicate supplies a bounded [PoC8](../../../../docs/poc-review-2026-10-17.md#gaps-and-the-next-experiments) measurement: native, unchanged compiled and proposed compiled versions, three resident compiled pairs, one `clock_gettime(CLOCK_MONOTONIC)` reader for every primary interval. No probes are attached. A separate unmodified-entry native boot is the functional oracle. The compiled guest also interleaves native windows, which supply its within-guest matched cost reference. No bootstrap or general closure/shared-state composition claim is made; the existing whole-image census continues independently.

**Ordinary-call cost:** fresh private anonymous mappings are prefaulted with17/29/43, then their middle page becomes read-only outside timing. Timing surrounds one ordinary `mprotect(..., PROT_READ|PROT_WRITE)` syscall. The exact recorded input key is guest mapping limit,total process maps before that call,and three data-region VMAs. All three forms share {len(common)} keys: {counts['matched_fresh_calls']} calls match and {counts['unmatched_fresh_calls']} remain explicitly unmatched. Pointer identities/full kernel object graphs are not claimed identical. Changed code intentionally leaves three VMAs while original code merges to one; bytes and syscall results agree.

| Form | Total maps before | Matched samples | Median ns | p95 ns |
|---|---:|---:|---:|---:|
{table}

These are whole syscall costs including the native caller,locks,clock brackets and kernel work,not isolated predicate/binding prices. Input enumeration before timing warms mapping metadata;this is not a cold-call benchmark. [Exact matched rows](matched-calls.csv), [copy variation](copy-costs.csv), [all samples](samples.csv). Both compiled forms carry the same TGID routing mechanism;PID1 takes unchanged or proposed code as specified. The native reference includes no router. No cross-run span median or assumed per-call selector price is subtracted.

**Switching pause:** synchronous publication-request wall time for the selected serial test caller,measured separately from work:

| Operation | Samples | Median ns | Maximum ns |
|---|---:|---:|---:|
{pause_table}

This includes map transport,kernel drain/patch work and scheduler/host delays. Native restoration is the largest observed pause;its maximum{next(r['maximum_ns'] for r in pauses if r['operation']=='restore-native')/1e6:.1f}ms and the changed fresh-call maximum{max(r['maximum_ns'] for r in ordinary if r['form']=='changed-compiled')/1000:.1f}µs remain visible,without assigning either tail to a compiler cause. It is not a whole-machine stop interval or a bound for concurrent applications. [Every request](requests.csv), [pause distributions](switch-pause.csv). Cold preparation/open/load is separate and not hidden inside ordinary calls. Actual entry bytes match all {len(entries)} switch/restoration observations.

**Workload usefulness:** identical20,000 protection-pair requests per steady window,with fresh matching one-VMA data regions at the start. Subsequent VMA work intentionally diverges. Setup and teardown remain separate;their measured sum with the loop excludes input-reading/check/report overhead:

| Form | Metric | Windows | Median ns |
|---|---|---:|---:|
{steady_table}

[All costs including native-oracle controls](workload-costs.csv). In the native arm,all form labels replay native code;actual_version remains0. A faster loop alone is not a lifecycle or general application improvement;the extra two VMAs and the earlier pressure-triggered rollback remain real costs. Within-guest form order reverses for the middle copy;copies and every sample remain visible. No confidence interval or universal near-native claim follows from these small samples.

Both KVM boots pass {len(checks)} checks,{counts['fresh_syscalls']} fresh calls and {counts['steady_protection_pairs']:,} steady pairs;all arenas release and all {counts['content_comparisons']} post-window sentinel comparisons pass. The same prepared source-derived original/proposal objects from the agent loop are normally verified before linking;all six stay resident until teardown. Both graphs contain real compiled bodies. No placeholder,verifier/JIT/kernel change,new KOperation or budget change is used. [Loads](loads.csv), [JIT exports](exports.csv), [checks](checks.csv). This extends one no-hook demonstration and adds zero whole-image replacement names.

Raw:`{raw.relative_to(ROOT)}/`; declared plan,exact prepared source/tools/derived inputs,host build logs and actual QEMU/serial/export/verifier/JIT/journal evidence. Borrowed9fee8d4a292c image,Linux7.1.8#6,four CPUs/2GiB,actual TSC before/after;unchanged million-instruction budget and inherited2048-versus-upstream256 subprogram cap. No canonical IR/BTF/image copy. Reproduce extracts with`report.py --raw {raw.relative_to(ROOT)} --out OUT`;restore prepared inputs in owned scratch and use`run.py --state STATE --label NEW_LABEL` with or without`--native`. Coverage refreshes remain twice daily.
'''
 retired=raw/'retirement.json.gz'
 if retired.exists():
  r=json.loads(gzip.decompress(retired.read_bytes()))['retirement'];write(out/'retirement.csv',[r]);text+=f"\nAfter result/CSV push,{r['archived_members_byte_compared']} archived members were compared before retiring `{r['path']}`:{r['regular_files']} files/{r['allocated_file_bytes']} allocated bytes. [Retirement](retirement.csv). Extracts reproduce after deletion;allocated file bytes are not exclusive reclamation.\n"
 (out/'analysis.md').write_text(text);return counts
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve())))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Matched whole-syscall costs and native-label sham drift, without subtraction."""
from pathlib import Path
from collections import defaultdict
import argparse,csv,gzip,io,json,statistics
ROOT=Path(__file__).resolve().parents[4]
ARMS=[('sham-forward',True,False),('active-reverse',False,True),('sham-reverse',True,True),('active-forward',False,False)]
KEY=['page_size','data_address','map_limit','total_maps_before','range_before']
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(p,rs):
 with p.open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rs for k in r)),lineterminator='\n');w.writeheader();w.writerows(rs)
 assert p.stat().st_size<=1000000,p
def dist(values):
 v=sorted(values);return dict(samples=len(v),minimum_ns=v[0],median_ns=statistics.median(v),p95_ns=v[min(len(v)-1,int(.95*len(v)))],maximum_ns=v[-1])
def extract(raw,out):
 out.mkdir(parents=True,exist_ok=True);samples=[];checks=[];check_index=[];entries=[];loads=[];requests=[];exports=[];attempts=[];matched_keys=[];windows=[];contrasts=[];differences=[];aggregate=[];clocks=[];lifecycle=[]
 for arm,sham,reverse in ARMS:
  folder=raw/arm;s=json.loads(gzip.decompress((folder/'summary.json.gz').read_bytes()));rc=int(gzip.decompress((folder/'controller.rc.gz').read_bytes()));assert rc==s['errors']==0 and bool(s['sham'])==sham and bool(s['reverse'])==reverse and s['clock']=='CLOCK_MONOTONIC'
  for name in ['clock-before','clock-after']:assert gzip.decompress((folder/(name+'.gz')).read_bytes()).strip()==b'tsc'
  attempts.append(dict(arm=arm,sham=sham,reverse=reverse,controller_rc=rc,clock='CLOCK_MONOTONIC',actual_clock_before='tsc',actual_clock_after='tsc'))
  cs=[dict(arm=arm,**r)for r in read(folder/'checks.csv.gz')];assert all(r['passed']=='1'for r in cs);checks.extend(cs);name=f'checks-{arm}.csv';write(out/name,cs);check_index.append(dict(arm=arm,path=name,rows=len(cs),failed=0))
  es=[dict(arm=arm,**r)for r in read(folder/'entry-bytes.csv.gz')];assert len(es)==12 and all(r['matched']=='1'for r in es);entries.extend(es)
  ls=[dict(arm=arm,**r)for r in read(folder/'loads.csv.gz')];assert len(ls)==6 and all(r['rc']=='0'and int(r['export_id'])>0 for r in ls);loads.extend(ls)
  rs=[dict(arm=arm,**r)for r in read(folder/'requests.csv.gz')];assert all(r['rc']=='0'and int(r['wall_ns'])==int(r['end_ns'])-int(r['begin_ns'])for r in rs);requests.extend(rs)
  for copy in range(3):
   for form in ['plain-original','routed-original']:
    r=next(r for r in read(folder/f'copy{copy}-{form}.exports.csv.gz')if r['function']=='is_mergeable_anon_vma');exports.append(dict(arm=arm,copy=copy,form=form,**r))
  assert len({r['address']for r in exports if r['arm']==arm})==6
  data=read(folder/'samples.csv.gz');assert len(data)==1134
  groups=defaultdict(list)
  for r in data:
   assert r['rc']==r['content_errors']==r['remaining_vmas']=='0'and r['cpu_before']==r['cpu_after']=='0'and r['range_before']=='3'and r['range_after']=='1'
   assert int(r['actual_version'])==int(not sham and r['phase']=='form')
   groups[(r['copy'],r['form'],r['phase'])].append(r)
  assert len(groups)==18 and all(len(rs)==63 for rs in groups.values())
  common=set.intersection(*[{tuple(r[k]for k in KEY)for r in rs}for rs in groups.values()])
  for key in sorted(set(tuple(r[k]for k in KEY)for r in data)):matched_keys.append(dict(arm=arm,**dict(zip(KEY,key)),common_to_all_18_windows=key in common,samples=sum(tuple(r[k]for k in KEY)==key for r in data)))
  samples.extend(dict(arm=arm,matched_input=tuple(r[k]for k in KEY)in common,**r)for r in data)
  for key in sorted(common):
   for (copy,form,phase),rs in groups.items():
    selected=[r for r in rs if tuple(r[k]for k in KEY)==key]
    windows.append(dict(arm=arm,copy=copy,form=form,phase=phase,**dict(zip(KEY,key)),**dist([int(r['ordinary_call_ns'])for r in selected])))
   for copy in ['0','1','2']:
    paired={}
    for form in ['plain-original','routed-original']:
     phase_medians={phase:next(r['median_ns']for r in windows if r['arm']==arm and r['copy']==copy and r['form']==form and r['phase']==phase and tuple(r[k]for k in KEY)==key)for phase in ['native-before','form','native-after']}
     before,selected,after=[phase_medians[k]for k in ['native-before','form','native-after']];reference=(before+after)/2;delta=selected-reference
     contrasts.append(dict(arm=arm,copy=copy,form=form,**dict(zip(KEY,key)),native_before_median_ns=before,form_median_ns=selected,native_after_median_ns=after,bracket_reference_ns=reference,form_minus_reference_ns=delta,form_over_reference=selected/reference,scope='whole ordinary syscall; descriptive native bracketing; no isolated function or selector price'))
     paired[form]=(selected,delta)
    plain,routed=paired['plain-original'],paired['routed-original'];differences.append(dict(arm=arm,copy=copy,**dict(zip(KEY,key)),routed_minus_plain_median_ns=routed[0]-plain[0],routed_minus_plain_bracket_delta_ns=routed[1]-plain[1],sham_all_native=sham,scope='same recorded input key; different resident code copies and chronology; sham is not subtracted from active'))
  matched=[r for r in data if tuple(r[k]for k in KEY)in common]
  for label in ['native-brackets','plain-original','routed-original']:
   rs=[r for r in matched if r['phase']!='form']if label=='native-brackets'else[r for r in matched if r['phase']=='form'and r['form']==label]
   if rs:aggregate.append(dict(arm=arm,form=label,actual_code='native'if sham or label=='native-brackets'else label,**dist([int(r['ordinary_call_ns'])for r in rs]),scope='whole mprotect RW syscall; within-boot recorded-key matching only'))
  clocks.append(dict(arm=arm,**dist([int(r['clock_bracket_ns'])for r in data]),scope='empty same-reader clock bracket; retained without subtracting it from calls'))
  for metric in ['setup_ns','teardown_ns']:
   lifecycle.append(dict(arm=arm,metric=metric,**dist([int(r[metric])for r in data]),scope='separate allocation/RO setup or unmap timing; excludes metadata/check/report work'))
 publication=[r for r in requests if r['operation']in ['link','restore-native']];assert len(publication)==24
 pauses=[dict(operation=op,**dist([int(r['wall_ns'])for r in publication if r['operation']==op]),scope='synchronous API latency; outside ordinary-call timer; not machine pause')for op in ['link','restore-native']]
 counts=dict(kvm_boots=4,resident_bodies_per_boot=6,body_loads=len(loads),fresh_ordinary_calls=len(samples),check_rows=len(checks),failed_checks=0,entry_byte_checks=len(entries),publication_requests=len(publication),content_comparisons=3*len(samples),matched_calls=sum(r['matched_input']for r in samples),unmatched_calls=sum(not r['matched_input']for r in samples),new_whole_image_linked_credit=0,isolated_function_or_selector_cost=False)
 assert len(samples)==4536 and len(entries)==48
 for name,rs in [('samples',samples),('check-parts',check_index),('entries',entries),('loads',loads),('requests',requests),('exports',exports),('attempts',attempts),('matched-inputs',matched_keys),('windows',windows),('native-brackets',contrasts),('form-differences',differences),('ordinary-call-cost',aggregate),('clock-controls',clocks),('lifecycle-phases',lifecycle),('publication-latency',pauses),('counts',[dict(metric=k,value=v)for k,v in counts.items()])]:write(out/(name+'.csv'),rs)
 table='\n'.join('| '+' | '.join(str(r[k])for k in ['arm','form','samples','median_ns','p95_ns','maximum_ns'])+' |'for r in aggregate)
 contrast_table='\n'.join('| '+' | '.join(str(r[k])for k in ['arm','copy','routed_minus_plain_median_ns','routed_minus_plain_bracket_delta_ns'])+' |'for r in differences)
 pause_table='\n'.join('| '+' | '.join(str(r[k])for k in ['operation','samples','median_ns','maximum_ns'])+' |'for r in pauses)
 active=[r for r in differences if not r['sham_all_native']];sham_differences=[r for r in differences if r['sham_all_native']]
 summary_rows=[dict(scope=scope,minimum_routed_minus_plain_ns=min(r['routed_minus_plain_median_ns']for r in rs),maximum_routed_minus_plain_ns=max(r['routed_minus_plain_median_ns']for r in rs))for scope,rs in [('active copies',active),('native-only sham labels',sham_differences)]]
 write(out/'contrast-ranges.csv',summary_rows)
 clock_medians='/'.join(f"{r['median_ns']:g}"for r in clocks)
 sign_observation='Both signs occur in the active copies.'if summary_rows[0]['minimum_routed_minus_plain_ns']<0<summary_rows[0]['maximum_routed_minus_plain_ns']else'The observed signs do not establish a general selector price.'
 text=f'''# PoC8: plain original, routed original and native-label controls

Four real KVM boots compare ordinary `mprotect` RW calls through the same no-hook memory predicate with unchanged policy. Plain compiled code is the real original C body; routed original includes the current-task helper,typed TGID load and branch but selects the same real original body. Both active boots load three copies of each form before measurement and retain all six until final restoration. Both sham boots load the same six bodies and cold-open the same journals but leave the actual entry native for every label. No observer is attached. Order is sham-forward,active-reverse,sham-reverse,active-forward;the two form orders also alternate by resident copy.

Each form window is bracketed by native-before and native-after windows. Every window contains63 fresh three-page mappings,prefaulted with17/29/43 and made read-only in the middle outside timing. One `clock_gettime(CLOCK_MONOTONIC)` helper brackets exactly one ordinary RW syscall;the whole native caller,kernel work and timer cost remain inside. Empty clock brackets are recorded separately and never subtracted. Mapping enumeration before timing warms metadata;fresh allocation does not mean cold caches. All data regions merge to one VMA and release fully.

The recorded match key is page size,data virtual address,guest map limit,total process maps,and three data-region VMAs. It must occur in all18 windows of a boot before entering that boot's comparisons. {counts['matched_calls']} calls match and{counts['unmatched_calls']} remain explicitly unmatched. This is recorded logical-state matching,not identity of every kernel object or comparison of virtual addresses across independent boots. [Every input key](matched-inputs.csv),[all samples](samples.csv),[individual windows](windows.csv).

| Boot | Label | Matched calls | Median ns | p95 ns | Maximum ns |
|---|---|---:|---:|---:|---:|
{table}

Native-bracket references average the adjacent native window medians. Per-copy routed-minus-plain differences and differences between those bracketed deltas remain descriptive:

| Boot | Copy | Routed minus plain median ns | Difference of bracketed deltas ns |
|---|---:|---:|---:|
{contrast_table}

Active per-copy routed-minus-plain medians range from{summary_rows[0]['minimum_routed_minus_plain_ns']} to+{summary_rows[0]['maximum_routed_minus_plain_ns']}ns;native-only sham labels range from{summary_rows[1]['minimum_routed_minus_plain_ns']} to+{summary_rows[1]['maximum_routed_minus_plain_ns']}ns. {sign_observation} The plain-original fresh-call maximum{max(r['maximum_ns']for r in aggregate if r['actual_code']=='plain-original')/1000:.3f}µs and native-bracket maximum{max(r['maximum_ns']for r in aggregate if r['form']=='native-brackets')/1000:.3f}µs remain visible without assigning either tail to a cause. Empty clock brackets have{clock_medians}ns medians in boot order;their larger observations remain visible without a causal attribution or a correction subtracted from call observations. [Signed ranges](contrast-ranges.csv).

In sham boots both labels execute native code. Their differences expose chronology and measurement variation without any selector or compiled body on the path. Do not subtract the sham guest from an active guest as a stationary noise model. Active differences also include independent JIT placement and code shape;they are not an isolated price for the helper/selector. No best copy is selected,no confidence interval or universal near-native claim is made,and rounded equal medians do not establish zero cost. [All signed bracket contrasts](native-brackets.csv),[clock floor controls](clock-controls.csv),[actual JIT copies](exports.csv).

Publication is measured separately,with no request inside an ordinary-call bracket:

| Operation | Requests | Median ns | Maximum ns |
|---|---:|---:|---:|
{pause_table}

These synchronous intervals include request transport,journal work,kernel patch/drain and scheduling;they are not machine-wide pauses. [Every request](requests.csv). [Separate setup/teardown phases](lifecycle-phases.csv) exclude input-reading/check/report time and do not supply a complete application lifecycle. This is an unchanged-policy overhead control:the earlier [matched proposed-policy workload](../matched/workload-costs.csv) and [pressure-triggered keep/rollback](../pressure/decisions.csv) remain the separate usefulness evidence. No new application benefit or agent decision follows from this control.

All{len(checks)} checks,{len(entries)} entry-byte observations,{len(loads)} real body loads and{counts['content_comparisons']} sentinel comparisons pass. Both compiled forms are normally verified before linking. Sham actual_version stays0;only the form windows in active boots use1. CPU affinity and both observed endpoints are guest CPU0;host placement/frequency and scheduling remain uncontrolled. [Checks](check-parts.csv),[loads](loads.csv),[entry bytes](entries.csv). No full-C rebuild,current-compiler gain,placeholder,verifier/JIT/kernel change,KOperation or budget change is introduced. Zero new whole-image names;the current census continues independently on its twelve-hour schedule.

Raw:`{raw.relative_to(ROOT)}/`;plan,frozen source/prepared tools/objects,build receipt,actual QEMU commands,serial,exports,verifier/JIT,journal and full input/timing records. Borrowed9fee8d4a292c image,Linux7.1.8#6,four CPUs/2GiB,actual TSC before/after;unchanged million-instruction budget,inherited2048 versus upstream256 subprogram cap. No canonical IR/BTF/image copy. Reproduce extracts with`report.py --raw {raw.relative_to(ROOT)} --out OUT`;`run.py --prepare` restores the three retained frozen foundation inputs and builds this controller. Replay the four labels with matching`--sham`/`--reverse` flags as recorded above.
'''
 questions=[dict(question='coverage',result='One already-executing ordinary predicate; three resident copies per form; zero new whole-image names',evidence='loads.csv;exports.csv',limit='Separate frozen 9fee measurement; current census and RT linked cohort remain separate'),dict(question='overhead',result='Matched whole syscall distributions; plain compiled original and routed original; native bracketing and native-label sham controls',evidence='ordinary-call-cost.csv;native-brackets.csv;form-differences.csv',limit='Different JIT placement and chronology remain; no isolated function or selector price'),dict(question='switching',result='24 successful cold-link/restoration requests;48 actual entry checks',evidence='requests.csv;entries.csv;publication-latency.csv',limit='Synchronous caller API wall time; not machine-wide pauses'),dict(question='safety',result=f"{len(checks)} checks and {counts['content_comparisons']} sentinel comparisons pass;all mappings released",evidence='check-parts.csv;samples.csv',limit='Finite unchanged-policy behavior on fresh mappings; no arbitrary-object equivalence proof'),dict(question='usefulness',result='Earlier proposed-policy matched workload and measured keep/rollback remain separate',evidence='../matched/workload-costs.csv;../pressure/decisions.csv',limit='This control changes no policy and adds no new application benefit')]
 write(out/'research-questions.csv',questions);text+='\n[Five research questions](research-questions.csv) separates the cost control from the existing policy/agent evidence.\n'
 if (raw/'retirement.json.gz').exists():
  receipt=json.loads(gzip.decompress((raw/'retirement.json.gz').read_bytes()));r=receipt['retirement'];write(out/'retirement.csv',[r]);text+=f"\nAfter result/CSV push,{r['archived_members_byte_compared']} archived members were byte-compared before retiring`{r['path']}`:{r['regular_files']} files/{r['allocated_file_bytes']} allocated bytes (not exclusive reclamation). These extracts reproduce after build deletion. [Retirement](retirement.csv).\n"
  old=receipt.get('older_raw_retirements',[])
  if old:write(out/'raw-retirement.csv',old);text+='\n[Older raw retirement](raw-retirement.csv) records removal only after corresponding analyses and CSVs matched origin/main. The newest dense/call-cost raw runs and three frozen foundation inputs remain;older extracts stay committed.\n'
 (out/'analysis.md').write_text(text);return counts
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(extract(a.raw.resolve(),a.out.resolve())))
if __name__=='__main__':main()

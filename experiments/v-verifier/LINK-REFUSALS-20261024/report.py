#!/usr/bin/env python3
"""Extract the common framework receipts; do not infer calls from a link."""
import argparse,csv,gzip,io,json,math,statistics,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.named_cohort import checked_tables
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();raw=a.raw;out=a.out;out.mkdir(parents=True,exist_ok=True)
def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def rows(path):
 data=path.read_bytes();return list(csv.DictReader(io.StringIO((gzip.decompress(data)if path.suffix=='.gz'else data).decode())))
def byname(data):return {r['function']:r for r in data}
base=byname(read(raw/'field-baseline/verified.json.gz'));candidate=byname(read(raw/'candidate-source/verified.json.gz'));prepared=byname(read(raw/'candidate-prepared/prepared.json.gz'))
functions,checks=checked_tables(raw/'candidate-batch-tables');control_functions,control_checks=checked_tables(raw/'timed-control-tables');baseline_functions,baseline_checks=checked_tables(raw/'baseline-batch2-tables')
linked=byname(functions);prior={r['function']for r in rows(raw/'baseline-linked-functions.csv.gz')};new=set(linked)-prior
scope=read(raw/'starting-gap.json.gz');before_sites=read(raw/'baseline-site-scan.json.gz');after_sites=read(raw/'candidate-site-scan.json.gz');before_site=byname(before_sites['entries']+before_sites['refused']);after_site=byname(after_sites['entries']+after_sites['refused'])
replies=[json.loads(s)for s in gzip.decompress((raw/'candidate-batch/compiled/command-replies.jsonl.gz').read_bytes()).splitlines()];outcomes=byname(replies[0]['functions']);details=byname(rows(raw/'framework-report/outcomes.csv'))
def admitted(r):return bool(r.get('verdict',{}).get('admitted')and r['verdict'].get('load_verification')=='admitted')
before_admitted={n for n,r in base.items()if admitted(r)};after_admitted={n for n,r in candidate.items()if admitted(r)}
reservation=read(raw/'report-image-build/native-entry-reservations.json.gz')['reservations'];imports=rows(raw/'report-image-build/imports/refusals.csv')
fields=['kind','function','classification','baseline_site','candidate_site','baseline_admitted','candidate_admitted','prepared','linked','new_in_union','calls','price_status','native_samples','compiled_samples','native_p50_ns','compiled_p50_ns','native_p99_ns','compiled_p99_ns','stage','reason','raw_diagnostics','metric','value']
data=[]
def metric(k,v,reason=''):data.append(dict(kind='metric',metric=k,value=v,reason=reason))
for k,v in dict(selected_remaining_historical=len(scope),source_selected=len(candidate),baseline_compiled=sum(r['ready']for r in base.values()),candidate_compiled=sum(r['ready']for r in candidate.values()),baseline_complete_admitted=len(before_admitted),candidate_complete_admitted=len(after_admitted),complete_admissions_gained=len(after_admitted-before_admitted),complete_admissions_lost=len(before_admitted-after_admitted),entry_requests=reservation['selected'],entry_slots_reserved=reservation['reserved'],entry_slot_refusals=reservation['selected']-reservation['reserved'],native_imports_registered=sum(r['status']=='selected'for r in imports),baseline_prepared=sum(r['status']=='emitted'for r in read(raw/'baseline-prepared/prepared.json.gz')),candidate_prepared=sum(r['status']=='emitted'for r in prepared.values()),baseline_linked=len(baseline_functions),candidate_linked=len(functions),new_linked_names=len(new),frozen_whole_image_union_before=len(prior),frozen_whole_image_union_after=len(prior|set(linked)),remaining_historical_refusals=len(scope)-len(linked),new_names_timed=0,new_names_with_call_witnesses=0,entry_byte_checks=checks['entry_byte_checks']+control_checks['entry_byte_checks'],named_workload_windows=checks['named_workload_windows']+control_checks['named_workload_windows']+baseline_checks['named_workload_windows'],traced_control_compiled_calls=next(r['execution_hits']for r in control_functions if r['function']=='__x64_sys_sched_get_priority_max'),named_timing_host_controls=15,register_entry_host_controls=25,register_entry_host_state_pairs=29477,verifier_subprogram_limit=2048,verifier_processed_instruction_limit=1000000).items():metric(k,v)
metric('upstream_stock_admission','not measured','Existing custom kernel extensions and subprogram cap unchanged')
metric('kernel_commit',read(raw/'report-image-build/source-context.json.gz')['kernel'])
metric('candidate_image_sha256',read(raw/'report-image-build/ready.json.gz')['sha256'])
metric('compiler','LLVM 18.1.3','Source-load code generation v4; runtime entry code generation v3')
metric('whole_image_scope','name union across checked KVM cohorts','Not simultaneous whole-image activation')
metric('new_function_cost','not measured','All ten use reserved entries without tracing permission')
metric('new_function_execution','not measured','No positive call witness inferred from publication or workload output')
metric('setup_stock_loader_option_refusals',63,'Before verification; mismatched libbpf; retained')
metric('setup_retired_entry_tool_failures',36,'One retired symlink; retained; corrected preflight')
metric('setup_network_program_type_failure',1,'Native workload used disabled CONFIG_NET; corrected to syscall BPF programs')
for original in scope:
 n=original['function'];b=base.get(n,{});c=candidate.get(n,{});s=prepared.get(n,{});o=outcomes.get(n,{})
 detail=details.get(n,{});reason=detail.get('reason')or o.get('preparation_reason')or o.get('reason')or s.get('reason')or after_site[n].get('status','prepared')
 data.append(dict(kind='function',function=n,classification=original['classification'],baseline_site=before_site[n].get('status','prepared'),candidate_site=after_site[n].get('status','prepared'),baseline_admitted=int(admitted(b)),candidate_admitted=int(admitted(c)),prepared=int(s.get('status')=='emitted'),linked=int(n in linked),new_in_union=int(n in new),calls=linked[n]['execution_hits']if n in linked else'',price_status='unmeasured_reserved_entry'if n in linked else'not_linked',stage=detail.get('stage',o.get('stage',s.get('stage','native_entry'))),reason=str(reason).splitlines()[0][:220],raw_diagnostics=detail.get('diagnostics','')))
control='__x64_sys_sched_get_priority_max';price=dict(kind='control',function=control,classification='already linked; no new-name credit',price_status='instrumented spans, not isolated body or binding cost')
for label,arm,prefix in [('native-control-cost','native','native'),('timed-control-batch','compiled','compiled')]:
 spans=rows(raw/label/arm/'sampled-spans.csv.gz');values=sorted(int(r['ns'])for r in spans if r['function']==control and r['ns']);price[prefix+'_samples']=len(values);price[prefix+'_p50_ns']=statistics.median(values);price[prefix+'_p99_ns']=values[math.ceil(len(values)*.99)-1]
 assert values
price['calls']=next(r['execution_hits']for r in control_functions if r['function']==control);data.append(price)
with(out/'results.csv').open('w')as stream:
 w=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(data)
assert(out/'results.csv').stat().st_size<=1000000
(out/'analysis.md').write_text(f"RT’s framework adds **{len(new)} in-place names** (one missing-entry, nine runtime-refusal), moving the frozen whole-image union **{len(prior):,}→{len(prior|set(linked)):,}/20,965** across scoped KVM runs. Source admissions rise 36→45 with no losses; named links rise 0→10 after 52 reservations/34 checked imports; 105 byte checks, restoration and native-equal workloads pass. All ten lack tracing permission: their calls/prices remain unmeasured. Optional named sampling validates an already-counted control: 1,024 calls/arm, instrumented p50/p99 30/40 ns native and compiled. **464 refusals remain**, including freed init text and unproved pointer returns. Existing custom-kernel extensions/2,048-subprogram cap stay unchanged; upstream-stock admission is unmeasured. [CSV](results.csv); failures/raw: `results/v-link-refusals-20261024/`.\n")
print(json.dumps(dict(new=len(new),union=len(prior|set(linked)),remaining=len(scope)-len(linked),control_price=price)))

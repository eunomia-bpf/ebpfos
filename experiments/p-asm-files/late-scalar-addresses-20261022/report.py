#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Extract the late scalar-address compiler replay, without raw verifier logs."""
from pathlib import Path
import collections
import csv
import gzip
import json
import re

ROOT=Path(__file__).resolve().parents[3]
RAW=ROOT/'results/p-address-scalar-context-20261022'
OUT=Path(__file__).resolve().parent

def read(name):
    return json.loads((RAW/name).read_text())

def main():
    measurement=read('measurement-summary.json');metrics=measurement['metrics']
    assert metrics['retained']==dict(closure_complete=3233,named=3386)
    assert metrics['before']['closure_complete']==3233 and metrics['before']['named']==3384
    assert metrics['after']['closure_complete']==3235 and metrics['after']['named']==3386
    assert not measurement['losses'] and len(measurement['gains'])==2
    census=[line.split('\t')for line in(RAW/'census-narrowed.tsv').read_text().splitlines()]
    assert (RAW/'census-after.tsv').read_bytes()==(RAW/'census-narrowed.tsv').read_bytes()
    assert len(census)==55 and len({x[1]for x in census})==30
    assert len((RAW/'units.tsv').read_text().splitlines())==15341
    plan=read('plan.json');assert not plan['replacement_units'] and not plan['unit_recompilations']
    assert 'cases=14'in(RAW/'controls-final.log').read_text()
    assert 'TARGET_CONTROL_PASS'in(RAW/'controls-final.log').read_text()
    assert '2049 host pairs match'in(RAW/'existing-unit-helpers.log').read_text()
    execution=read('execution-summary.json');assert sum(x['cases']for x in execution)==28
    assert {x['function']for x in execution}==set(measurement['gains'])
    assert all(x['returns_equal']and x['native_body_unchanged']and x['native_call_present']for x in execution)
    normal=read('normal-link-check.json');assert len(normal)==3
    assert all(x['same_linked_object']and x['normalized_in_normal_linker']for x in normal)
    before={x['function']:x for x in read('before/verdicts.json')}
    after={x['function']:x for x in read('after/verdicts.json')}
    assert len(before)==len(after)==45 and set(before)==set(after)
    rows=[]
    def add(kind,name,before='',after='',detail='',evidence=''):
        rows.append(dict(kind=kind,name=name,before=before,after=after,detail=detail,evidence=evidence))
    prefix='results/p-address-scalar-context-20261022/'
    for name,b,a in [('complete_closures',3233,3235),('admitted_original_bodies',3386,3386),('compiled_originals',15341,15341),('image_originals',20965,20965)]:
        add('whole_image',name,b,a,'Retained baseline versus final normal relink.',prefix+'measurement-summary.json')
    add('paired_baseline','admitted_original_bodies',3384,3386,'Fresh before withdraws two stale body admissions in both arms; the compiler recovers two other bodies. Net retained-body gain is zero.',prefix+'baseline-withdrawals.json')
    add('compiler_scope','compiled_units_scanned',15341,15341,'C++ LLVM reader; narrowing to compiler-generated artificial functions preserves the exact positive census.',prefix+'census-after.tsv;'+prefix+'census-narrowed.tsv')
    add('compiler_scope','calls_exposed',0,55,'30 units; finite integer arithmetic is inlined at address or extent consumers. Source exports keep their ABI and global check. No masks, assumptions or new permission facts.',prefix+'plan.json')
    add('compiler_scope','measurement_bank_recompiled',0,0,'All original unit/object bytes are retained. Earlier 30-unit normalizer/codegen trials are diagnostics only; final gain comes from ordinary component linking.',prefix+'plan.json')
    add('compiler_scope','paired_root_relinks',45,45,'43 ready and two link/codegen refusals in each arm.',prefix+'before/verdicts.json;'+prefix+'after/verdicts.json')
    for ident,root,function,callee in census:
        add('census',root,0,1,json.dumps(dict(id=int(ident),caller=function,callee=callee)),prefix+'census-narrowed.tsv')
    def stop(x):
        return x.get('load_verifier_class')or x.get('verifier_class')or x.get('verification','unmeasured')
    for name in sorted(before):
        b,a=before[name],after[name]
        detail=dict(id=a['id'],before_rc=b.get('rc'),after_rc=a.get('rc'),before_message=b.get('load_verifier_message')or b.get('verifier_message'),after_message=a.get('load_verifier_message')or a.get('verifier_message'),reused=a.get('identical_reused'))
        if a['verification']=='link_failure':
            p=RAW/'after/link'/str(a['id'])/'compiled-dependencies.gz'
            if p.exists():
                text=gzip.decompress(p.read_bytes()).decode(errors='replace')
                errors=[line for line in text.splitlines()if line.startswith('component unit ')]
                detail['terminal_link_error']=errors[-1]if errors else text.splitlines()[-1]
        add('root',name,stop(b),stop(a),json.dumps(detail),prefix+'after/verdicts.json')
    for name in measurement['gains']:
        assert stop(before[name])=='offset_bounds' and after[name].get('rc')==0
        add('complete_closure_gain',name,'unbounded table index','admitted','Recovers an earlier demonstrated admission in retained products; the late link now handles the scalar helper instead of requiring source recompilation.',prefix+'after-image-state.json')
    old=json.loads((ROOT/'results/p-stack-aggregate-20261021/after-image-state.json').read_text())
    current=read('after-image-state.json');old_named={x['function']for x in old if x['admitted']};new_named={x['function']for x in current if x['admitted']}
    withdrawn=sorted(old_named-new_named)
    assert withdrawn==['LZ4_decompress_fast_usingDict','LZ4_decompress_safe_usingDict']
    for name in withdrawn:
        assert before[name].get('rc')!=0 and after[name].get('rc')!=0
        add('baseline_withdrawal',name,'stale admitted-body evidence','rejected in both arms','No closure loss; fresh baseline and candidate have the same failure.',prefix+'before/verdicts.json;'+prefix+'after/verdicts.json')
    for label,state in [('retained',old),('after',current)]:
        messages=[x.get('load_verifier_message')or x.get('verifier_message')or ''for x in state if not x['admitted']]
        counts=dict(nullable_pointer=sum('mem_or_null'in m or'trusted_ptr_or_null_'in m for m in messages),typed_pointer=sum('expected=ptr_'in m for m in messages),scalar_dereference=sum("invalid mem access 'scalar'"in m for m in messages))
        for name,value in counts.items():add('remaining_stops',label+':'+name,'',value,'Observed first stops among bodies without admission evidence; nullable count includes nullable result exits.',prefix+'after-image-state.json')
    for row in execution:
        add('differential_KVM',row['function'],'',row['cases'],json.dumps(row),prefix+'execution-summary.json')
    add('execution_scope','capability_words','',8,'Read-only sample from execution Linux; all eight words were zero. Native original runs separately on exactly those inputs. No claim beyond these observed inputs.',prefix+'sampled-inputs.json;'+prefix+'sampling-l1;'+prefix+'sampled-native')
    add('execution_diagnostic','canonical_ids_on_execution_image','','refused','The earlier retained KOperation ID was not a function in the execution image; rebuild original source for its BTF through the normal compiler.',prefix+'binding-mismatch-graph-l1')
    add('execution_diagnostic','fixture_global_initialization','','refused','The execution image correctly rejects writes to the original read-only binding. The final probe only reads the source global.',prefix+'graph-l1/intel_pt_validate_hw_cap-after.verifier;'+prefix+'l1-read-probe')
    for phase,data in read('fresh-receipts.json').items():
        add('fresh_KVM_load_triplets',phase,'',data['fresh_triplets'],'Raw JSON/verifier/libbpf triplets; 35 before, 43 diagnostic normalized-after and 31 final unchanged-bank-after.',prefix+phase)
    add('controls','finite_arithmetic',0,14,'Callee body/linkage retained; ordinary source functions, undefined results, memory effects and interposable calls excluded; idempotence and native/BPF target behavior checked.',prefix+'controls-final.log')
    add('controls','existing_link_semantics','',2049,'Host diagnostics only; private helper identity and ABI retained; independent mutable state still refused.',prefix+'existing-unit-helpers.log')
    add('normal_link','retained_bank_ELF_reproduction','',3,'Both recovered roots and the prior admitted control reproduce the exact measured ELF from the original unit bank.',prefix+'normal-link-check.json')
    add('verifier_scope','canonical_coverage','','Linux 7.1.8 #10','Legacy MAX_SUBPROGS=2048 versus upstream 256; upstream-stock admission remains open. No kernel, verifier or budget changes.',prefix+'after')
    add('verifier_scope','execution_image','','entry-site-image-20261019','Separate KVM execution image; the capability function is compiled for matching BTF. No native Linux function is substituted for compiled code.',prefix+'sampling-l1/command.json')
    add('publication','commit and push','','blocked','Existing .git/index.lock; AGENTS.md requires waiting and retrying. No lock removed.',prefix+'publication-final.log')
    with(OUT/'comparison.csv').open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=['kind','name','before','after','detail','evidence']);writer.writeheader();writer.writerows(rows)
    assert(OUT/'comparison.csv').stat().st_size<=1_000_000
    (OUT/'analysis.md').write_text('Late inlining of generated scalar address calculations recovers **two complete closures: 3,233 → 3,235**, with no closure losses. A 15,341-unit C++ scan finds 55 calls in 30 units; 90 paired relinks use the unchanged unit bank. Admitted bodies remain **3,386** after two fresh-baseline withdrawals. Fourteen compiler controls and **28 separate native/eBPF KVM return comparisons** pass; the second function uses read-only sampled capability data, all zero on this machine. The largest remaining group is **192 nullable-pointer stops**. Raw: `results/p-address-scalar-context-20261022/`. Images and budgets are unchanged; upstream-stock admission remains open. [CSV](comparison.csv).\n')
    print(json.dumps(dict(rows=len(rows),bytes=(OUT/'comparison.csv').stat().st_size,closure_gain=2,named_net_gain=0,differential_cases=28)))

if __name__=='__main__':main()

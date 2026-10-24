#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Extract finite-result/input composition, callback ABI and paired coverage."""
from pathlib import Path
import csv,gzip,json
ROOT=Path(__file__).resolve().parents[3]
RAW=ROOT/'results/p-finite-result-conventions-20261022'
OUT=Path(__file__).resolve().parent

def read(path):return json.loads((RAW/path).read_text())
def stop(row):return row.get('load_verifier_class')or row.get('verifier_class')or row.get('verification','unmeasured')

def main():
    summary=read('measurement-summary.json');b=summary['metrics']['before'];a=summary['metrics']['after']
    assert (b['closure_complete'],a['closure_complete'],b['named'],a['named'])==(3235,3244,3376,3384)
    assert len(summary['gains'])==9 and not summary['losses']
    rows=[];prefix='results/p-finite-result-conventions-20261022/'
    def add(kind,name,before='',after='',detail='',evidence=''):
        rows.append(dict(kind=kind,name=name,before=before,after=after,detail=detail,evidence=evidence))
    for name,x,y in [('complete_closures',3235,3244),('admitted_original_bodies',3376,3384),('compiled_originals',15341,15341),('image_originals',20965,20965)]:
        add('whole_image',name,x,y,'Conservative original-function measurement; changed-unit and direct-caller receipts retired.',prefix+'measurement-summary.json')
    before={x['function']:x for x in read('before/verdicts.json')};after={x['function']:x for x in read('after/verdicts.json')};assert len(before)==len(after)==11
    for name in sorted(before):
        x,y=before[name],after[name];detail=dict(id=y['id'],closure_gain=name in summary['gains'],before_rc=x.get('rc'),after_rc=y.get('rc'),before_message=x.get('load_verifier_message')or x.get('verifier_message'),after_message=y.get('load_verifier_message')or y.get('verifier_message'))
        if y['verification']=='link_failure':
            p=RAW/'after/link'/str(y['id'])/'compiled-dependencies.gz'
            if p.exists():
                lines=gzip.decompress(p.read_bytes()).decode(errors='replace').splitlines();errors=[line for line in lines if line.startswith('component unit ')];detail['terminal_link_error']=errors[-1]if errors else lines[-1]
        add('root',name,stop(x),stop(y),json.dumps(detail),prefix+'before/verdicts.json;'+prefix+'after/verdicts.json')
    census=list(csv.reader((RAW/'census-all.tsv').open(),delimiter='\t'));assert len(census)==9
    add('census','original_units',15341,15341,'C++ LLVM reader scans every compiled original unit; nine newly composable finite-result providers.',prefix+'census-all.tsv;'+prefix+'census-all.cpp')
    for ident,root,fn,codec in census:add('finite_provider',fn,'pointer result',codec,json.dumps(dict(id=int(ident),unit=root)),prefix+'census-all.tsv')
    add('compiler','finite_result_with_unused_pointer_input','refused','composed','Only genuinely unobserved pointer parameters become scalar words; fixed symbol/NULL results retain logical source types. Argument-relative selectors remain excluded from changed input layouts.',prefix+'source-comparison.json')
    add('compiler','source_callback_result','link refusal','restored at provider','Single fixed symbol or NULL; all actual scalar returns zero. Probe composition on a cloned module; restore actual provider and unused inputs, preserving calls, effects and callback source ABI. Existing linker verifies contextual members.',prefix+'callback-controls.csv')
    add('compiler','data_symbol_storage','LLVM Type pointer identity','complete structural comparison','Reuse ordinary linker comparison: retain pointer/integer roles, address spaces, packing and element counts; logical source-type checks unchanged.',prefix+'callback-controls.csv')
    controls=list(csv.DictReader((RAW/'callback-controls.csv').open()));assert len(controls)==29
    for x in controls:add('compiler_control',x['case'],'',x['restored'],json.dumps(x),prefix+'callback-controls.csv')
    host=json.loads((RAW/'existing-finite-results.log').read_text().splitlines()[-1]);assert host['host_pairs']==8192 and host['mismatches']==0
    add('host_differential','existing_finite_result_suite',0,8192,'Existing source-effect, NULL, identity, one-past, mutable-write, byval, idempotence and unit-link-order controls. Host diagnostic.',prefix+'existing-finite-results.log')
    identical=read('final-identical-relinks.json');assert len(identical)==9
    add('relink','final_affected_roots',11,11,'Nine final ELF/field-contract pairs identical to measured after objects; two source component-link refusals retained.',prefix+'final-identical-relinks.json')
    for x in identical:add('relinked_object',x['function'],'measured','identical',json.dumps(x),prefix+'final-identical-relinks.json')
    graph=read('graph-summary.json');executed=[x for x in graph if x['mode']=='l1'];assert len(executed)==9
    total=0
    for x in graph:
        if x['mode']=='l1':assert x['rc']==0 and x['return_and_all_bytes_equal'];total+=x['cases']
        add('KVM_original_function',x['function'],x['mode'],x['cases'],json.dumps(x),prefix+'graph-'+x['mode']+'/'+x['function']+'-after.execution;'+prefix+'graph-native/'+x['function']+'-native.execution')
    assert total==8770,total
    for x in read('native-result-distributions.json'):
        add('KVM_observed_results',x['function'],'',len(x['outcomes']),json.dumps(x['outcomes']),prefix+'graph-native/'+x['function']+'-native.execution')
    identities=read('final-execution-object-identities.json');assert len(identities)==9 and all(x['identical']for x in identities)
    add('final_compiler_replay','execution_objects',9,9,'Final installed source rebuild reproduces every executed eBPF ELF exactly.',prefix+'final-execution-object-identities.json')
    installed=(RAW/'installed-callback-controls.log').read_text().splitlines()
    installed=[x for x in installed if x and x[0].isdigit() and len(x.split(','))==5]
    assert installed==[','.join(x.values())for x in controls]
    add('installed_controls','compiler_and_fixture',29,29,'Installed headers pass the same controls; installed observer builder reproduces verified native/BPF IR and layout.',prefix+'installed-callback-controls.log;'+prefix+'installed-fixture-control.log')
    add('oracle','original_native_function_bodies','','unchanged','Canonical linked IR; llvm-diff checks every selected original body. Original assembled hweight.o supplies the native inline-assembly call. Native Linux guest runs separately. Synthetic private arguments and explicit x86_pmu.flags inputs; unused initializer links are weak, never executable substitutes.',prefix+'execution;'+prefix+'extract-oracle.py;'+prefix+'native-hweight.o')
    add('execution_scope','input_coverage','',total,'4096 event codes at two masks for f15; event/PMU flags for f17/f19; iterator and vsyscall address edges; fixed-data identities/string bytes. Bounded differential evidence, not a proof for all kernel states.',prefix+'execution')
    current=read('after-image-state.json');messages=[x.get('load_verifier_message')or x.get('verifier_message')or''for x in current if not x['admitted']]
    for name,count in dict(nullable_pointer=sum('mem_or_null'in m or'trusted_ptr_or_null_'in m for m in messages),typed_pointer=sum('expected=ptr_'in m for m in messages),scalar_dereference=sum("invalid mem access 'scalar'"in m for m in messages),map_value_to_typed_pointer=sum(m=='R1 type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_'for m in messages)).items():add('remaining_first_stops',name,'',count,'First observed stops; execution-context and typed-object capability requirements remain open.',prefix+'after-image-state.json')
    add('verifier_scope','canonical_coverage','','Linux 7.1.8 #10','Legacy MAX_SUBPROGS=2048 versus upstream 256; missing newer global-argument tags. Upstream-stock admission remains open. No image, budget or verifier change.',prefix+'graph-canonical/command.json')
    add('verifier_scope','execution_image','','entry-site-image-20261019','Canonical coverage is load-only; separate execution image supports SYSCALL TEST_RUN.',prefix+'graph-l1/command.json')
    add('publication','commit_and_push','','blocked','Existing Git index lock; wait/retry only, no lock removed or bypassed.',prefix+'publication-final.log')
    with(OUT/'comparison.csv').open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=['kind','name','before','after','detail','evidence']);writer.writeheader();writer.writerows(rows)
    assert(OUT/'comparison.csv').stat().st_size<=1_000_000
    (OUT/'analysis.md').write_text('Generic finite-result lowering now composes with unused pointer inputs and restores source callback results at their actual providers; data-symbol binding compares complete LLVM storage types. **29 compiler controls**, the existing **8,192 host pairs**, and **8,770 separate native/eBPF KVM comparisons** pass. A census of all **15,341 compiled originals** finds nine providers; 11 paired relinks raise complete closures **3,235 → 3,244/20,965 (+9)** and admitted bodies **3,376 → 3,384 (+8)**, with no losses. Two component-link refusals remain. Raw: `results/p-finite-result-conventions-20261022/`. Upstream-stock admission remains open; Git publication is blocked by the existing index lock. [CSV](comparison.csv).\n')
    print(json.dumps(dict(rows=len(rows),bytes=(OUT/'comparison.csv').stat().st_size,closure_gain=9,compiler_controls=29,KVM_pairs=total)))
if __name__=='__main__':main()

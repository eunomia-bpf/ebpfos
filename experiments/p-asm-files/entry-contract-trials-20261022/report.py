#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Keep candidate load gains separate from deliverable compiler coverage."""
from pathlib import Path
import csv,gzip,json,re,subprocess
ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
NULL=ROOT/'results/p-late-null-object-20261021'
RESULT=ROOT/'results/p-unused-result-inputs-20261022'
def read(root,name):return json.loads((root/name).read_text())
def main():
    baseline=read(ROOT/'results/p-stack-aggregate-20261021','measurement-summary.json')['metrics']['after']
    assert baseline['closure_complete']==3233 and baseline['named']==3386
    assert len(read(NULL,'cohort-names.json'))==191
    assert len(read(RESULT,'cohort-names.json'))==54
    assert not (NULL/'census-before.tsv').read_bytes()
    assert not (RESULT/'census-before.tsv').read_bytes()
    null_census=list(csv.reader((NULL/'census-after.tsv').open(),delimiter='\t'))
    result_census=list(csv.reader((RESULT/'census-after.tsv').open(),delimiter='\t'))
    assert len(null_census)==3 and len(result_census)==8
    assert 'cases=152' in (NULL/'baseline-nonnull.log').read_text()
    assert (NULL/'candidate-nonnull-failure.log').read_text().strip()=='required memory mismatch late NULL observation actual=1'
    semantic=read(NULL,'semantic-control-commands.json');assert semantic[1]['rc']==0 and semantic[2]['rc']==12
    assert read(NULL,'fresh-receipts.json')['after']['complete_triplets']==3
    assert read(RESULT,'fresh-receipts.json')['after']['complete_triplets']==7
    candidate=read(RESULT,'measurement-summary.json')
    assert candidate['metrics']['before']['closure_complete']==3233
    assert candidate['metrics']['after']['closure_complete']==3240
    assert candidate['metrics']['after']['named']==3392
    assert not candidate['losses']
    # Both tested rules remain in their frozen /tmp source trees. No product
    # hunk is part of this analysis step or the publication path list.
    for raw in [NULL,RESULT]:
        for path,digest in read(raw,'owned-before.json').items():
            import hashlib
            assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest,('retained compiler changed',path)
    rows=[]
    def add(kind,name,before='',after='',detail='',evidence=''):
        rows.append(dict(kind=kind,name=name,before=before,after=after,detail=detail,evidence=evidence))
    for name,value in [('original_image_functions',20965),('compiled_originals',15341),('retained_complete_closures',3233),('retained_admitted_bodies',3386),('typed_pointer_call_stops',168),('scalar_dereference_stops',155),('nullable_pointer_stops',191)]:
        add('retained_image',name,value,value,'Neither candidate is installed.','results/p-stack-aggregate-20261021/after-image-state.json')
    add('retained_image','delivered_closure_gain',0,0)
    add('retained_image','delivered_admitted_body_gain',0,0)
    add('trial_scope','late_null','',191,'Largest nullable cluster; C++ scan of every retained compiled unit in this cluster.','results/p-late-null-object-20261021/units.tsv')
    add('trial_scope','fixed_results','',54,'All retained return-convention refusals; C++ scan of this cluster.','results/p-unused-result-inputs-20261022/units.tsv')
    add('source_semantics_control','existing_nonnull',152,'failed','The existing late NULL observation must remain nullable under null_pointer_is_valid. Candidate infers an object requirement from a dominating load; that fails the retained source control.','results/p-late-null-object-20261021/semantic-control-commands.json;results/p-late-null-object-20261021/candidate-nonnull-failure.log')
    add('trial_decision','late_null','','rejected','No change to the retained source rule, NULL permission, optimizer facts or verifier.','results/p-late-null-object-20261021/source/tools/componentizer/idioms/image_nonnull_arguments.h')
    add('trial_decision','fixed_results','','rejected','Direct result-selector encoding does not compose with function-table pointer-return prototypes. New link failures prevent delivery.','results/p-unused-result-inputs-20261022/after/verdicts.json')
    for row in null_census:
        ident,root,function,arg,extent=row
        add('late_null_census',root,0,1,json.dumps(dict(id=int(ident),function=function,argument=int(arg),bytes=int(extent))),'results/p-late-null-object-20261021/census-after.tsv')
    for ident,root,function,descriptor in result_census:
        add('fixed_result_census',root,0,1,json.dumps(dict(id=int(ident),function=function,descriptor=descriptor)),'results/p-unused-result-inputs-20261022/census-after.tsv')
    for name,raw,total,accepted in [('late_null',NULL,3,2),('fixed_results',RESULT,10,7)]:
        prefix=str(raw.relative_to(ROOT))
        before={x['function']:x for x in read(raw,'before/verdicts.json')}
        after={x['function']:x for x in read(raw,'after/verdicts.json')}
        assert len(before)==len(after)==total
        assert sum(x.get('rc')==0 for x in after.values())==accepted
        for arm,arm_rows in [('before',before),('after',after)]:
            for function,x in arm_rows.items():
                failure=''
                p=raw/arm/'link'/str(x['id'])/'compiled-dependencies.gz'
                if x['verification']=='link_failure'and p.exists():
                    text=gzip.decompress(p.read_bytes()).decode(errors='replace')
                    errors=[line for line in text.splitlines()if line.startswith('component unit ')]
                    failure=errors[-1]if errors else text.splitlines()[-1]
                detail={k:x.get(k)for k in ['id','verification','rc','stage','own_body_verdict','verifier_class','verifier_message','identical_reused']}
                detail['terminal_link_failure']=failure
                add('candidate_root',name+':'+arm+':'+function,'',x.get('rc',''),json.dumps(detail),prefix+'/'+arm+'/verdicts.json;'+prefix+'/'+arm+'/link/'+str(x['id']))
        add('fresh_KVM_load_records',name,'',read(raw,'fresh-receipts.json')['after']['complete_triplets'],'Load only; no native/eBPF execution comparison. Before records reuse exact retained load objects and field contracts.',prefix+'/fresh-receipts.json')
    b={x['function']:x for x in read(RESULT,'before/verdicts.json')};a={x['function']:x for x in read(RESULT,'after/verdicts.json')}
    for name in ['get_gate_vma','in_gate_area']:
        assert b[name]['verification']!='link_failure'and a[name]['verification']=='link_failure'
        assert 'component unit ABI mismatch: gate_vma_name'in a[name]['verifier_message']
        add('new_link_regression',name,b[name].get('rc'),a[name]['verification'],'Function-table declarations still require the original pointer-return prototype.','results/p-unused-result-inputs-20261022/after/verdicts.json')
    add('unaccepted_candidate_image','complete_closures',3233,3240,'Counterfactual candidate model only; not delivered because two existing root links regress.','results/p-unused-result-inputs-20261022/measurement-summary.json')
    add('unaccepted_candidate_image','admitted_bodies',3386,3392,'Standalone candidate verdicts do not establish compatibility of callable prototypes.','results/p-unused-result-inputs-20261022/measurement-summary.json')
    for name in candidate['gains']:
        add('unaccepted_candidate_closure',name,0,1,'No retained-image credit.','results/p-unused-result-inputs-20261022/after-image-state.json')
    add('execution_scope','differential_cases','',0,'No candidate is delivered; no native execution or kernel boot gain is claimed.')
    add('remaining_compiler_work','nullable_inputs','','open','Object requirements need valid source NULL permissions; preserve the existing late-observation and early-guard controls.')
    add('remaining_compiler_work','callable_results','','open','Propagate the logical and physical result conventions through function tables and their resolved callers; do not restore native implementations.')
    add('verifier_scope','configured_image','','Linux 7.1.8 #10','Canonical coverage retains legacy MAX_SUBPROGS=2048 versus upstream 256. Images and verifier budgets are unchanged; upstream-stock admission remains open.')
    add('publication','commit and push','','blocked','Existing .git/index.lock; AGENTS.md requires waiting and retrying. No lock removed.','results/p-unused-result-inputs-20261022/publication-final.log')
    with (OUT/'comparison.csv').open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=['kind','name','before','after','detail','evidence']);writer.writeheader();writer.writerows(rows)
    assert (OUT/'comparison.csv').stat().st_size<=1_000_000
    (OUT/'analysis.md').write_text('Two isolated compiler trials produce **no deliverable gain**: retained coverage stays **3,233 complete closures and 3,386 admitted bodies**. The C++ nullable-pointer scan covers 191 functions; its three candidates include two new KVM loads, but the rule fails the existing late-NULL source control. The 54-function result-convention scan finds eight candidates: seven candidate loads yield a modeled +7 complete closures, but two function-table links regress. Both rules remain uninstalled; ten fresh KVM load records are retained, with no differential-execution claim. Raw: `results/p-late-null-object-20261021/` and `results/p-unused-result-inputs-20261022/`. Source NULL permissions and callable result conventions remain open compiler work; kernel images and budgets are unchanged, and upstream-stock admission remains open. [CSV](comparison.csv).\n')
    print(json.dumps(dict(rows=len(rows),bytes=(OUT/'comparison.csv').stat().st_size,delivered_gain=0,fresh_KVM_load_records=10)))
if __name__=='__main__':main()

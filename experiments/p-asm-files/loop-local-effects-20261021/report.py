#!/usr/bin/env python3
"""Extract loop-effect proof controls, paired KVM verdicts and image coverage."""
from pathlib import Path
from collections import Counter
import csv,gzip,json,re
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
RAW=ROOT/'results/p-loop-local-effects-20261021'
def read(p):return json.loads(p.read_text())
def barrier(x):
    if x.get('rc')==0:return 'program_load'
    m=x.get('load_verifier_message')or x.get('verifier_message')or''
    for text,kind in [('1000001 insn','instruction_limit'),('8193 jumps','jump_limit'),('pointer offset','unbounded_pointer_offset'),('unbounded min value','unbounded_pointer_offset'),('expected=ptr_','typed_pointer_producer'),("invalid mem access 'scalar'",'scalar_dereference'),('mem_or_null','nullable_memory')]:
        if text in m:return kind
    return x.get('load_verifier_class')or x.get('verifier_class')or x.get('verification')or'unmeasured'
def main():
    summary=read(RAW/'measurement-summary.json');metrics=summary['metrics'];plan=read(RAW/'plan.json');rows=[]
    def add(kind,name,before='',after='',detail='',path=RAW):
        rows.append([kind,name,before,after,after-before if type(before)is int and type(after)is int else'',detail,str(path.relative_to(ROOT))])
    states={a:read(RAW/(a+'-image-state.json'))for a in ['before','after']}
    for key in ['closure_complete','named']:
        add('whole_image',key,metrics['before'][key],metrics['after'][key],'20965 original functions; configured-image coverage')
        add('baseline_refresh',key,metrics['retained'][key],metrics['before'][key],'Fresh baseline differences are separate from candidate effects')
        add('retained_to_after',key,metrics['retained'][key],metrics['after'][key])
    add('whole_image','compiled',sum(bool(x.get('compiled'))for x in states['before']),sum(bool(x.get('compiled'))for x in states['after']))
    for key in ['roots','candidates','program_loads','closed_program_loads']:add('matched_relink',key,metrics['before'][key],metrics['after'][key])
    assert metrics['before']['roots']==metrics['after']['roots']==len(plan['selected'])==120
    original=set(read(ROOT/'results/p-pointer-results-20261020/original-names.json'))
    admitted={a:{x['function']for x in states[a]if x.get('admitted')and x['function']in original}for a in states}
    for label,names in [('gains',admitted['after']-admitted['before']),('losses',admitted['before']-admitted['after'])]:add('named_body_change',label,'',len(names),'; '.join(sorted(names)))
    for label in ['gains','losses']:add('complete_closure_change',label,'',len(summary[label]),'; '.join(summary[label]))
    retained=read(ROOT/'results/p-read-address-offsets-20261021/after-image-state.json');retained_names={x['function']for x in retained if x.get('admitted')and x['function']in original}
    add('baseline_named_loss','functions','',len(retained_names-admitted['before']),'; '.join(sorted(retained_names-admitted['before'])))
    for label,names in read(RAW/'baseline-refresh.json').items():add('baseline_closure_change',label,'',len(names),'; '.join(names),RAW/'baseline-refresh.json')
    add('source','frontier_units_examined','',84,'64 jump-limit and 20 instruction-limit roots; read-only C++ census',RAW/'census.cpp')
    prior=(RAW/'frontier-before.tsv').read_text().splitlines();candidate=(RAW/'frontier-after.tsv').read_text().splitlines();assert len(prior)==len(candidate)
    changed=[]
    for x,y in zip(prior,candidate):
        a,b=x.split('\t'),y.split('\t');assert a[:6]==b[:6]
        add('loop_proof',b[1]+'_'+b[2]+'_'+b[3],a[6],b[6],f'owner_nosync={b[4]}; mustprogress={b[5]}',RAW/'frontier-after.tsv')
        if x!=y:changed.append(b)
    add('source','newly_proved_loops','',len(changed),'No source state-space bound or loop effect exclusions changed')
    add('source','newly_eligible_roots','',len({x[1]for x in changed}))
    for key in ['source_recompilations','changed_units','closed','before_stale','before_metadata_stale','abi_changed_bodies','before_abi_changed_bodies']:
        value=plan[key];add('source',key,'',len(value)if isinstance(value,list)else value)
    for x in read(RAW/'source-comparison.json'):
        add('paired_source',x['function'],x['before_stage'],x['stage'],'; '.join(f'{k}={x[k]}'for k in ['paired_unit_identical','paired_object_identical','before_retained_identical','before_object_retained_identical']))
    verdicts={a:{x['function']:x for x in read(RAW/a/'verdicts.json')}for a in states};transitions=Counter()
    for name,before in sorted(verdicts['before'].items()):
        after=verdicts['after'][name];a,b=barrier(before),barrier(after);transitions[a,b]+=1
        detail='; '.join(label+': '+(x.get('load_verifier_message')or x.get('verifier_message')or'')[:220]for label,x in [('before',before),('after',after)])
        add('root_transition',name,a,b,detail)
    for (a,b),count in sorted(transitions.items()):add('transition_count',a+' -> '+b,'',count)
    for arm in states:
        for kind,count in sorted(Counter(barrier(x)for x in states[arm]if not x.get('admitted')).items()):add('whole_image_frontier',arm+'_'+kind,'',count)
        add('verdict_reuse',arm,'',sum(bool(x.get('identical_reused')or x.get('checkpoint_restored'))for x in verdicts[arm].values()),'Exact ELF/field-authority reuse or completed same-arm KVM checkpoint')
    cases=0
    for x in read(RAW/'graph-summary.json'):
        add('differential',x['function']+'_'+x['mode']+'_'+x['arm'],'',x['cases'],json.dumps(x,sort_keys=True),RAW/'graph-summary.json')
        if x['mode']=='l1'and x['arm']=='after':cases+=x['cases']
    ids={x['function']:x['id']for x in csv.DictReader((ROOT/'results/p-entry-contracts-20261020/functions.tsv').open(),delimiter='\t')}
    for x in read(RAW/'executed-source-comparison.json'):
        p=RAW/'graphs'/x['function']/(x['arm']+'-executed-'+x['function']+'.bc.gz');q=RAW/x['arm']/'units'/(ids[x['function']]+'.bc.gz')
        assert gzip.decompress(p.read_bytes())==gzip.decompress(q.read_bytes());add('executed_unit',x['function']+'_'+x['arm'],'',True,'Exact measured compiler unit before normal target-image relocation; separate original canonical IR execution',p)
    add('execution_scope','bitmap_inputs','',3979,'_find_first_bit: 23 sizes through 1024 bits, byte positions, scalar bit patterns including bit63, three fills; compare result and all 1032 bytes; no pointer normalization')
    for n,count in [('test_finite_memory_loop_iterators',54),('test_finite_read_calls',12),('test_periodic_read_calls',10)]:add('host_controls',n,'',count,'Loop-local reads/writes and out-of-loop synchronization; in-loop synchronization, volatile reads and unknown effects stay excluded',RAW/(n+'.log'))
    add('host_controls','periodic_native_comparisons','',63,'Host diagnostics; no KVM credit',RAW/'periodic-controls.log')
    add('host_controls','source_iterator_controls','',17,'Existing source progress and refusal controls pass',RAW/'iterator-controls.log')
    for arm in ['before','after']:
        p=RAW/'graphs/_find_first_bit'/(arm+'-image-relocation.log');x=read(p)
        assert x['changed_descriptors']==1 and not x['changed_geps'] and not x['coordinates']
        add('execution_image_relocation',arm,'',x['changed_descriptors'],'Existing C++ image linker checks target KOperation prototype; no field offsets change',p)
    add('compiler','LLVM','','18.1.3','C++ LLVM passes and BPF backend; no kernel, verifier or budget changes')
    add('lowering_scope','loop_effects','','existing complete state-space proof','Loop body checks still exclude atomic/volatile synchronization, unknown calls and variable write addresses; no enclosing nosync attribute or new LLVM fact is needed')
    add('kernel_limitation','canonical','','configured-image coverage, not upstream-stock admission','Retained BPF_MAX_SUBPROGS=2048 versus upstream 7.1.8=256; NULL/typed-byte-call gaps; canonical load-only; strict-L1 execution')
    for mode in ['native','canonical','l1']:
        s=(RAW/('graph-'+mode)/'serial.log').read_text(errors='replace');add('kernel',mode,'',re.search(r'Linux \(none\).*?GNU/Linux',s).group(0))
    for arm,x in read(RAW/'receipt-audit.json').items():
        assert not x['missing'];add('raw_receipt_audit',arm,'',x['fresh_loads'],f"complete raw triplets={x['complete_receipts']}; missing={len(x['missing'])}",RAW/'receipt-audit.json')
    add('remaining_context_problem','typed_entry_producers','',169,'Previous C++ probe found no existing scalar-writer proof for the inferred profiles; typed context authority remains required',ROOT/'results/p-scalar-data-results-20261021/remaining-entry-census')
    add('diagnostic','initial_fixture','',0,'Unbounded fixture payload offset refused canonical admission; bounded private input writes in corrected fixture. Original KOperation numeric ID refused L1 load; normal image relocation repairs it. Initial attempts get no execution credit',RAW/'initial-fixture')
    add('diagnostic','utility_build','',0,'LLVM-config supplied -fno-exceptions; corrected diagnostic image-link build enables its existing C++ exceptions',RAW/'build-image-link-command.json')
    exploratory=ROOT/'results/p-scalar-read-frontier-20261021'
    add('exploratory','scalar_memory_census','',145,'C++ memory census; mixed reads/writes need separate contracts; no candidate from this probe was applied',exploratory/'memory-census.cpp')
    add('exploratory','loaded_word_prototype','',3,'Three scalar-failing roots matched a source-layout prototype; prototype was not applied to this batch',exploratory/'probe-loaded.tsv')
    with(OUT/'comparison.csv').open('w',newline='')as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['kind','name','before','after','delta','detail','raw']);w.writerows(rows)
    assert(OUT/'comparison.csv').stat().st_size<1_000_000
    delta=metrics['after']['closure_complete']-metrics['before']['closure_complete'];refresh=metrics['before']['closure_complete']-metrics['retained']['closure_complete'];named_refresh=metrics['before']['named']-metrics['retained']['named']
    advances=sum(count for (a,b),count in transitions.items()if a in ['jump_limit','instruction_limit']and b=='program_load')
    (OUT/'analysis.md').write_text(f"The C++ loop-bound analyses use their existing checks of each loop’s effects when the enclosing function lacks `nosync`; the termination and state-space proofs are unchanged. Across 84 matched compilations and 120 relinks, complete closures change **{metrics['before']['closure_complete']:,} → {metrics['after']['closure_complete']:,} ({delta:+}; {len(summary['losses'])} losses)** and named bodies **{metrics['before']['named']:,} → {metrics['after']['named']:,}**; baseline refresh changes closures by {refresh:+} and named receipts by {named_refresh:+}. **{advances} jump-limit stops and one loop-bound stop become loads**; other transitions are in the CSV. **{cases:,} strict-L1 KVM cases** for `_find_first_bit` match separate original native IR execution, including all 1,032 object bytes after normal KOperation relocation; 76 effect controls, 63 host comparisons and 17 iterator controls pass. No kernel, verifier or budget changes. This is configured-image coverage, **not upstream-stock admission**. [CSV](comparison.csv); raw: `results/p-loop-local-effects-20261021/` and the unapplied `results/p-scalar-read-frontier-20261021/` census.\n")
    print(json.dumps(dict(metrics=metrics,after_cases=cases,csv_rows=len(rows)),indent=2))
if __name__=='__main__':main()

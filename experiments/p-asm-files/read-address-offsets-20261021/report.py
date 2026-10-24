#!/usr/bin/env python3
"""Extract matched address lowering, KVM receipts and original-image coverage."""
from pathlib import Path
from collections import Counter
import csv,gzip,json,re
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
RAW=ROOT/'results/p-read-address-offsets-20261021'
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
    assert metrics['before']['roots']==metrics['after']['roots']==len(plan['selected'])==162
    original=set(read(ROOT/'results/p-pointer-results-20261020/original-names.json'))
    admitted={a:{x['function']for x in states[a]if x.get('admitted')and x['function']in original}for a in states}
    for label,names in [('gains',admitted['after']-admitted['before']),('losses',admitted['before']-admitted['after'])]:add('named_body_change',label,'',len(names),'; '.join(sorted(names)))
    for label in ['gains','losses']:add('complete_closure_change',label,'',len(summary[label]),'; '.join(summary[label]))
    retained=read(ROOT/'results/p-loop-guard-canonicalization-20261021/after-image-state.json');retained_names={x['function']for x in retained if x.get('admitted')and x['function']in original}
    add('baseline_named_loss','functions','',len(retained_names-admitted['before']),'; '.join(sorted(retained_names-admitted['before'])))
    add('source','compiled_units_examined','',15341,'Read-only C++ LLVM IR census',RAW/'census.cpp')
    census=[line.split('\t')for line in(RAW/'census.tsv').read_text().splitlines()]
    add('source','existing_reader_calls','',len(census),'156 original roots; only global-rooted integer round-trips into already checked readers')
    for n,owner,base,bits,alignment,vol,terms in census:add('read_site',n,'',owner,f'base={base}; width={bits}; alignment={alignment}; volatile={vol}; numeric_terms={terms}',RAW/'census.tsv')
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
        assert gzip.decompress(p.read_bytes())==gzip.decompress(q.read_bytes());add('executed_unit',x['function']+'_'+x['arm'],'',True,'Exact measured unit; separate original canonical IR execution; private scalar global state',p)
    add('execution_scope','private_global_inputs','',384,'arch_asym_cpu_priority: CPUs 0..7, 16 32-bit priorities, 3 padding fills; original __per_cpu_offset array stays zero; no live kernel global writes; 8 output bytes compared; no pointer normalization')
    for key,value in read(RAW/'host-controls/summary.json').items():add('host_controls',key,'',value,'Host diagnostics, not KVM execution',RAW/'host-controls')
    add('host_controls','packet_abi','',True,'Existing packet ABI suite passes',RAW/'packet-controls.log')
    add('host_controls','loop_effects','',True,'Existing callback controls include checked reads, volatile effects and 4096 ragged-loop comparisons',RAW/'loop-callback-controls.log')
    add('host_controls','geometric_bound_regression','',True,json.dumps(read(RAW/'bound-visibility-controls/summary.json')),RAW/'bound-visibility-controls')
    add('compiler','LLVM','','18.1.3','C++ LLVM passes and BPF backend; no kernel, verifier or budget changes')
    add('lowering_scope','relative_checked_reader','','base pointer plus numeric offset','Existing probe-only load, identical width/alignment/volatile; independently checked untrusted read-only global function; no new load selection or writable/trusted authority')
    add('kernel_limitation','canonical','','configured-image coverage, not upstream-stock admission','Retained BPF_MAX_SUBPROGS=2048 versus upstream 7.1.8=256; NULL/typed-byte-call gaps; canonical load-only; strict-L1 execution')
    for mode in ['native','canonical','l1']:
        s=(RAW/('graph-'+mode)/'serial.log').read_text(errors='replace');add('kernel',mode,'',re.search(r'Linux \(none\).*?GNU/Linux',s).group(0))
    for arm,x in read(RAW/'receipt-audit.json').items():
        assert not x['missing'];add('raw_receipt_audit',arm,'',x['fresh_loads'],f"complete raw triplets={x['complete_receipts']}; missing={len(x['missing'])}",RAW/'receipt-audit.json')
    add('remaining_context_problem','typed_entry_producers','',169,'Previous C++ probe found no existing scalar-writer proof for the inferred profiles; typed context authority remains required',ROOT/'results/p-scalar-data-results-20261021/remaining-entry-census')
    add('diagnostic','initial_fixtures_and_invocations','',0,'AS1 host fixture referenced wrong reader; callback test used wrong plugin path; loop regression initially used an already-fixed baseline. Corrected final suites pass; no failed-attempt execution credit')
    add('raw_retention','disk_placement','',True,json.dumps(read(RAW/'disk-placement.json')))
    with(OUT/'comparison.csv').open('w',newline='')as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['kind','name','before','after','delta','detail','raw']);w.writerows(rows)
    assert(OUT/'comparison.csv').stat().st_size<1_000_000
    delta=metrics['after']['closure_complete']-metrics['before']['closure_complete'];refresh=metrics['before']['closure_complete']-metrics['retained']['closure_complete'];gains=transitions['unbounded_pointer_offset','program_load']
    (OUT/'analysis.md').write_text(f"The C++ compiler passes a global base and numeric offset separately to existing checked readers; each reader computes the same address and preserves load width, alignment and volatility. Across 156 matched compilations and 162 relinks, complete closures change **{metrics['before']['closure_complete']:,} → {metrics['after']['closure_complete']:,} ({delta:+}; {len(summary['losses'])} losses)** and named bodies **{metrics['before']['named']:,} → {metrics['after']['named']:,}**; baseline refresh changes closures by {refresh:+} and retires three unmatched named-body receipts. **{gains} pointer-offset stops become loads**; remaining transitions and stale receipts are in the CSV. **{cases} strict-L1 KVM cases** for `arch_asym_cpu_priority` match separate original native IR execution on private scalar state, including all eight observed bytes; 3,900 host address comparisons and existing ABI/loop controls pass. No kernel, verifier, budget or authority changes. This is configured-image coverage, **not upstream-stock admission**. [CSV](comparison.csv); raw: `results/p-read-address-offsets-20261021/`.\n")
    print(json.dumps(dict(metrics=metrics,after_cases=cases,csv_rows=len(rows)),indent=2))
if __name__=='__main__':main()

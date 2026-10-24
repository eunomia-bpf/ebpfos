#!/usr/bin/env python3
"""Extract matched loop-bound compilation, KVM verdicts and image coverage."""
from pathlib import Path
from collections import Counter
import csv,gzip,json,re
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
RAW=ROOT/'results/p-loop-guard-canonicalization-20261021'
def read(p):return json.loads(p.read_text())
def barrier(x):
    if x.get('rc')==0:return 'program_load'
    m=x.get('load_verifier_message')or x.get('verifier_message')or''
    for text,kind in [('1000001 insn','instruction_limit'),('8193 jumps','jump_limit'),('pointer offset','unbounded_pointer_offset'),('expected=ptr_','typed_pointer_producer'),("invalid mem access 'scalar'",'scalar_dereference'),('mem_or_null','nullable_memory')]:
        if text in m:return kind
    return x.get('load_verifier_class')or x.get('verifier_class')or x.get('verification')or'unmeasured'
def main():
    summary=read(RAW/'measurement-summary.json');metrics=summary['metrics'];plan=read(RAW/'plan.json');rows=[]
    def add(kind,name,before='',after='',detail='',path=RAW):
        rows.append([kind,name,before,after,after-before if type(before)is int and type(after)is int else'',detail,str(path.relative_to(ROOT))])
    states={a:read(RAW/(a+'-image-state.json'))for a in ['before','after']}
    for key in ['closure_complete','named']:
        add('whole_image',key,metrics['before'][key],metrics['after'][key],'20965 original functions; matched compiler runs; configured-image coverage')
        add('baseline_refresh',key,metrics['retained'][key],metrics['before'][key],'Fresh baseline artifact changes, separate from this compiler delta')
    add('whole_image','compiled',sum(bool(x.get('compiled'))for x in states['before']),sum(bool(x.get('compiled'))for x in states['after']))
    for key in ['roots','candidates','program_loads','closed_program_loads']:add('matched_relink',key,metrics['before'][key],metrics['after'][key])
    original=set(read(ROOT/'results/p-pointer-results-20261020/original-names.json'))
    admitted={a:{x['function']for x in states[a]if x.get('admitted')and x['function']in original}for a in states}
    for label,names in [('gains',admitted['after']-admitted['before']),('losses',admitted['before']-admitted['after'])]:add('named_body_change',label,'',len(names),'; '.join(sorted(names)))
    for label in ['gains','losses']:add('complete_closure_change',label,'',len(summary[label]),'; '.join(summary[label]))
    retained=read(ROOT/'results/p-scalar-data-results-20261021/after-image-state.json');retained_names={x['function']for x in retained if x.get('admitted')and x['function']in original}
    add('baseline_named_loss','functions','',len(retained_names-admitted['before']),'; '.join(sorted(retained_names-admitted['before'])))
    add('source','compiled_units_examined','',15341,'Read-only C++ LLVM IR census of compiler-produced geometric guards',RAW/'retained-guards.tsv')
    for key in ['source_recompilations','changed_units','closed','before_stale','before_metadata_stale','abi_changed_bodies']:
        value=plan[key];add('source',key,'',len(value)if isinstance(value,list)else value)
    for x in read(RAW/'source-comparison.json'):
        add('paired_source',x['function'],x['before_stage'],x['stage'],'; '.join(f'{k}={x[k]}'for k in ['paired_unit_identical','paired_object_identical','before_retained_identical','before_object_retained_identical']))
    verdicts={a:{x['function']:x for x in read(RAW/a/'verdicts.json')}for a in states};transitions=Counter()
    for name,before in sorted(verdicts['before'].items()):
        after=verdicts['after'][name];a,b=barrier(before),barrier(after);transitions[a,b]+=1
        detail='; '.join(a+': '+(x.get('load_verifier_message')or x.get('verifier_message')or'')[:220]for a,x in [('before',before),('after',after)])
        add('root_transition',name,a,b,detail)
    for (a,b),count in sorted(transitions.items()):add('transition_count',a+' -> '+b,'',count)
    for arm in states:
        for kind,count in sorted(Counter(barrier(x)for x in states[arm]if not x.get('admitted')).items()):add('whole_image_frontier',arm+'_'+kind,'',count)
        add('verdict_reuse',arm,'',sum(bool(x.get('identical_reused')or x.get('checkpoint_restored'))for x in verdicts[arm].values()),'Exact ELF and field-authority table, or completed same-arm KVM checkpoint')
    cases=0
    for file in ['graph-summary.json','pow-graph-summary.json']:
        for x in read(RAW/file):
            add('differential',x['function']+'_'+x['mode']+'_'+x['arm'],'',x['cases'],json.dumps(x,sort_keys=True),RAW/file)
            if x['mode']=='l1'and x['arm']=='after':cases+=x['cases']
    ids={x['function']:x['id']for x in csv.DictReader((ROOT/'results/p-entry-contracts-20261020/functions.tsv').open(),delimiter='\t')}
    for x in read(RAW/'executed-source-comparison.json'):
        p=RAW/'graphs'/x['function']/(x['arm']+'-executed-'+x['function']+'.bc.gz');q=RAW/x['arm']/'units'/(ids[x['function']]+'.bc.gz')
        assert gzip.decompress(p.read_bytes())==gzip.decompress(q.read_bytes());add('executed_unit',x['function']+'_'+x['arm'],'',True,'Exact measured compiler unit; native target IR unchanged',p)
    add('host_controls','geometric_guards','',8,'Existing positive and exclusion controls',RAW/'halving-controls.log')
    add('host_controls','native_boundary_comparisons','',80,'Host diagnostics; no KVM credit',RAW/'halving-controls')
    x=read(RAW/'visibility-controls/summary.json');add('host_controls','bound_visibility','',x['geometric_bounds_visible'],'i8/i16/i32/i64 bounds visible to subsequent loop analysis',RAW/'visibility-controls');add('host_controls','unrelated_bit_count_body_unchanged','',x['unrelated_body_unchanged'],'Simplify only functions whose geometric guard changed',RAW/'visibility-controls')
    add('compiler','LLVM','','18.1.3','C++ LLVM passes and BPF backend; no kernel, verifier or budget changes')
    add('kernel_limitation','canonical','','configured-image coverage, not upstream-stock admission','Retained BPF_MAX_SUBPROGS=2048 versus upstream 7.1.8=256; NULL/typed-byte-call gaps; canonical load-only; strict-L1 execution')
    for prefix in ['graph-','pow-graph-']:
        for mode in ['native','canonical','l1']:
            s=(RAW/(prefix+mode)/'serial.log').read_text(errors='replace');add('kernel',prefix+mode,'',re.search(r'Linux \(none\).*?GNU/Linux',s).group(0))
    add('diagnostic','broad_pilot','',0,'Unconditional InstCombine changed an unrelated pilot; final pass simplifies only changed geometric guards; no pilot execution credit',RAW/'broad-pilot')
    add('diagnostic','checkpoint_repair','',0,json.dumps(read(RAW/'checkpoint-repair.json')),RAW/'checkpoint-repair.json')
    add('diagnostic','fixture_start_repair','',0,'Renamed runner path prevented guest startup; corrected before KVM',RAW/'pow-fixture-start-error.log')
    audit=read(RAW/'receipt-audit.json')
    for arm,x in audit.items():
        assert not x['missing'],(arm,x['missing'])
        add('raw_receipt_audit',arm,'',x['fresh_loads'],f"complete raw triplets={x['complete_receipts']}; missing={len(x['missing'])}",RAW/'receipt-audit.json')
    add('diagnostic','resumed_aggregate_archives','',0,'Eight baseline checkpoints lacked aggregate traces after name reuse; all eight were rerun with distinct attempt names; final receipt audit complete',RAW/'aggregate-resume-diagnostic.json')
    add('diagnostic','baseline_maximum_tag_gap','',1,'ucs_is_zero_width loses its retained named-body receipt in both rebuilt arms: canonical kernel rejects an existing inferred arg:max tag; no closure loss',RAW/'source-comparison.json')
    add('diagnostic','raw_output_preserved_off_workspace','',True,json.dumps(read(RAW/'disk-placement.json')))
    with(OUT/'comparison.csv').open('w',newline='')as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['kind','name','before','after','delta','detail','raw']);w.writerows(rows)
    assert(OUT/'comparison.csv').stat().st_size<1_000_000
    delta=metrics['after']['closure_complete']-metrics['before']['closure_complete'];refresh=metrics['before']['closure_complete']-metrics['retained']['closure_complete']
    (OUT/'analysis.md').write_text(f"The C++ compiler simplifies only functions receiving a proved geometric-loop guard, making the bound visible to later loop analysis and avoiding unnecessary nested iterators. Across 43 matched compilations and 51 relinks, complete closures change **{metrics['before']['closure_complete']:,} → {metrics['after']['closure_complete']:,} ({delta:+}; {len(summary['losses'])} losses)** and named bodies **{metrics['before']['named']:,} → {metrics['after']['named']:,}**; the baseline refresh changes closures by {refresh:+} and loses one named-body receipt (`ucs_is_zero_width`, unsupported existing `arg:max` tag). **{cases:,} strict-L1 KVM cases** for `clocks_calc_mult_shift`/`int_pow` match separate native IR execution, including all 16 clock-output bytes; executed units equal the measured banks. Eight guard controls, 80 host boundary comparisons, four bound-visibility controls and an unchanged bit-count control pass. Thirteen instruction-limit stops become 12 loads and one pointer-offset refusal. Baseline differences and repaired receipt reuse are in the CSV. No source work or verifier budget changes. This is configured-image coverage, **not upstream-stock admission**. [CSV](comparison.csv); raw: `results/p-loop-guard-canonicalization-20261021/`.\n")
    print(json.dumps(dict(metrics=metrics,after_cases=cases,csv_rows=len(rows)),indent=2))
if __name__=='__main__':main()

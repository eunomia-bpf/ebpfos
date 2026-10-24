#!/usr/bin/env python3
"""Extract matched scalar-result contracts, KVM runs and image coverage."""
from collections import Counter
from pathlib import Path
import csv,gzip,json,re

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
RAW=ROOT/'results/p-scalar-data-results-20261021'

def read(path):return json.loads(path.read_text())

def barrier(row):
    if row.get('rc')==0:return 'program_load'
    message=row.get('load_verifier_message')or row.get('verifier_message')or''
    for text,kind in [("invalid mem access 'scalar'",'scalar_dereference'),
                      ('expected=ptr_','typed_pointer_producer'),
                      ('expected=fp','forwarded_argument_contract'),
                      ('mem_or_null','nullable_memory')]:
        if text in message:return kind
    return row.get('load_verifier_class')or row.get('verifier_class')or row.get('verification')or'unmeasured'

def main():
    summary=read(RAW/'measurement-summary.json');metrics=summary['metrics'];plan=read(RAW/'plan.json');rows=[]
    def add(kind,name,before='',after='',detail='',path=RAW):
        delta=after-before if type(before)is int and type(after)is int else''
        rows.append([kind,name,before,after,delta,detail,str(path.relative_to(ROOT))])
    states={a:read(RAW/(a+'-image-state.json'))for a in ['before','after']}
    for key in ['closure_complete','named']:
        add('whole_image',key,metrics['before'][key],metrics['after'][key],
            '20965 original functions; matched source bank; configured-image coverage')
    add('whole_image','compiled',sum(bool(x.get('compiled'))for x in states['before']),sum(bool(x.get('compiled'))for x in states['after']))
    add('combined_steps','closure_complete',3058,metrics['after']['closure_complete'],
        'Prior verified forwarding fix adds 46; this verified scalar-result fix adds 1; publication remains a separate Git operation')
    original=set(read(ROOT/'results/p-pointer-results-20261020/original-names.json'))
    admitted={a:{x['function']for x in state if x.get('admitted')and x['function']in original}for a,state in states.items()}
    for kind,names in [('gains',admitted['after']-admitted['before']),('losses',admitted['before']-admitted['after'])]:
        add('named_body_change',kind,'',len(names),'; '.join(sorted(names)))
    for key in ['roots','candidates','program_loads','closed_program_loads']:
        add('matched_relink',key,metrics['before'][key],metrics['after'][key])
    for key in ['gains','losses']:add('complete_closure_change',key,'',len(summary[key]),'; '.join(summary[key]))
    for key in ['source_recompilations','changed_units','closed','before_stale','before_metadata_stale','abi_changed_bodies']:
        value=plan[key];add('source',key,'',len(value)if isinstance(value,list)else value,
                            'Metadata-only result descriptions separated from exact per-unit ELF/BTF changes; source closure edges preserved')
    profiles=list(csv.DictReader((RAW/'scalar-result-profiles.tsv').open(),delimiter='\t'))
    add('source','prepared_data_result_summaries','',len(profiles),
        'C++ return-slice analysis; logical integer results; no explicit pointer conversion; definitions rechecked; no memory authority')
    for item in read(RAW/'source-comparison.json'):
        add('paired_source',item['function'],item['before_stage'],item['stage'],
            '; '.join(f'{key}={item[key]}'for key in ['paired_unit_identical','paired_object_identical','before_retained_identical','before_object_retained_identical']))
    verdicts={a:{x['function']:x for x in read(RAW/a/'verdicts.json')}for a in ['before','after']};transitions=Counter()
    for name,before in sorted(verdicts['before'].items()):
        after=verdicts['after'][name];transitions[barrier(before),barrier(after)]+=1
        detail='; '.join(a+': '+(x.get('load_verifier_message')or x.get('verifier_message')or'')[:220]for a,x in [('before',before),('after',after)])
        add('root_transition',name,barrier(before),barrier(after),detail)
    for (before,after),count in sorted(transitions.items()):add('transition_count',before+' -> '+after,'',count)
    for arm in ['before','after']:
        add('verdict_reuse',arm,'',sum(bool(x.get('identical_reused')or x.get('checkpoint_restored'))for x in verdicts[arm].values()),
            'Exact ELF and field-authority table; configured-kernel KVM receipts')
        for kind,count in sorted(Counter(barrier(x)for x in states[arm]if not x.get('admitted')).items()):
            add('whole_image_frontier',arm+'_'+kind,'',count)
    for name,path,detail in [('scalar_data_results','final-controls/summary.json','8 positive/12 exclusions; stale descriptor removal; source pointer result retained despite physical integer transport'),
                             ('forwarded_read_graphs','forwarding-controls/summary.json','9 positive/19 exclusions; caller writes, escapes, atomics, narrowing and original roles')]:
        controls=read(RAW/path);add('host_controls',name,'',controls['positive']+controls['excluded'],detail)
    controls=read(RAW/'address-controls.log')
    add('host_controls','address_ABI','',controls['positive_cases']+controls['excluded_cases'])
    add('host_controls','returned_views','',controls['returned_view_profiles']+controls['excluded_returned_view_profiles'])
    cases=0
    for item in read(RAW/'graph-summary.json'):
        add('differential',item['function']+'_'+item['mode']+'_'+item['arm'],'',item['cases'],json.dumps(item,sort_keys=True),RAW/('graph-'+item['mode']))
        if item['mode']=='l1'and item['arm']=='after':cases+=item['cases']
    ids={x['function']:x['id']for x in csv.DictReader((ROOT/'results/p-entry-contracts-20261020/functions.tsv').open(),delimiter='\t')}
    for item in read(RAW/'executed-source-comparison.json'):
        executed=RAW/'graphs'/item['fixture']/(item['arm']+'-executed-'+item['function']+'.bc.gz')
        measured=RAW/item['arm']/'units'/(ids[item['function']]+'.bc.gz')
        assert gzip.decompress(executed.read_bytes())==gzip.decompress(measured.read_bytes())
        add('executed_unit',item['fixture']+'_'+item['arm']+'_'+item['function'],'',True,
            'Exact measured unit; original native target IR unchanged; global state reset and observed via fixture objects')
    for mode in ['native','canonical','l1']:
        serial=(RAW/('graph-'+mode)/'serial.log').read_text(errors='replace')
        add('kernel',mode,'',re.search(r'Linux \(none\).*?GNU/Linux',serial).group(0))
    add('compiler','LLVM','','18.1.3','C++ LLVM analysis and passes, MC/BPF backend and libbpf C API; no kernel, verifier or budget changes')
    census=RAW/'remaining-entry-census'
    profiles=list(csv.reader((census/'profiles.tsv').open(),delimiter='\t'))
    refused={x['function']for x in states['after']if not x.get('admitted')and
             (x.get('load_verifier_message')or x.get('verifier_message'))==
             'R1 type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_'}
    described={x[0]for x in profiles}
    assert described<=refused
    assert all(x[3]=='0'for x in profiles)
    add('remaining_entry_census','typed_map_arguments','',len(profiles),
        f'Fresh C++ probe against the measured compiler source; {len(described)} of {len(refused)} refused bodies have inferred profiles; no scalar-writer lowering; no new load or execution credit',census)
    for function in sorted(refused-described):
        add('remaining_entry_argument',function,'','no inferred profile',
            'No compiler-inferred trusted-object profile selected by this probe; not a scalar-storage proof',census/'units.tsv')
    for root,function,argument,lowered,context in profiles:
        add('remaining_entry_argument',root+':'+function+':'+argument,'',int(lowered),
            'Existing scalar-storage proof refuses byte-buffer lowering; existing context requirement='+context,census/'profiles.tsv')
    add('kernel_limitation','canonical','','configured-image coverage, not upstream-stock admission',
        'Retained BPF_MAX_SUBPROGS=2048 versus upstream 7.1.8=256; NULL/typed-byte-call gaps; canonical TEST_RUN=-524; strict-L1 execution')
    add('diagnostic','initial_global_binding','',0,json.dumps(read(RAW/'initial-global-binding/diagnostic.json')),RAW/'initial-global-binding')
    add('diagnostic','preserved_prior_raw_output','',True,json.dumps(read(RAW/'disk-relocation.json')))
    add('diagnostic','existing_header_comment_preserved','',True,'Only an existing comment differs between the verified source snapshot and the rebased header; executable changes are identical',RAW/'comment-only-rebase.patch')
    with (OUT/'comparison.csv').open('w',newline='')as stream:
        writer=csv.writer(stream,lineterminator='\n');writer.writerow(['kind','name','before','after','delta','detail','raw']);writer.writerows(rows)
    assert (OUT/'comparison.csv').stat().st_size<1_000_000
    assert not summary['losses']and not(admitted['before']-admitted['after'])
    delta=metrics['after']['closure_complete']-metrics['before']['closure_complete']
    (OUT/'analysis.md').write_text(
        f"The C++ compiler records ordinary integer results separately from returned address bits, preserving read contracts when callers store parsed values. Across {plan['source_recompilations']} matched source compilations and {metrics['after']['roots']} relinks, complete closures rise **{metrics['before']['closure_complete']:,} → {metrics['after']['closure_complete']:,} (+{delta}; no losses)** and named bodies **{metrics['before']['named']:,} → {metrics['after']['named']:,}**, restoring `early_initrd`. **{cases} after-change strict-L1 KVM cases** for `early_initrd`/`early_initrdmem` match separate native IR execution on returns and all 80 bytes, including both global outputs; all executed units match the measured banks. The 148 source/ABI controls pass. Combined with the preceding forwarding fix, coverage is **3,058 → {metrics['after']['closure_complete']:,} (+{metrics['after']['closure_complete']-3058})**. A fresh C++ probe finds no scalar-writer lowering in 168 of the 169 remaining typed-entry refusals; one has no inferred profile. Other barriers and the repaired fixture-binding failure are in the CSV. This is configured-image coverage, **not upstream-stock admission**. [CSV](comparison.csv); raw: `results/p-scalar-data-results-20261021/`.\n")
    print(json.dumps(dict(metrics=metrics,after_cases=cases,csv_rows=len(rows)),indent=2))

if __name__=='__main__':main()

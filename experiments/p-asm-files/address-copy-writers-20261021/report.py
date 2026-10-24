#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import csv
import json
import collections
import gzip

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RAW = ROOT/'results/p-address-copy-writers-20261021'
def read(path):
    return json.loads(path.read_text())

def main():
    summary = read(RAW/'measurement-summary.json')
    metrics = summary['metrics']
    rows = []
    def add(kind, name, before='', after='', detail='', path=RAW):
        delta = after-before if type(before) is int and type(after) is int else ''
        rows.append([kind, name, before, after, delta, detail, str(path.relative_to(ROOT))])
    states = {arm:read(RAW/(arm+'-image-state.json')) for arm in ['before','after']}
    for name in ['closure_complete', 'named']:
        add('whole_image', name, metrics['before'][name], metrics['after'][name])
        add('baseline_refresh', name, metrics['retained'][name], metrics['before'][name])
    add('whole_image', 'original_functions', 20965, 20965)
    add('whole_image', 'compiled', sum(bool(x.get('compiled')) for x in states['before']),
        sum(bool(x.get('compiled')) for x in states['after']))
    for name in ['roots','candidates','program_loads','closed_program_loads']:
        add('matched_relink', name, metrics['before'][name], metrics['after'][name])
    for name in sorted(set(metrics['before']['stops'])|set(metrics['after']['stops'])):
        add('matched_barrier', name, metrics['before']['stops'].get(name,0),
            metrics['after']['stops'].get(name,0))
    for label in ['gains','losses']:
        add('complete_closure_change',label,'',len(summary[label]),'; '.join(summary[label]))
    verdicts = {arm:{x['id']:x for x in read(RAW/arm/'verdicts.json')} for arm in ['before','after']}
    for ident, before in verdicts['before'].items():
        after = verdicts['after'][ident]
        message = lambda x:x.get('load_verifier_message')or x.get('verifier_message')or x.get('compiler_message')or''
        add('root_verdict', before['function'], before.get('rc',before['verification']),
            after.get('rc',after['verification']), message(before)+' -> '+message(after),RAW/'after/verdicts.json')
        a,b=[RAW/arm/'load-objects'/(str(ident)+'.o.gz')for arm in ['before','after']]
        if a.exists() and b.exists():
            add('linked_object_changed',before['function'],'',int(gzip.decompress(a.read_bytes())!=gzip.decompress(b.read_bytes())),path=b)
    for arm in ['before','after']:
        counts=collections.Counter(x.get('load_verifier_message')or x.get('verifier_message')or'' for x in states[arm] if not x.get('admitted'))
        for name, match in [
            ('R1_map_value_expected_typed',lambda m:m=='R1 type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_'),
            ('all_expected_typed',lambda m:'expected=ptr_, trusted_ptr_, rcu_ptr_'in m),
            ('scalar_dereference',lambda m:"invalid mem access 'scalar'"in m),
            ('nullable_memory',lambda m:'mem_or_null'in m),
            ('8193_jumps',lambda m:'8193 jumps is too complex'in m),
            ('pointer_result',lambda m:'R0'in m and 'map_value'in m)]:
            add('frontier_'+arm,name,'',sum(v for m,v in counts.items()if match(m)),
                'Typed object producers and execution context remain open; no read/write authority was invented',RAW/(arm+'-image-state.json'))
    for record in read(RAW/'graph-summary.json'):
        add('KVM_observation',record['mode']+'_'+record['arm'],'',record['cases'],json.dumps(record,sort_keys=True),RAW/('graph-'+record['mode'])/'verdicts.json')
    add('native_oracle','unique_cases','',1779,'Unmodified canonical callback-list IR, run separately in Linux KVM',RAW/'graph-native/verdicts.json')
    for name in ['rcu_cblist_dequeue','rcu_cblist_flush_enqueue']:
        for count in range(3):
            label=name+'_'+str(count);amount=512 if name=='rcu_cblist_dequeue' else 81
            add('KVM_input',label,'',amount,'Empty/singleton/two-node lists; dequeue uses eight fills per object; flush uses three fills per object with the optional third argument NULL',RAW/'graphs'/label/'schema.json')
            add('native_oracle',label+'_unchanged','',1,'llvm-diff before native compilation; all 56/80 private bytes; declared graph pointers and the dequeue return are normalized',RAW/'graphs'/label/'native-unchanged.log')
            for arm in ['before','after']:
                ident=next(x['id']for x in states[arm]if x['function']==name)
                executed=RAW/'graphs'/label/(arm+'-executed-'+name+'.bc.gz')
                assert gzip.decompress(executed.read_bytes())==gzip.decompress((RAW/arm/'units'/(str(ident)+'.bc.gz')).read_bytes())
                add('executed_unit_matches_bank',label+'_'+arm,'',1,path=executed)
    controls=read(RAW/'controls-final/summary.json')
    assert controls['controls']==140 and controls['new_address_copy_profiles']==5
    for name,value in controls.items():add('IR_controls',name,'',value,path=RAW/'controls-final/summary.json')
    context_controls=read(RAW/'context-controls-final/summary.json')
    assert context_controls['controls']==9
    for name,value in context_controls.items():add('context_controls',name,'',value,path=RAW/'context-controls-final/summary.json')
    plan=read(RAW/'plan.json')
    for name in ['source_recompilations','changed_units','selected','closed','before_stale','before_metadata_stale','abi_changed_bodies','before_abi_changed_bodies','context_functions','context_roots']:
        value=plan[name];add('source',name,'',len(value)if isinstance(value,list)else value,path=RAW/'plan.json')
    for record in read(RAW/'source-comparison.json'):
        add('paired_compilation',record['function'],record['before_stage'],record['stage'],json.dumps(record,sort_keys=True),RAW/'source-comparison.json')
    a=[line.split('\t')for line in(RAW/'before.tsv').read_text().splitlines()]
    b=[line.split('\t')for line in(RAW/'after.tsv').read_text().splitlines()]
    assert len(a)==len(b)==454
    add('C++_census','typed_roots','',207,path=RAW/'units.tsv')
    add('C++_census','pointer_arguments','',len(a),path=RAW/'census.cpp')
    assert sum(x[4]=='0'and y[4]=='1'for x,y in zip(a,b))==19
    add('C++_census','new_record_proofs','',19,'Complete mutable unowned slots and the existing closed address-copy graph; no new source origins or pointee capabilities',RAW/'after.tsv')
    for x,y in zip(a,b):
        if x!=y:add('record_proof',x[0]+':'+x[1]+':'+x[2],int(x[4]),int(y[4]),'required_object='+y[5]+'; source='+y[-1],RAW/'after.tsv')
    context_before=(RAW/'context-before.tsv').read_text().splitlines();context_after=(RAW/'context-final.tsv').read_text().splitlines()
    assert len(context_before)==len(context_after)==4527
    assert len((RAW/'context-units.tsv').read_text().splitlines())==15750
    add('C++_context_census','bank_unit_files','',15750,'Includes compiler-generated unit roots; not the original-image function count',RAW/'context-units.tsv')
    add('C++_context_census','typed_definitions','',4527,path=RAW/'context-census.cpp')
    context=read(RAW/'context-changes.json');assert len(context)==108
    add('C++_context_census','potential_private_functions','',108,'Only private members with checked actual-call contracts can change linkage; public entries and exports remain independently checked',RAW/'context-changes.json')
    for x in context:add('potential_context_change',x['root']+':'+x['function'],x['before'],x['after'],'local='+str(x['local']),RAW/'context-changes.json')
    transitions=read(RAW/'typed-transitions.json');assert len(transitions)==28
    for record in transitions:add('typed_transition',record['function'],record['before'],record['after']or'no detailed verifier diagnostic','rc='+str(record['rc'])+'; barrier='+str(record['barrier']),RAW/'typed-transitions.json')
    for name,count in collections.Counter(x['barrier']for x in transitions).items():add('typed_next_barrier',name,'',count,path=RAW/'typed-transitions.json')
    for count in range(3):
        label='rcu_cblist_flush_enqueue_'+str(count)
        for mode in ['canonical','l1']:
            initial=read(RAW/('initial-graph-'+mode)/'verdicts.json')
            final=read(RAW/('graph-'+mode)/'verdicts.json')
            assert initial[label+'-before']==0 and initial[label+'-after']==6 and final[label+'-after']==0
            add('recovered_graph_regression',label+'_'+mode,initial[label+'-after'],final[label+'-after'],'The remaining NULL-observing typed writer must keep real caller verification after other arguments become byte-memory contracts',RAW/('initial-graph-'+mode)/(label+'-after.verifier'))
    for arm in ['before','after']:
        x=verdicts[arm][next(i for i,v in verdicts[arm].items()if v['function']=='rcu_cblist_flush_enqueue')]
        add('independent_public_entry',arm,'',x.get('rc'),'The native write argument still lacks an independent writable contract; the successful private NULL-call fixtures do not establish that public interface',RAW/arm/'verdicts.json')
    for x in read(RAW/'disk-placement.json'):add('storage_relocation',x['path'],'',x['bytes'],'Derived image-state table retained at '+x['stored']+'; unchanged bytes and logical path; not filesystem-wide reclaimed space',RAW/'disk-placement.json')
    add('retained_diagnostic','context_census_build','','MemoryBufferRef required','Corrected LLVM reader API call before running either census',RAW/'context-census-build-before.log')
    add('retained_diagnostic','expanded_source_plan','','generated helper name','Generated bounded-step helpers map through their original source owners; original M2 closure edges remain intact',RAW/'plan-final.log')
    audit=read(RAW/'receipt-audit.json')
    for arm, record in audit.items():
        assert not record['missing']
        add('load_receipts',arm,'',record['complete_receipts'],'Raw json/verifier/libbpf triplets; final identical object reuse points to these retained receipts',RAW/'receipt-audit.json')
    add('compiler','LLVM','','18.1.3','C++ scalar-record proof accepts closed address copies into complete unowned slots; existing source and destination checks remain; private NULL-observing writers retain caller verification')
    add('verifier','configured_image','','Linux 7.1.8+','Canonical image retains MAX_SUBPROGS=2048 versus upstream 256; configured coverage is not upstream-stock admission')
    add('execution','canonical','','load_only','Strict-L1 image executes eBPF; original native IR runs separately',RAW/'graph-summary.json')
    add('unchanged','kernel_verifier_budgets','','yes','No kernel, verifier, budget or bytecode rewriting changes; the new proof adds no pointee capability')
    with (OUT/'comparison.csv').open('w',newline='') as output:
        writer=csv.writer(output);writer.writerow(['kind','name','before','after','delta','detail','raw']);writer.writerows(rows)
    (OUT/'analysis.md').write_text(
        'C++ record lowering now permits closed address copies in complete unowned slots and checks private writers that test NULL in their callers. **207 paired compilations/318 relinks** reduce typed-pointer stops **207 → 179**: fifteen load; thirteen hit later barriers. Complete closures **3,207 → 3,222 (+15; no losses or baseline gain)**; named bodies **3,378 (+17)**. **1,779 strict-L1 KVM cases** match separate original native IR, including 56/80 private bytes with declared pointers/results normalized; flush uses a NULL third argument. The initial enqueue regression is fixed and retained. **149 controls pass; 71 fresh receipts are complete.** No verifier/budget changes; configured coverage is **not upstream-stock admission**. [CSV](comparison.csv); raw: `results/p-address-copy-writers-20261021/`.\n')
    assert (OUT/'comparison.csv').stat().st_size<1000000
    print(len(rows),'CSV rows')
if __name__=='__main__':
    main()

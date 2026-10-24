#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import csv
import json
import collections
import gzip

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RAW = ROOT/'results/p-record-writer-views-20261021'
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
    add('native_oracle','cases','',10506,'Unmodified canonical IR, run separately in Linux KVM',RAW/'graph-native/verdicts.json')
    for name,amount in [('__kfifo_skip_r',2730),('perf_event__header_size',7776)]:
        add('KVM_input',name,'',amount,'FIFO: two record widths, thirteen offsets, seven masks, five byte patterns, three fills; perf: 32 formats, 27 sample masks, three sibling counts, three fill pairs',RAW/'graphs'/name/'schema.json')
        add('native_oracle',name+'_unchanged','',1,'llvm-diff before native compilation; return and all 88/2608 private bytes; only the declared data/group_leader private link is normalized',RAW/'graphs'/name/'native-unchanged.log')
        for arm in ['before','after']:
            ident=next(x['id']for x in states[arm]if x['function']==name)
            executed=RAW/'graphs'/name/(arm+'-executed-'+name+'.bc.gz')
            assert gzip.decompress(executed.read_bytes())==gzip.decompress((RAW/arm/'units'/(str(ident)+'.bc.gz')).read_bytes())
            add('executed_unit_matches_bank',name+'_'+arm,'',1,path=executed)
    controls=read(RAW/'controls/summary.json')
    assert controls['controls']==132 and controls['new_checked_read_profiles']==3
    for name,value in controls.items():add('IR_controls',name,'',value,path=RAW/'controls/summary.json')
    assert '4 optional writers / 11 exclusions passed' in (RAW/'optional-controls-retry.log').read_text()
    add('IR_controls','optional_writer_regressions','',15,path=RAW/'optional-controls-retry.log')
    plan=read(RAW/'plan.json')
    for name in ['source_recompilations','changed_units','selected','closed','before_stale','before_metadata_stale','abi_changed_bodies','before_abi_changed_bodies']:
        value=plan[name];add('source',name,'',len(value)if isinstance(value,list)else value,path=RAW/'plan.json')
    for record in read(RAW/'source-comparison.json'):
        add('paired_compilation',record['function'],record['before_stage'],record['stage'],json.dumps(record,sort_keys=True),RAW/'source-comparison.json')
    a=[line.split('\t')for line in(RAW/'census.tsv').read_text().splitlines()]
    b=[line.split('\t')for line in(RAW/'prototype.tsv').read_text().splitlines()]
    assert len(a)==len(b)==483
    add('C++_census','typed_roots','',231,'Retained frontier before refreshing the same input artifacts',RAW/'units.tsv')
    add('C++_census','pointer_arguments','',len(a),path=RAW/'census.cpp')
    add('C++_census','new_strict_record_proofs','',sum(x[4]=='0'and y[4]=='1'for x,y in zip(a,b)),'Complete source record, unowned full-width address slot and closed checked-read graph; every scalar write still checked',RAW/'prototype.tsv')
    for x,y in zip(a,b):
        if x!=y:add('record_proof',x[0]+':'+x[1]+':'+x[2],int(x[4]),int(y[4]),'required_object='+y[5]+'; source='+y[-1],RAW/'prototype.tsv')
    site=collections.Counter(line.split('\t')[3]for line in(RAW/'refusals.log').read_text().splitlines()if line.startswith('REFUSE\t'))
    for name,count in site.items():add('diagnostic_refusal_site',name,'',count,'Occurrences, including intermediate checks; not a count of distinct functions',RAW/'refusals.log')
    transitions=read(RAW/'typed-transitions.json');assert len(transitions)==21
    for record in transitions:add('typed_transition',record['function'],record['before'],record['after']or'loaded','rc='+str(record['rc'])+'; barrier='+str(record['barrier']),RAW/'typed-transitions.json')
    for name,count in collections.Counter(x['barrier']or'admitted'for x in transitions).items():add('typed_next_barrier',name,'',count,path=RAW/'typed-transitions.json')
    for arm,path in [('retained',ROOT/'results/p-header-loop-exits-20261021/after-image-state.json'),('before',RAW/'before-image-state.json'),('after',RAW/'after-image-state.json')]:
        count=sum(not x.get('admitted')and'expected=ptr_, trusted_ptr_, rcu_ptr_'in(x.get('load_verifier_message')or x.get('verifier_message')or'')for x in read(path))
        add('typed_frontier',arm,'',count,'Retained 231 -> fresh baseline 228 -> candidate 207; baseline classification refresh changes no closure count',path)
    add('retained_diagnostic','initial_control_linker','',0,'Initial replay used the copied baseline binary before the candidate linker finished building; final controls use the rebuilt linker',RAW/'existing-controls/after-profiles.json')
    add('retained_diagnostic','fixture_preparation','','NameError','Initial fixture orchestration omitted its wk import; corrected before any KVM claim',RAW/'prepare-graphs.log')
    add('retained_diagnostic','optional_control_include','','missing bpf/btf.h','Initial frozen test lacked its external kernel header path; retry uses the pinned kernel include tree',RAW/'optional-controls.log')
    audit=read(RAW/'receipt-audit.json')
    for arm, record in audit.items():
        assert not record['missing']
        add('load_receipts',arm,'',record['complete_receipts'],'Raw json/verifier/libbpf triplets; final identical object reuse points to these retained receipts',RAW/'receipt-audit.json')
    add('compiler','LLVM','','18.1.3','C++ complete-record scalar storage proof composes closed checked pointer reads with unowned address slots; normal read lowering emits the same checked readers')
    add('verifier','configured_image','','Linux 7.1.8+','Canonical image retains MAX_SUBPROGS=2048 versus upstream 256; configured coverage is not upstream-stock admission')
    add('execution','canonical','','load_only','Strict-L1 image executes eBPF; original native IR runs separately',RAW/'graph-summary.json')
    add('unchanged','kernel_verifier_budgets','','yes','No kernel, verifier, budget or bytecode rewriting changes; the new proof adds no pointee capability')
    with (OUT/'comparison.csv').open('w',newline='') as output:
        writer=csv.writer(output);writer.writerow(['kind','name','before','after','delta','detail','raw']);writer.writerows(rows)
    (OUT/'analysis.md').write_text(
        'C++ record-argument lowering now composes complete unowned address fields with the existing checked-read graph, retaining full-object and scalar-write checks. **231 paired compilations/246 relinks** reduce matched typed-pointer stops **228 → 207**: eight admit; thirteen reach seven pointer, two offset, two jump-complexity, one loop and one return barrier. Complete closures rise **3,199 → 3,207 (+8; no losses or baseline closure gain)**; named bodies become **3,361 (+8)**. Baseline refresh reclassifies three of the retained 231 typed stops. **10,506 strict-L1 KVM cases** for FIFO skipping and perf-event header calculation match original Linux IR run separately, including all 88/2,608 private bytes after normalizing one declared link per fixture. All 147 compiler controls pass; all 150 fresh load receipts are complete. No verifier/budget changes; configured coverage is **not upstream-stock admission**. [CSV](comparison.csv); raw: `results/p-record-writer-views-20261021/`.\n')
    assert (OUT/'comparison.csv').stat().st_size<1000000
    print(len(rows),'CSV rows')
if __name__=='__main__':
    main()

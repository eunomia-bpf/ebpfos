#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import csv
import json
import collections
import gzip

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RAW = ROOT/'results/p-header-loop-exits-20261021'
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
    add('native_oracle','cases','',5940,'Unmodified canonical groups_search IR, run separately in Linux KVM',RAW/'graph-native/verdicts.json')
    add('KVM_input','private_object_bytes','',264,'Twelve sizes, five bases, eleven search indices, three key deltas and three fills; all source accesses stay within the private group_info object',RAW/'graphs/groups_search/schema.json')
    add('native_oracle','function_body_unchanged','',1,'llvm-diff before native compilation; integer return and all 264 object bytes; no address normalization',RAW/'graphs/groups_search/native-unchanged.log')
    for arm in ['before','after']:
        ident=next(x['id']for x in states[arm]if x['function']=='groups_search')
        executed=RAW/'graphs/groups_search'/(arm+'-executed-groups_search.bc.gz')
        assert gzip.decompress(executed.read_bytes())==gzip.decompress((RAW/arm/'units'/(str(ident)+'.bc.gz')).read_bytes())
        add('executed_unit_matches_bank',arm,'',1,path=executed)
    controls=read(RAW/'controls-final/summary.json')
    for arm,counts in controls['counts'].items():
        for name,count in counts.items():add('IR_iterator_count_'+arm,name,'',count,path=RAW/'controls-final/summary.json')
    assert controls['native']=='cases=115588 balanced=1\n'
    add('host_diagnostic','source_vs_before_vs_after','',115588,'All 65536 modular scans and 50052 binary searches match original execution; iterator lifetimes balance; host diagnostic only',RAW/'controls-final/summary.json')
    add('IR_controls','exclusions','',controls['exclusions'],'Volatile loads, missing source progress and exits that do not dominate the latch stay excluded',RAW/'controls-final/summary.json')
    assert 'COMPLETED,54,errors,0' in (RAW/'finite-controls.log').read_text()
    add('IR_controls','finite_memory_regressions','',54,path=RAW/'finite-controls.log')
    assert 'source_bound_controls=17 errors=0' in (RAW/'source-iterator-controls.log').read_text()
    add('IR_controls','source_iterator_regressions','',17,path=RAW/'source-iterator-controls.log')
    plan=read(RAW/'plan.json')
    for name in ['source_recompilations','changed_units','selected','closed','before_stale','before_metadata_stale','abi_changed_bodies','before_abi_changed_bodies']:
        value=plan[name];add('source',name,'',len(value)if isinstance(value,list)else value,path=RAW/'plan.json')
    for record in read(RAW/'source-comparison.json'):
        add('paired_compilation',record['function'],record['before_stage'],record['stage'],json.dumps(record,sort_keys=True),RAW/'source-comparison.json')
    census=[line.split('\t')for line in(RAW/'census.tsv').read_text().splitlines()]
    add('C++_census','source_loops','',len(census),'Read-only LLVM loop/MC-independent IR census of the 113 refused own bodies',RAW/'census.cpp')
    add('C++_census','new_unconditional_latches','',sum(x[5]=='unconditional'and x[6]=='1'and x[4]!='refused'for x in census),path=RAW/'census.tsv')
    for x in read(RAW/'initial-after/verdicts.json'):
        if x['function']in plan['changed_units']:
            add('initial_prototype_failure',x['function'],'',x.get('rc'),'KVM rejected double cleanup with expected initialized iter_num; original source exit and PHI values must be captured before lowering children',RAW/'initial-after/kvm')
    add('retained_host_failure','PHI_lookup','','SIGABRT','Initial control found an old latch-only PHI lookup; corrected to use the selected source exit values',RAW/'controls/after-lower.log')
    add('retained_host_failure','insufficient_nested_fixture','','assertion','Initial C search compiled to one natural loop; replaced by explicit nested LLVM fixture',RAW/'controls-fixed.log')
    audit=read(RAW/'receipt-audit.json')
    for arm, record in audit.items():
        assert not record['missing']
        add('load_receipts',arm,'',record['complete_receipts'],'Raw json/verifier/libbpf triplets; final identical object reuse points to these retained receipts',RAW/'receipt-audit.json')
    add('compiler','LLVM','','18.1.3','C++ source-loop lowering supports an unconditional latch with a dominating source exit; existing finite-state/effect/progress proofs unchanged')
    add('verifier','configured_image','','Linux 7.1.8+','Canonical image retains MAX_SUBPROGS=2048 versus upstream 256; configured coverage is not upstream-stock admission')
    add('execution','canonical','','load_only','Strict-L1 image executes the eBPF; native Linux runs separately',RAW/'graph-summary.json')
    add('unchanged','kernel_verifier_budgets','','yes','No kernel, verifier, budget or bytecode rewriting changes')
    with (OUT/'comparison.csv').open('w',newline='') as output:
        writer=csv.writer(output);writer.writerow(['kind','name','before','after','delta','detail','raw']);writer.writerows(rows)
    (OUT/'analysis.md').write_text(
        'C++ loop lowering now handles unconditional backedges with a dominating exit, retaining the original exit values before nested cleanup is inserted. **113 paired compilations/195 relinks** raise complete closures **3,195 → 3,199 (+4; no losses)**: `groups_search`, `in_group_p`, `in_egroup_p` and `vfsgid_in_group_p` move from one infinite-loop and three jump-complexity refusals to loads. Refreshing older artifacts separately adds **8** closures over the retained **3,187** baseline; named bodies become **3,353 (+3 matched, +8 refresh)**. **5,940 strict-L1 KVM cases** match original Linux IR run separately, including returns and all 264 private bytes; 115,588 host comparisons and 71 existing controls pass. All 188 fresh final load receipts are complete. Initial cleanup/PHI failures are retained. The largest typed-pointer class remains open (231 stops). No verifier/budget changes; configured coverage is **not upstream-stock admission**. [CSV](comparison.csv); raw: `results/p-header-loop-exits-20261021/`.\n')
    assert (OUT/'comparison.csv').stat().st_size<1000000
    print(len(rows),'CSV rows')
if __name__=='__main__':
    main()

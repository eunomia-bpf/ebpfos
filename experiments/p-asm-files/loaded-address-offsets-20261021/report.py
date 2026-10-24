#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import csv
import json
import collections
import gzip

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RAW = ROOT/'results/p-loaded-address-offsets-20261021'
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
    add('native_oracle','cases','',6480,'Unmodified canonical screen_glyph IR, run separately in Linux KVM',RAW/'graph-native/verdicts.json')
    add('KVM_input','objects','',2,'832-byte vc_data and 64-byte screen; nine offsets, eight masks, ten first-word values, three screen fills, three record fills',RAW/'graphs/screen_glyph/schema.json')
    add('native_oracle','function_body_unchanged','',1,'llvm-diff before native compilation; return and 896 object bytes; only the declared vc_visible_origin word is normalized',RAW/'graphs/screen_glyph/native-unchanged.log')
    for arm in ['before','after']:
        ident=next(x['id']for x in states[arm]if x['function']=='screen_glyph')
        executed=RAW/'graphs/screen_glyph'/(arm+'-executed-screen_glyph.bc.gz')
        assert gzip.decompress(executed.read_bytes())==gzip.decompress((RAW/arm/'units'/(str(ident)+'.bc.gz')).read_bytes())
        add('executed_unit_matches_bank',arm,'',1,path=executed)
    controls=read(RAW/'guard-controls/summary.json')
    for name,count in controls.items():add('IR_controls',name,'',count,path=RAW/'guard-controls/summary.json')
    add('IR_controls','existing_word_cases','',12,'Volatile source loads, scalar users and exclusions remain unchanged and lowering is idempotent',RAW/'existing-controls/summary.json')
    for record in read(RAW/'guard-recompile-comparison.json'):
        assert record['identical']
        add('final_guard',record['function']+'_'+record['artifact'],'',1,'Final address-space exclusion leaves measured units and objects identical',RAW/'guard-recompile-comparison.json')
    plan=read(RAW/'plan.json')
    for name in ['source_recompilations','changed_units','selected','closed','before_stale','abi_changed_bodies','before_abi_changed_bodies']:
        value=plan[name];add('source',name,'',len(value)if isinstance(value,list)else value,path=RAW/'plan.json')
    for record in read(RAW/'source-comparison.json'):
        add('paired_compilation',record['function'],record['before_stage'],record['stage'],json.dumps(record,sort_keys=True),RAW/'source-comparison.json')
    typed=ROOT/'results/p-entry-storage-frontier-20261021'
    prototype=ROOT/'results/p-checked-record-readers-20261021'
    before=[line.rstrip().split('\t')for line in(typed/'before.tsv').read_text().splitlines()]
    after=[line.rstrip().split('\t')for line in(prototype/'after.tsv').read_text().splitlines()]
    assert before==after
    add('largest_typed_class','roots','',230,'All registers with expected typed-pointer refusals',typed/'units.tsv')
    add('largest_typed_class','pointer_arguments','',len(before),'Read-only C++ census of actual compiled bodies',typed/'census.cpp')
    add('largest_typed_class','inferred_record_arguments','',sum(x[3]=='1'and x[6]=='1'for x in before),path=typed/'before.tsv')
    add('unapplied_prototype','additional_scalar_writer_proofs',0,0,'Recognizing already checked readers adds no eligible writer in this census; diagnostic remains unapplied',prototype/'after.tsv')
    add('unapplied_prototype','source','','C++',path=prototype/'writer-prototype.h')
    audit=read(RAW/'receipt-audit.json')
    for arm, record in audit.items():
        assert not record['missing']
        add('load_receipts',arm,'',record['complete_receipts'],'Raw json/verifier/libbpf triplets; final identical object reuse points to these retained receipts',RAW/'receipt-audit.json')
    add('compiler','LLVM','','18.1.3','C++ LLVM read lowering; genuine integer displacements and recovered source layouts; actual read graph remains closed')
    add('verifier','configured_image','','Linux 7.1.8+','Canonical image retains MAX_SUBPROGS=2048 versus upstream 256; configured coverage is not upstream-stock admission')
    add('execution','canonical','','load_only','Strict-L1 image executes the eBPF; native Linux is a separate oracle',RAW/'graph-summary.json')
    add('unchanged','kernel_verifier_budgets','','yes','No kernel, verifier, budget or bytecode rewriting changes')
    with (OUT/'comparison.csv').open('w',newline='') as output:
        writer=csv.writer(output);writer.writerow(['kind','name','before','after','delta','detail','raw']);writer.writerows(rows)
    (OUT/'analysis.md').write_text(
        'C++ read lowering preserves genuine integer offsets and recovers complete address cells through existing inferred read profiles. **145 matched compilations/158 relinks** change complete closures **3,186 → 3,187 (+1; no losses)** and named bodies **3,340 → 3,342**, with no baseline refresh. `screen_glyph` admits; `get_work_pool` and `rb_next_postorder` move from scalar-address to loop-bound refusals. **6,480 strict-L1 KVM cases** match original Linux IR run separately, including returns and 896 object bytes with one declared address word normalized; 37 IR controls pass. The largest typed-pointer class remains open; its reader/writer prototype adds no eligible records. No verifier/budget changes; configured coverage is **not upstream-stock admission**. [CSV](comparison.csv); raw: `results/p-loaded-address-offsets-20261021/`, `results/p-entry-storage-frontier-20261021/`, `results/p-checked-record-readers-20261021/`.\n')
    assert (OUT/'comparison.csv').stat().st_size<1000000
    print(len(rows),'CSV rows')
if __name__=='__main__':
    main()

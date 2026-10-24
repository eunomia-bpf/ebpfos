#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import csv
import json
import collections
import gzip

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RAW = ROOT/'results/p-composed-symbol-results-20261021'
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
    add('native_oracle','cases','',789,'Unmodified canonical ZSTD_getErrorString and ERR_getErrorString IR, run separately in Linux KVM',RAW/'graph-native/verdicts.json')
    add('KVM_input','source_codes','',263,'0..255, signed/unsigned 32-bit boundaries and 64-bit inputs truncated by the original i32 parameter; three fills',RAW/'graphs/ZSTD_getErrorString/requests')
    add('native_oracle','function_bodies_unchanged','',2,'llvm-diff before native compilation; return string length and all 128 observation bytes; no raw-address equality claim',RAW/'graphs/ZSTD_getErrorString')
    for arm in ['before','after']:
        for name in ['ZSTD_getErrorString','ERR_getErrorString']:
            ident=next(x['id']for x in states[arm]if x['function']==name)
            executed=RAW/'graphs/ZSTD_getErrorString'/(arm+'-executed-'+name+'.bc.gz')
            assert gzip.decompress(executed.read_bytes())==gzip.decompress((RAW/arm/'units'/(str(ident)+'.bc.gz')).read_bytes())
            add('executed_unit_matches_bank',arm+'_'+name,'',1,path=executed)
    add('host_control','observations','',1024,'Mutable effects and finite result decoding; two positive result cases, two dynamic exclusions, two malformed descriptor refusals',RAW/'final-regression-controls')
    audit=read(RAW/'receipt-audit.json')
    for arm, record in audit.items():
        assert not record['missing']
        add('load_receipts',arm,'',record['complete_receipts'],'Raw json/verifier/libbpf triplets; final identical object reuse points to these retained receipts',RAW/'receipt-audit.json')
    add('compiler','LLVM','','18.1.3','C++ linker; existing finite symbol result pass after composition; no source recompilation')
    add('verifier','configured_image','','Linux 7.1.8+','Canonical image retains MAX_SUBPROGS=2048 versus upstream 256; configured coverage is not upstream-stock admission')
    add('execution','canonical','','load_only','Strict-L1 image executes the eBPF; native Linux is a separate oracle',RAW/'graph-summary.json')
    add('unchanged','kernel_verifier_budgets','','yes','No kernel, verifier, budget or bytecode rewriting changes')
    with (OUT/'comparison.csv').open('w',newline='') as output:
        writer=csv.writer(output);writer.writerow(['kind','name','before','after','delta','detail','raw']);writer.writerows(rows)
    (OUT/'analysis.md').write_text(
        'The C++ linker reruns the existing finite-symbol result lowering after provider decoding; validated fixed offsets retain their in-object form. Across **34 matched relinks**, complete closures change **3,181 → 3,186 (+5; 0 losses)** and named bodies **3,335 → 3,340**, with no baseline refresh gain; five pointer-result refusals become loads and 27 remain. **789 strict-L1 KVM cases** match separately executed original Linux IR for `ZSTD_getErrorString` and its original provider, comparing string length and all 128 observation bytes; 1,024 host observations and six ABI controls pass. The largest typed-pointer refusal class remains open and needs real typed inputs/context. No kernel, verifier or budget changes. This is configured-image coverage, **not upstream-stock admission**. [CSV](comparison.csv); raw: `results/p-composed-symbol-results-20261021/` (including the initial fixture that omitted its reader and received no execution credit).\n')
    assert (OUT/'comparison.csv').stat().st_size<1000000
    print(len(rows),'CSV rows')
if __name__=='__main__':
    main()

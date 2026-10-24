#!/usr/bin/env python3
"""Extract fixed-pointer loop-state census, paired coverage and KVM results."""
from pathlib import Path
import collections
import csv
import json
import re
import sys
ROOT=Path(__file__).resolve().parents[3]
RAW=ROOT/'results/p-pointer-state-loops-20261022'
OUT=Path(__file__).resolve().parent
rows=[]
def add(kind,function='',before='',after='',detail='',evidence=''):
    rows.append(dict(kind=kind,function=function,before=before,after=after,detail=detail,evidence=evidence))
summary=json.loads((RAW/'measurement-summary.json').read_text())
for key in ['closure_complete','named']:
    add('whole_image',key,summary['metrics']['before'][key],summary['metrics']['after'][key],evidence='measurement-summary.json')
    add('baseline_refresh',key,summary['metrics']['retained'][key],summary['metrics']['before'][key])
add('whole_image','compiled_units',15341,15341,'20,965 original image functions')
add('compiler_rule',detail='Count complete 64-bit integral pointer values stored in fixed cells as source loop state; preserve actual stores, source exits, pointer contracts and verifier budgets. No volatile/atomic/variable-address writes or opaque calls.')
for x in csv.DictReader((RAW/'frontier-before.csv').open()):
    add('before_closed_source_frontier',x['function'],after=x['after'],evidence='frontier-before.csv')
events=json.loads((RAW/'census-events.json').read_text())
assert len(events)==14 and len({x['function']for x in events})==13
add('census','units_read',after=sum(len((RAW/('bank-'+str(i)+'.tsv')).read_text().splitlines())for i in range(4)),detail='Read-only C++ LLVM IR census')
for x in events:
    add('new_source_loop_state',x['function'],x['before_bits'],x['after_bits'],f"unit={x['id']} header={x['header']} source_exit={x['exit']}",'census-events.json')
paired={arm:{x['function']:x for x in json.loads((RAW/arm/'verdicts.json').read_text())}for arm in ['before','after']}
assert len(paired['before'])==len(paired['after'])==49
for name in sorted(paired['before']):
    a,b=paired['before'][name],paired['after'][name]
    add('paired_root',name,a.get('load_verifier_message')or a.get('verifier_message')or a['verification'],b.get('load_verifier_message')or b.get('verifier_message')or b['verification'],evidence='after/verdicts.json')
add('paired_relinks',after=49,detail='48 loadable objects per arm; one actual link refusal retained')
for arm,expected in [('before',44),('after',14)]:
    count=len(list((RAW/arm/'partial').glob('*.json')));assert count==expected
    add('fresh_kvm_loads',arm,after=count,detail='Includes the two after-change pilot loads; reuse requires identical ELF and field authority',evidence='verify-full.log')
    for stop,count in summary['metrics'][arm]['stops'].items():add('paired_first_stop',stop,after=count,detail=arm)
for kind,names in json.loads((RAW/'evidence-delta.json').read_text()).items():
    add('evidence_delta_count',kind,after=len(names))
    for name in names:add(kind,name,evidence='evidence-delta.json')
controls=(RAW/'controls.log').read_text().splitlines()
assert controls[-1]=='COMPLETED,61,errors,0'
for line in controls:
    if not line.startswith('COMPLETED,'):
        pieces=line.split(',');assert pieces[-1]=='1'
        add('compiler_control',pieces[0],after=pieces[1],detail='pass',evidence='controls.log')
add('compiler_controls',after=61,detail='Seven additional pointer-cell controls plus existing loop/effect/import controls; separate finite model diagnostics included')
comparisons=[]
for prefix in ['graph-pointer-state','graph-linfo']:
    for x in json.loads((RAW/(prefix+'-summary.json')).read_text()):
        x['raw_execution_folder']=prefix+'-'+x['mode'];comparisons.append(x)
(RAW/'differential-summary.json').write_text(json.dumps(comparisons,indent=2))
count=0
for x in comparisons:
    if x['cases']:
        assert x['arm']=='after'and x['return_and_all_bytes_equal']and x['internal_pointer_slots_normalized']
        count+=x['cases']
    add('native_bpf_comparison'if x['cases']else'fixture_load',x['function'],after=x['cases'],detail=json.dumps(x,sort_keys=True),evidence=x['raw_execution_folder']+'/'+x['function']+'-'+x['arm']+'.execution')
assert count==12288
add('native_bpf_cases',after=count,detail='Three original Linux functions; native runs separately; returns and every object byte equal after declared private pointer slots are normalized')
add('differential_scope',detail='4,096 cases per function. Zero/space prefixes of lengths 0..40 with varied tails; BTF file paths, mixed whitespace source lines and line numbers. Finite tests, no unbounded proof; real source stores retained.')
for x in json.loads((RAW/'installed-integration.json').read_text()):
    assert x['linked_bitcode_identical'];add('installed_compiler',x['fixture'],after=True,evidence='installed-integration.json')
add('excluded_host_orchestration','prepare_before_linker_ready',after='failed',detail='Preparation retried after build completion; no KVM credit',evidence='prepare-before-linker-ready.log')
add('excluded_host_orchestration','stale_fixture_names',after='failed',detail='Before-fixture preparation now reads actual execution names; no KVM credit',evidence='prepare-before-stale-names.log')
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from native_dependencies import ebpf_callees
state=json.loads((RAW/'after-image-state.json').read_text())
graph={x['function']:x for x in csv.DictReader((ROOT/'results/p-entry-contracts-20261020/functions.tsv').open(),delimiter='\t')}
closed={x['function']for x in state if x['compiled']}
while True:
    available={n for n in closed if n in graph and set(ebpf_callees(graph[n]))<=closed}
    if available==closed:break
    closed=available
frontier=collections.Counter()
for x in state:
    if x['function']not in closed or x['admitted']:continue
    message=x.get('load_verifier_message')or x.get('verifier_message')or 'no recorded diagnostic ('+x.get('verification','unknown')+')'
    frontier[re.sub(r'\b\d+\b','N',re.sub(r'R\d+','R',message))]+=1
for stop,n in frontier.most_common(20):add('after_closed_source_frontier',stop,after=n)
add('open_problem','pointer_context',detail='Remaining scalar dereferences and typed-pointer entry mismatches need actual source pointer/context contracts; cardinality grants no dereference or store capability')
add('open_problem','retry_loops',detail='Externally changing polling, atomic retries and synchronization remain excluded; no work caps or invented completion')
add('coverage_kernel','Linux 7.1.8 #10',detail='Canonical image retains legacy MAX_SUBPROGS=2048 versus upstream 256; upstream-stock admission remains open',evidence='graph-pointer-state-canonical/serial.log')
add('execution_kernel','Linux 7.1.8 #6',detail='Actual BPF execution; native Linux #10 runs separately; execution image differs from source build',evidence='graph-linfo-l1/serial.log')
add('git_publication',after='blocked',detail='Existing empty .git/index.lock; never removed; one separate commit/push queued for this verified step')
with (OUT/'comparison.csv').open('w',newline='')as f:
    writer=csv.DictWriter(f,fieldnames=['kind','function','before','after','detail','evidence']);writer.writeheader();writer.writerows(rows)
assert (OUT/'comparison.csv').stat().st_size<=1_000_000
(OUT/'analysis.md').write_text('Finite-loop analysis now counts fixed cells holding 64-bit integral pointers as source state, preserving actual stores, exits and pointer-authority checks. A C++ census finds **14 affected loops in 13 functions**. **49 paired relinks and 58 fresh KVM loads gain 3 complete closures and 3 admitted bodies: 3,233 closures, 3,399 bodies, 15,341/20,965 compiled units**, with no losses or baseline corrections. **61 compiler controls and 12,288 separate native/eBPF KVM comparisons** pass across all three gained functions, including updated pointer cells and all object bytes; delivered compiler output matches. Scalar dereferences, typed entry contexts and externally changing retry loops remain open. Coverage uses Linux 7.1.8 #10’s legacy subprogram limit; execution uses #6 with a separate native Linux oracle, so upstream-stock admission remains open. Raw: `results/p-pointer-state-loops-20261022/`. The existing git index lock blocks commit/push. [CSV](comparison.csv).\n')
print(len(rows),'rows,',(OUT/'comparison.csv').stat().st_size,'bytes')

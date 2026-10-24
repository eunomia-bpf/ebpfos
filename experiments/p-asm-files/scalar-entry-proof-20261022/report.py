#!/usr/bin/env python3
"""Extract scalar-entry contract removal, paired admission and real execution."""
from pathlib import Path
import collections
import csv
import json
import re
import sys
ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/p-scalar-entry-proof-20261022'
OUT = Path(__file__).resolve().parent
rows = []
def add(kind, function='', before='', after='', detail='', evidence=''):
    rows.append(dict(kind=kind, function=function, before=before, after=after, detail=detail, evidence=evidence))
summary = json.loads((RAW / 'measurement-summary.json').read_text())
for key in ['closure_complete', 'named']:
    add('whole_image', key, summary['metrics']['before'][key], summary['metrics']['after'][key], evidence='measurement-summary.json')
    add('baseline_refresh', key, summary['metrics']['retained'][key], summary['metrics']['before'][key])
add('whole_image', 'compiled_units', 15341, 15341, '20,965 original image functions')
add('contract', 'inferred_scalar_max', detail='Remove only exact inferred scalar BTF arg:max annotations; retain source facts, instructions, pointer tags and types. Ordinary verifier starts from full scalar state.')
paired = {arm: {x['function']: x for x in json.loads((RAW / arm / 'verdicts.json').read_text())} for arm in ['before', 'after']}
assert len(paired['before']) == len(paired['after']) == 76
for name in sorted(paired['before']):
    a, b = paired['before'][name], paired['after'][name]
    add('paired_root', name, a.get('load_verifier_message') or a.get('verifier_message') or a['verification'], b.get('load_verifier_message') or b.get('verifier_message') or b['verification'], evidence='after/verdicts.json')
add('paired_relinks', after=76)
for arm, fresh, reused in [('before',38,38),('after',71,5)]:
    assert len(list((RAW / arm / 'partial').glob('*.json'))) == fresh
    add('fresh_kvm_loads', arm, after=fresh, detail=f'{reused} exact ELF/authority pairs reused', evidence='verify.log')
    for stop, count in summary['metrics'][arm]['stops'].items():
        add('paired_first_stop', stop, after=count, detail=arm)
for kind, names in json.loads((RAW / 'evidence-delta.json').read_text()).items():
    add('evidence_delta_count',kind,after=len(names))
    for name in names:
        add(kind,name,evidence='evidence-delta.json')
identity = json.loads((RAW / 'code-identity.json').read_text())
assert len(identity)==76 and all(x['source_text_equal'] for x in identity)
for x in identity:
    add('source_text_identity',str(x['id']),after=True,detail='changed executable sections='+','.join(x['changed_sections']),evidence='code-identity.json')
add('entry_harness', detail='Synthetic syscall entry guards change where scalar max preconditions cease to be required; entire ELF identity is not claimed.')
events = json.loads((RAW / 'census-events.json').read_text())
assert len(events)==49 and len({x['id'] for x in events})==39
add('scalar_tag_census','units_read',after=len((RAW/'bank.tsv').read_text().splitlines()))
for x in events:
    add('inferred_scalar_tag',x['function'],after=x['maximum'],detail=f"unit={x['id']} argument={x['argument']}",evidence='census-events.json')
controls = (RAW/'controls.log').read_text()
for line in controls.splitlines():
    if line.endswith(',pass'): add('compiler_control',line.split(',')[0],after='pass',evidence='controls.log')
assert controls.count(',pass')==11
add('compiler_controls',after=11,detail='Instruction/type/source-fact/pointer-tag preservation, unchanged excluded cases and idempotence')
comparisons=json.loads((RAW/'graph-ioperm-summary.json').read_text())
after_cases=before_cases=0
for x in comparisons:
    if x['cases']:
        assert x['return_and_all_bytes_equal']
        if x['arm']=='after': after_cases+=x['cases']
        else: before_cases+=x['cases']
    add('native_bpf_comparison' if x['cases'] else 'fixture_load',x['function'],after=x['cases'],detail=json.dumps(x,sort_keys=True),evidence='graph-ioperm-'+x['mode']+'/'+x['function']+'-'+x['arm']+'.execution')
assert after_cases==81920 and before_cases==73728
add('after_native_bpf_cases',after=after_cases,detail='Three actual Linux functions; native runs separately; returns and all object bytes equal')
add('before_native_bpf_cases',after=before_cases,detail='ucs_is_zero_width already loads on execution image #6; no canonical before fixture loads')
for x in json.loads((RAW/'installed-integration.json').read_text()):
    assert x['linked_bitcode_identical']
    add('installed_compiler',x['fixture'],after=True,evidence='installed-integration.json')
for name in ['cp_in_range16','cp_in_range32']:
    add('original_c_abi_fixture_refusal',name,after='open',detail='Direct source ABI fixture refuses existing pointer/scalar packet mismatch; final BPF fixture uses actual compiled provider prototype; native oracle uses original source ABI',evidence='original-abi-refusals/'+name+'/')
add('differential_scope',detail='Full BMP plus sampled supplementary/out-of-range scalar values; sorted disjoint interval tables and varied offsets/counts within retained source domain. Finite tests, no unbounded proof; execution image differs from source build.')
for folder in ['verbose-log-refusal-graph-canonical','verbose-log-refusal-graph-l1']:
    for execution in sorted((RAW/folder).glob('*.execution')):
        code=int(re.findall(r'load_rc=(-?\d+)',execution.read_text())[-1])
        add('excluded_initial_fixture_load',execution.stem,after=code,detail='ENOSPC diagnostic saturation' if code==-28 else 'Real pre-change refusal retained',evidence=folder+'/'+execution.name)
add('excluded_host_failure','typed_annotation_iterator',after=1,detail='Assertion fixed with raw MDOperand traversal; no KVM evidence',evidence='controls-old.log')
add('excluded_native_link','unpruned_kernel_constants',after='failed',detail='Normal internalize/globaldce prunes unused constants; actual three Linux function bodies unchanged',evidence='unpruned-execution/')
audit=ROOT/'results/p-entry-tag-census-20261022'
for name in ['2653','15103']:
    for line in (audit/(name+'.tsv')).read_text().splitlines():
        add('btf_tag_audit',name,detail=line,evidence='results/p-entry-tag-census-20261022/'+name+'.tsv')
guards=(ROOT/'results/p-guarded-addresses-20261022/census.tsv').read_text().splitlines()
add('null_arithmetic_audit','roots_read',after=len(json.loads((ROOT/'results/p-guarded-addresses-20261022/targets.json').read_text())),evidence='results/p-guarded-addresses-20261022/targets.json')
add('null_arithmetic_audit','sink_candidates',after=len(guards),detail='Read-only C++ audit; no product sinking change',evidence='results/p-guarded-addresses-20261022/census.tsv')
for line in guards:
    if line.split('\t')[-1]!='0':add('source_nonnull_sink_candidate',detail=line,evidence='results/p-guarded-addresses-20261022/census.tsv')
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
for stop,count in frontier.most_common(20):add('closed_source_frontier',stop,after=count)
add('open_problem','entry_context',detail='Scalar/map_value dereferences need real typed context/object semantics; no guessed object, mask, range cap or replacement')
add('open_problem','clear_stack_for_all_offs',after='global_linkage',detail='Whole program loads, independent global root proof absent; no complete-closure credit')
add('coverage_kernel','Linux 7.1.8 #10',detail='Canonical image has legacy MAX_SUBPROGS=2048 versus upstream 256; upstream-stock admission open',evidence='graph-ioperm-canonical/serial.log')
add('execution_kernel','Linux 7.1.8 #6',detail='Actual BPF execution; native Linux #10 runs separately; no matching source-build claim',evidence='graph-ioperm-l1/serial.log')
add('git_publication',after='blocked',detail='Existing empty .git/index.lock; never removed; separate commit/push queued')
with (OUT/'comparison.csv').open('w',newline='')as f:
    writer=csv.DictWriter(f,fieldnames=['kind','function','before','after','detail','evidence']);writer.writeheader();writer.writerows(rows)
assert (OUT/'comparison.csv').stat().st_size<=1_000_000
(OUT/'analysis.md').write_text('Compiled entries now omit only compiler-inferred scalar `arg:max` tags, so the ordinary verifier checks unrestricted scalar inputs; source facts, pointer contracts and source `.text` remain unchanged. **76 paired relinks and 109 fresh KVM loads gain 3 complete closures and 7 admitted bodies: 3,230 closures, 3,396 bodies, 15,341/20,965 compiled units**, with no losses or baseline corrections. Eleven compiler controls and **81,920 after-change native/eBPF KVM comparisons** pass; delivered compiler output matches. Two interval-search fixtures use the compiled export ABI; their direct original-C-ABI fixture refusals remain open. Failed verbose loads receive no execution credit; summary logging repairs diagnostic capacity only. Coverage uses Linux 7.1.8 #10’s legacy subprogram limit, execution uses #6, and native Linux runs separately; upstream-stock admission and typed entry contexts remain open. Raw: `results/p-entry-tag-census-20261022/`, `results/p-guarded-addresses-20261022/`, `results/p-scalar-entry-proof-20261022/`. The existing git index lock blocks commit/push. [CSV](comparison.csv).\n')
print(len(rows),'rows,',(OUT/'comparison.csv').stat().st_size,'bytes')

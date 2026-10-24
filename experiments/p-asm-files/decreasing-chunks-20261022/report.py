#!/usr/bin/env python3
"""Extract unsigned decreasing-loop proof, paired coverage and checksum execution."""
from pathlib import Path
import collections
import csv
import json
import re
import sys
ROOT=Path(__file__).resolve().parents[3]
RAW=ROOT/'results/p-decreasing-chunks-20261022'
OUT=Path(__file__).resolve().parent
rows=[]
def add(kind,function='',before='',after='',detail='',evidence=''):
    rows.append(dict(kind=kind,function=function,before=before,after=after,detail=detail,evidence=evidence))
summary=json.loads((RAW/'measurement-summary.json').read_text())
for key in ['closure_complete','named']:
    add('whole_image',key,summary['metrics']['before'][key],summary['metrics']['after'][key],evidence='measurement-summary.json')
    add('baseline_refresh',key,summary['metrics']['retained'][key],summary['metrics']['before'][key])
add('whole_image','compiled_units',15341,15341,'20,965 original image functions')
add('compiler_rule',detail='Unsigned remaining -= umin(remaining, nonzero chunk), continuing only while the result is nonzero, strictly decreases remaining on each backedge. Existing width-derived iterators retain all source exits and effects; no guessed caps or verifier changes.')
for x in csv.DictReader((RAW/'frontier-before.csv').open()):
    add('before_closed_source_frontier',x['function'],after=x['after'],evidence='frontier-before.csv')
events=json.loads((RAW/'census-events.json').read_text())
assert len(events)==7 and len({x['function']for x in events})==6
add('census','units_read',after=sum(len((RAW/('bank-'+str(i)+'.tsv')).read_text().splitlines())for i in range(4)),detail='Read-only C++ LLVM IR census')
for x in events:add('decreasing_source_loop',x['function'],after=x['bits'],detail=f"unit={x['id']} header={x['header']}",evidence='census-events.json')
paired={arm:{x['function']:x for x in json.loads((RAW/arm/'verdicts.json').read_text())}for arm in ['before','after']}
assert len(paired['before'])==len(paired['after'])==47
for name in sorted(paired['before']):
    a,b=paired['before'][name],paired['after'][name]
    add('paired_root',name,a.get('load_verifier_message')or a.get('verifier_message')or a['verification'],b.get('load_verifier_message')or b.get('verifier_message')or b['verification'],evidence='after/verdicts.json')
add('paired_relinks',after=47,detail='44 loadable objects per arm; two component-link and one linked-codegen refusals retained')
for arm,expected in [('before',1),('after',10)]:
    count=len(list((RAW/arm/'partial').glob('*.json')));assert count==expected
    add('fresh_kvm_loads',arm,after=count,detail='Other verdicts reused only for identical ELF and field authority',evidence='verify.log')
    for stop,count in summary['metrics'][arm]['stops'].items():add('paired_first_stop',stop,after=count,detail=arm)
for kind,names in json.loads((RAW/'evidence-delta.json').read_text()).items():
    add('evidence_delta_count',kind,after=len(names))
    for name in names:add(kind,name,evidence='evidence-delta.json')
controls=(RAW/'controls.log').read_text().splitlines();assert controls[-1]=='COMPLETED,12,errors,0'
for line in controls:
    if ','not in line or line.startswith('COMPLETED,'):continue
    pieces=line.split(',');assert pieces[-1]=='1'
    add('compiler_control'if pieces[0]!='unsigned_byte_model'else'host_model',pieces[0],after=pieces[1],detail='pass; no KVM credit',evidence='controls.log')
add('compiler_controls',after=12,detail='Widths 8/32/64, swapped minimum operands, dynamic nonzero chunks, effect/instruction preservation and idempotence; zero/unknown chunks, signed minima, wrong exit and wrapping increment refuse')
add('host_model','unsigned_count_chunk_pairs',after=65280,detail='All 256 initial 8-bit counts with all 255 nonzero chunks; finite host diagnostic')
comparisons=json.loads((RAW/'graph-adler-summary.json').read_text());count=0
for x in comparisons:
    if x['cases']:
        assert x['arm']=='after'and x['return_and_all_bytes_equal']and not x['internal_pointer_slots_normalized'];count+=x['cases']
    add('native_bpf_comparison'if x['cases']else'fixture_load',x['function'],after=x['cases'],detail=json.dumps(x,sort_keys=True),evidence='graph-adler-'+x['mode']+'/'+x['function']+'-'+x['arm']+'.execution')
assert count==2048
add('native_bpf_cases',after=count,detail='Original zlib_adler32; native runs separately; checksum and all 32,768 buffer bytes equal, no pointer normalization')
add('differential_scope',detail='Non-NULL buffers; lengths 0..32,767, chunk and unroll boundaries, varied 64-bit seeds, byte fills and twelve independently varied byte positions. Finite tests, no unbounded differential proof.')
for x in json.loads((RAW/'installed-integration.json').read_text()):
    assert x['linked_bitcode_identical'];add('installed_linker',x['fixture'],after=True,evidence='installed-integration.json')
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
add('open_problem','pointer_context',detail='Largest scalar/typed-pointer classes still need actual source pointer/context contracts; count progress grants no dereference or store capability')
add('open_problem','retry_loops',detail='Polls and retries without decreasing source counts retain their actual stops; no invented completion or work caps')
add('coverage_kernel','Linux 7.1.8 #10',detail='Canonical image retains legacy MAX_SUBPROGS=2048 versus upstream 256; upstream-stock admission remains open',evidence='graph-adler-canonical/serial.log')
add('execution_kernel','Linux 7.1.8 #6',detail='Actual BPF execution; native Linux #10 runs separately; execution image differs from source build',evidence='graph-adler-l1/serial.log')
add('git_publication',after='blocked',detail='Existing empty .git/index.lock; never removed; one separate commit/push queued for this verified step')
with(OUT/'comparison.csv').open('w',newline='')as f:
    writer=csv.DictWriter(f,fieldnames=['kind','function','before','after','detail','evidence']);writer.writeheader();writer.writerows(rows)
assert(OUT/'comparison.csv').stat().st_size<=1_000_000
(OUT/'analysis.md').write_text('Unsigned chunk-decrement loops now use their decreasing source count with the existing iterator lowering, retaining every original effect and exit. The C++ census finds **seven loops in six functions**. **47 paired relinks and 11 fresh KVM loads gain `zlib_adler32`: 3,234 complete closures and 3,400 admitted bodies (+1 each), with 15,341/20,965 compiled units**, no losses and no baseline corrections. Twelve compiler controls, 65,280 finite host-model cases and **2,048 separate native/eBPF KVM comparisons** pass, including chunk boundaries and all 32 KiB input bytes; delivered linker output matches. Remaining scalar dereferences, typed contexts and non-decreasing retries stay open. Coverage uses Linux 7.1.8 #10’s legacy subprogram limit; execution uses #6 with a separate native Linux oracle, so upstream-stock admission remains open. Raw: `results/p-decreasing-chunks-20261022/`. The existing git index lock blocks commit/push. [CSV](comparison.csv).\n')
print(len(rows),'rows,',(OUT/'comparison.csv').stat().st_size,'bytes')

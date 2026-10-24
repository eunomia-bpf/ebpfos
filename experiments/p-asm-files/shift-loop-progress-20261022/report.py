from pathlib import Path
import json,csv,collections,sys
r=Path('/workspaces/repository');raw=r/'results/p-shift-loop-progress-20261022';dest=Path(__file__).resolve().parent
m=json.load(open(raw/'measurement-v3-summary.json'));states={a:json.load(open(raw/(a+'-image-state.json')))for a in ['before','v3']};retained=json.load(open(r/'results/p-source-loop-order-20261022/retained-image-state.json'));original=set(json.load(open(r/'results/p-pointer-results-20261020/original-names.json')));sys.path.insert(0,str(r/'experiments/wk-whole-kernel'));from report import complete_functions
graph={x['function']:x for x in csv.DictReader(open(r/'results/p-entry-contracts-20261020/functions.tsv'),delimiter='\t')};closed={a:complete_functions(x,graph)&original for a,x in states.items()};bodies={a:{x['function']for x in rows if x.get('admitted')and x['function']in original}for a,rows in states.items()};old_bodies={x['function']for x in retained if x.get('admitted')and x['function']in original}
assert not m['losses']and not(bodies['before']-bodies['v3'])
columns=['kind','item','before','after','delta','detail'];rows=[]
def add(kind,item,before='',after='',detail=''):
 delta=after-before if isinstance(before,int)and isinstance(after,int)else '';rows.append(dict(zip(columns,[kind,item,before,after,delta,detail])))
for key in ['named','closure_complete','roots','candidates','program_loads','closed_program_loads']:add('paired',key,m['metrics']['before'][key],m['metrics']['v3'][key],'whole-image counts for named and closure_complete; other rows describe the 73-root affected cohort')
for key in ['named','closure_complete']:add('previous_headline',key,m['metrics']['retained'][key],m['metrics']['v3'][key])
add('compiled_units','original_image',15341,15341,'20965 image functions; 20 original source definitions recompiled in both arms')
for n in sorted(bodies['v3']-bodies['before']):add('body_gain',n,0,1)
for n in m['gains']:add('closure_gain',n,0,1)
for n in sorted(old_bodies-bodies['before']):add('baseline_refresh',n,1,0,'first replay hits the unchanged 1000001-instruction limit; final induction rewrite recovers it')
by={a:{x['function']:x for x in json.load(open(raw/a/'verdicts.json'))}for a in ['before','v3']}
for n,b in sorted(by['before'].items()):
 a=by['v3'][n]
 def stop(x):return x.get('load_verifier_class')or x.get('verifier_class')or x.get('verification','unmeasured')
 add('root',n,stop(b),stop(a),json.dumps(dict(id=a['id'],before_rc=b.get('rc'),after_rc=a.get('rc'),before_complete=n in closed['before'],after_complete=n in closed['v3'],before_body=n in bodies['before'],after_body=n in bodies['v3']),separators=(',',':')))
for n,x in sorted(json.load(open(raw/'compile-summary.json')).items()):add('source_replay',n,x['before']['stage'],x['after']['stage'],'same source input; helper-retaining C++ unit extractor; final normalization is a composition pass')
source=list(csv.DictReader(open(raw/'census.csv')));late=list(csv.DictReader(open(raw/'shift-induction-census.csv')))
add('census','original_source_shift_loops','',len(source),'24 functions; 20 already compiled and recompiled in this batch')
add('census','retained_unit_shift_owners','',len({x['id']for x in late}),'15341 retained units scanned in four disjoint C++ partitions; conservative pattern census expands affected functions to 31')
for x in source:add('source_bound',x['function'],'',x['bits'],'source loop depth '+x['depth']+'; bound derives from word width and shift amount, independently of source effects')
for x in late:add('induction_candidate',x['function'],'',x['id'],'retained unit owner ID; source ordinal rewrite retains zero past the word width')
add('control','source_shift_proofs',14,14,'zero shift, arithmetic/left shift, resetting/stationary words, unrelated predicate and reversed exit reject; narrow widths, effects, header exits and existing representation checked')
add('control','existing_loop_controls',29,29,'nested, sequential, iterator storage and actual production pass registry')
add('control','shift_induction',3,3,'wide, 8-bit and stride-3 words; 300/513/257 iterations and idempotence')
add('host_diagnostic','shift_induction_function_pairs',12288,12288,'original C vs transformed IR with host iterator stubs; no KVM execution credit')
execution=json.load(open(raw/'graph-tnum-v3-summary.json'));assert any(x.get('cases')==4096 and x.get('return_and_all_bytes_equal')for x in execution)
add('KVM_differential','tnum_mul',4096,4096,'original canonical Linux runs separately on #10; compiled eBPF executes on #6; both returned words (16 bytes) match; canonical #10 load also passes; no surrounding-kernel execution claim')
installed=json.load(open(raw/'installed-comparison.json'));assert not installed['differences'];add('installed_compiler','affected_roots','',installed['roots'],'same compiler verdicts as frozen final candidate');add('installed_compiler','complete_ELF_equality','',installed['ELFs'],'every emitted installed ELF exactly matches its measured final-candidate ELF')
add('toolchain','LLVM','','18.1.3; BPF v3','actual build commands and source snapshots retained under raw; final source /tmp/p-shift-loop-progress-20261022/source-v3')
add('kernel','coverage','','Linux 7.1.8 #10','legacy MAX_SUBPROGS=2048 versus upstream 256; upstream-stock complete admission remains open')
add('kernel','execution','','Linux 7.1.8 #6','separate native oracle uses canonical #10; source/execution image builds differ')
for label,log,arms in [('first','verify.log',['before','after']),('final','verify-v3.log',['before','v3'])]:
 import re
 text=(raw/log).read_text()
 for arm in arms:
  q=re.search(r'^'+arm+r' roots (\d+) reused (\d+) KVM (\d+)',text,re.M)
  if q:add('KVM_loads',label+'_'+arm,'',int(q[3]),'exact ELF and field-authority reuses '+q[2]+'; '+q[1]+' affected roots; final before reuses its earlier fresh receipts')
counts=collections.Counter()
for x in states['v3']:
 if not x.get('compiled')or x.get('closure_blocker')or x.get('admitted'):continue
 msg=x.get('load_verifier_message')or x.get('verifier_message','')
 if msg:counts[msg]+=1
for msg,count in counts.most_common(15):add('remaining_first_failure',msg,'',count,'source-closed measured roots; source input, pointer provenance, field/lifetime and progress obligations are not inferred from this scalar rewrite')
g=list(csv.DictReader(open(r/'results/p-guarded-geps-20261022/census.csv')));add('diagnostic','guarded_address_census','',len(g),'no GEP has all consumers protected by existing source NULL branches; 3 select candidates remain blocked; no product change')
f=list(csv.DictReader(open(r/'results/p-ranged-source-state-20261022/census.csv')));add('diagnostic','ranged_header_state_census','',len(f),'smaller finite-state cardinalities only; candidate remains outside product')
add('publication','existing_index_lock','','blocked','inode 2360920 since 2026-10-21 10:14:32 UTC; no lock removed; one verified compiler step queued behind 39 prior steps')
with(dest/'comparison.csv').open('w',newline='')as out:
 writer=csv.DictWriter(out,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(dest/'comparison.csv').stat().st_size<=1000000
b=m['metrics']['before'];a=m['metrics']['v3']
(dest/'analysis.md').write_text(f"Logical-right-shift loops now use the number of shifts needed to clear their controlling words; their source continuation must be false at zero. Carried words are reconstructed from the initial word and iterator ordinal, retaining zero past the word width. **73 paired relinks gain {a['named']-b['named']} admitted original bodies/{a['closure_complete']-b['closure_complete']} complete closures** against the refreshed baseline: `tnum_mul` clears its instruction-limit stop and `inactive_is_low` recovers its failed baseline replay. Whole image: **{a['named']:,} bodies/{a['closure_complete']:,} closures**, 15,341/20,965 compiled units, net **+{a['named']-3398}/+{a['closure_complete']-3231}** versus the previous headline, with no paired losses. All 46 compiler controls, 12,288 host diagnostic pairs and 4,096 separate native/eBPF KVM comparisons pass. Installed ELFs match the measured candidate. Coverage Linux 7.1.8 #10 retains its legacy subprogram limit; execution uses #6, leaving upstream-stock admission open. Scalar-address and typed-entry obligations remain. [CSV](comparison.csv) includes next barriers; raw: `results/p-shift-loop-progress-20261022/`, `results/p-guarded-geps-20261022/`, `results/p-ranged-source-state-20261022/`. The existing Git index lock blocks commit/push.\n")
(raw/'retained-image-state.json').write_bytes((raw/'v3-image-state.json').read_bytes());print('whole-image',a['named'],a['closure_complete'],'CSV rows',len(rows))

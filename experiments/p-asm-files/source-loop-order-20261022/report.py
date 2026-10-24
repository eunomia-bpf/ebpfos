from pathlib import Path
import json,csv,sys,collections,re,runpy
r=Path('/workspaces/repository');raw=r/'results/p-source-loop-order-20261022';dest=r/'experiments/p-asm-files/source-loop-order-20261022';dest.mkdir(parents=True,exist_ok=True)
runpy.run_path(str(raw/'measure-stable.py'))
m=json.load(open(raw/'measurement-stable-summary.json'));orig=set(json.load(open(r/'results/p-pointer-results-20261020/original-names.json')))
sys.path.insert(0,str(r/'experiments/wk-whole-kernel'));from report import complete_functions
graph={x['function']:x for x in csv.DictReader(open(r/'results/p-entry-contracts-20261020/functions.tsv'),delimiter='\t')}
states={a:json.load(open(raw/(a+'-image-state.json')))for a in ['before','stable']};closures={a:complete_functions(s,graph)&orig for a,s in states.items()};bodies={a:{x['function']for x in s if x['admitted']and x['function']in orig}for a,s in states.items()}
body_gains=sorted(bodies['stable']-bodies['before']);body_losses=sorted(bodies['before']-bodies['stable']);(raw/'named-body-delta.json').write_text(json.dumps(dict(gains=body_gains,losses=body_losses),indent=2))
columns=['kind','item','before','after','delta','detail'];rows=[]
def add(kind,item,before='',after='',detail=''):
 delta=after-before if isinstance(before,int)and isinstance(after,int)else '';rows.append(dict(zip(columns,[kind,item,before,after,delta,detail])))
for key in ['named','closure_complete','program_loads','candidates','roots']:
 add('summary',key,m['metrics']['before'][key],m['metrics']['stable'][key],'paired affected scope; named and closure_complete are whole-image retained-state counts')
for key in ['named','closure_complete']:add('previous_headline',key,m['metrics']['retained'][key],m['metrics']['stable'][key],'baseline refresh correction is separate from causal compiler delta')
add('compile','normal_source_replay',628,636,'638 originals; two remaining codegen stack stops retain earlier compiled artifacts')
add('compile','whole_image_compiled_units',15341,15341,'20965 original units; the eight recovered replays already had bank artifacts')
for n in m['gains']:add('closure_gain',n,0,1)
for n in m['losses']:add('closure_loss',n,1,0)
for n in body_gains:add('body_gain',n,0,1)
for n in body_losses:add('body_loss',n,1,0)
base=json.load(open(raw/'baseline-refresh-only.json'));add('baseline_correction','named',3403,3393,'fresh before artifact admissions replace incompatible old evidence');add('baseline_correction','closure_complete',3236,3227,'same source and graph; cause of unreproduced old admissions not established')
for key,value in base.items():
 if isinstance(value,list):
  for n in value:add('baseline_refresh_'+key,str(n))
paired={a:{x['function']:x for x in json.load(open(raw/a/'verdicts.json'))}for a in ['before','stable']}
for n in sorted(paired['before']):
 b=paired['before'][n];a=paired['stable'][n]
 def stop(x):return x.get('load_verifier_class')or x.get('verifier_class')or x.get('verification','unmeasured')
 add('root',n,stop(b),stop(a),json.dumps(dict(id=a['id'],before_rc=b.get('rc'),after_rc=a.get('rc'),before_complete=n in closures['before'],after_complete=n in closures['stable'],before_body=n in bodies['before'],after_body=n in bodies['stable']),separators=(',',':')))
summary=json.load(open(raw/'compile-precise-paired-summary.json'))
for n,x in sorted(summary.items()):add('source_replay',n,x['before']['stage'],x['precise']['stage'],'retained prior unit in both arms'if x['precise']['stage']!='compiled'else'')
for n,prefix,size in [('hid_find_field','graph-hid-final',16976),('zlib_adler32','graph-zlib-precise',8192)]:
 x=json.load(open(raw/(prefix+'-summary.json')));assert any(q.get('return_and_all_bytes_equal')and q['cases']==4096 for q in x);assert json.load(open(raw/'installed-fixture-identities.json'))[n]['equal'];add('KVM_differential',n,4096,4096,f'return and every byte equal; {size} bytes; native Linux #10 separately, BPF execution #6; canonical #10 load-only; final installed and frozen ELFs byte-identical to executed ELF')
add('C++_controls','source_order_and_idempotence',10,10,'pass registry; progress missing, volatile/opaque effects, tighter decreasing recurrence')
add('C++_controls','nested_and_sequential',14,14,'correct stale nosync expectations; corrected controls pass unchanged before compiler too')
add('C++_controls','iterator_lifetimes',5,5,'annotation presence/absence; reject storage read, nonzero start and extra advance')
for a in ['before','final','precise','stable']:
 text=(raw/('verify-'+('final'if a=='before'else a)+'.log')).read_text();match=re.search(r'^'+a+r' roots (\d+) reused (\d+) KVM (\d+)',text,re.M)
 if match:add('KVM_loads',a,'',int(match[3]),'exact ELF and field-authority reuses '+match[2]+'; '+('rejected intermediate candidate'if a in ['final','precise']else'paired arm'))
for n,identity in json.load(open(raw/'installed-normal-object-identities.json')).items():add('installed_compiler',n,identity['precise'],identity['installed'],'normal-pipeline object identical; includes original HUF stack regression control')
add('toolchain','LLVM','','18.1.3; BPF v3','lane snapshot: /tmp/p-source-loop-order-20261022/source-stable; installed builds and actual command lines retained under raw build-installed-*.json')
add('limitation','coverage_kernel','','Linux 7.1.8 #10','legacy MAX_SUBPROGS=2048; upstream=256; upstream-stock complete admission remains open')
add('limitation','unmatched_baseline_admissions','','open','ten body and nine closure admissions did not reproduce; raw failures retained')
add('limitation','source_failures','','check_kfunc_call,get_next_block','two failed source replays remain visible; old unit retained in bank')
add('diagnostic','late_only_nested_lifting_admissions',0,0,'three pilot roots; results/p-outer-loop-counts-20261022; two next jump-complexity stops and one remaining outer infinite loop; trial not installed')
add('publication','git_index_lock','','blocked','existing empty lock inode 2360920 since 2026-10-21 10:14:32 UTC; never removed; 34 compiler steps plus 5 analyses queued')
with(dest/'comparison.csv').open('w',newline='')as out:
 writer=csv.DictWriter(out,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(dest/'comparison.csv').stat().st_size<=1000000
b=m['metrics']['before'];a=m['metrics']['stable'];assert not m['losses']and not body_losses,(m['losses'],body_losses)
paragraph=f"The compiler now preserves containing-loop proofs before child lowering, prefers tighter source counts, bounds private iterator lifetimes, and recognizes induction through lifetime annotations. Across 1,747 paired relinks, it gains {a['named']-b['named']} admitted original bodies/{a['closure_complete']-b['closure_complete']} complete closures versus the refreshed baseline, with no paired admission loss: **{a['named']:,} bodies/{a['closure_complete']:,} closures**, 15,341/20,965 compiled units. Source replay improves 628→636/638; two existing stack failures retain prior units. The baseline withdraws ten old body admissions/nine closures, making changes against the previous headline {a['named']-3403:+} bodies/{a['closure_complete']-3236:+} closures. Twenty-nine C++ controls and 8,192 separate native/eBPF comparisons pass; installed fixture ELFs match the executed artifacts. Coverage Linux 7.1.8 #10 retains its legacy subprogram limit; execution uses #6, so upstream-stock admission remains open. [CSV](comparison.csv) separates counts, next barriers and failures. Raw: `results/p-source-loop-order-20261022/`, `results/p-outer-loop-counts-20261022/`. The existing Git index lock blocks commit/push.\n"
(dest/'analysis.md').write_text(paragraph)
(raw/'retained-image-state.json').write_bytes((raw/'stable-image-state.json').read_bytes())
print('REPORT',a['named'],a['closure_complete'],'body gains',body_gains,'closure gains',m['gains'],flush=True)

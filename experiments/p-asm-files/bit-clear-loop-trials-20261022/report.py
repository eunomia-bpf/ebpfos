from pathlib import Path
import csv,json,collections,gzip
r=Path('/workspaces/repository');raw=r/'results/p-bit-clear-loop-progress-20261022';out=Path(__file__).resolve().parent
m=json.load(open(raw/'measurement-summary.json'));assert not m['gains'] and not m['losses'];assert m['metrics']['before']['named']==m['metrics']['after']['named']==3399;assert m['metrics']['before']['closure_complete']==m['metrics']['after']['closure_complete']==3232
rows=[];columns=['kind','item','before','after','delta','detail']
def add(kind,item,before='',after='',detail=''):
 rows.append(dict(zip(columns,[kind,item,before,after,after-before if isinstance(before,int)and isinstance(after,int)else'',detail])))
for key in ['named','closure_complete','roots','candidates','program_loads','closed_program_loads']:add('paired',key,m['metrics']['before'][key],m['metrics']['after'][key])
add('installed_whole_image','compiled_units',15341,15341,'20965 original image functions; both candidates remain outside product')
paired={arm:{x['function']:x for x in json.load(open(raw/arm/'verdicts.json'))}for arm in ['before','after']}
for n,b in sorted(paired['before'].items()):
 a=paired['after'][n]
 def stop(x):return x.get('load_verifier_class')or x.get('verifier_class')or x.get('verification')
 add('paired_root',n,stop(b),stop(a),json.dumps(dict(before_rc=b.get('rc'),after_rc=a.get('rc'),before_message=b.get('load_verifier_message')or b.get('verifier_message'),after_message=a.get('load_verifier_message')or a.get('verifier_message')),separators=(',',':')))
 for item in ['units','objects','load-objects']:
  suffix='.bc.gz'if item=='units'else'.o.gz';paths=[raw/arm/item/(str(a['id'])+suffix)for arm in ['before','after']]
  if all(p.exists()for p in paths):add('emitted_equality',n+':'+item,'',int(gzip.decompress(paths[0].read_bytes())==gzip.decompress(paths[1].read_bytes())),'1 means equal; byte comparison supplies no additional admission')
for n,s in sorted(json.load(open(raw/'compile-summary.json')).items()):add('source_compile',n,s['before']['stage'],s['after']['stage'])
for x in csv.DictReader(open(raw/'census.csv')):add('source_census',x['function'],'',x['bits'],'loop depth '+x['depth']+'; bound in bits of the iterator cardinality')
for x in csv.DictReader(open(raw/'bank-census.csv')):add('retained_bit_clear_census',x['function'],'',x['id'],'15341 units scanned by C++; three owners have a carried x & (x - 1)')
state=json.load(open(r/'results/p-shift-loop-progress-20261022/retained-image-state.json'));byid={str(x['id']):x for x in state}
for x in csv.DictReader(open(raw/'nested-census.csv')):
 s=byid[x['id']];add('nested_induction_census',s['function'],'',x['id'],s.get('load_verifier_message')or s.get('verifier_message',''))
for x in json.load(open(raw/'v2-cohort-equality.json')):assert x['equal'];add('nested_induction_ELF_equality',x['function'],'',1,'all six affected ELFs unchanged; redundant KVM arm interrupted, raw serial retained, no incomplete receipt credited')
for name,count,path in [('bit_clear_proof_controls',15,'controls.log'),('shift_proof_controls',14,'shift-controls.log')]:
 text=(raw/path).read_text();assert f'COMPLETED,{count},errors,0'in text;add('host_compiler_control',name,count,count)
assert '29 existing controls pass'in(raw/'regressions.log').read_text();add('host_compiler_control','existing_loop_controls',29,29,'nested, sequential, iterator lifetimes and production pass registry; no execution claim')
for x in json.load(open(raw/'execution-audit.json')):add('KVM_fixture',x['mode']+':'+x['function'],'',x['completed_cases'],json.dumps(x,separators=(',',':')))
add('KVM_differential','completed_native_eBPF_pairs',0,0,'all three native oracles finish 4096 cases each; candidate BPF fixtures reject before execution')
add('native_helper','__sw_hweight64','','arch/x86/lib/hweight.o','unchanged assembled object extracted from canonical assembly-source-objects.tar.gz; linked only into the separate native oracle')
add('kernel','coverage_and_native','','Linux 7.1.8 #10','legacy MAX_SUBPROGS=2048 versus upstream 256; no upstream-stock completion claim')
add('kernel','alternate_execution','','Linux 7.1.8 #6','candidate fixtures fail at kernel btf_id 33085 is not a function; no wrong-image execution credited')
frontier=[x for x in state if x.get('compiled')and not x.get('closure_blocker')and not x.get('admitted')]
classes=collections.Counter(x.get('load_verifier_class',x.get('verifier_class','unmeasured'))for x in frontier)
for cl,count in classes.most_common():add('retained_frontier_class',cl,'',count,'unmeasured rows are not verifier failures')
messages=collections.Counter((x.get('load_verifier_message')or x.get('verifier_message',''))for x in frontier)
for msg,count in messages.most_common(20):add('retained_frontier_message',msg or 'unmeasured','',count,'first emitted failure only; missing typed input is distinct from checking the named body')
selected=[x for x in frontier if(x.get('load_verifier_message')or x.get('verifier_message',''))=='R1 type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_'];add('largest_exact_measured_message','typed_input_roots','',len(selected),'140 named bodies not_checked; free_area_init_core rejected');assert len(selected)==141 and sum(x.get('own_body_verdict')=='not_checked'for x in selected)==140
aggregate=r/'results/p-aggregate-symbol-results-20261022';a=list(csv.DictReader(open(aggregate/'census.csv')));eligible=[x for x in a if all(x[k]=='1'for k in ['local','constant','unnamed','plain'])];assert not eligible;add('read_only_diagnostic','private_plain_constant_candidates','',0,'C++ inspection of 44 return-ABI roots; raw results/p-aggregate-symbol-results-20261022/; no product change')
add('publication','existing_index_lock','','blocked','inode 2360920 since 2026-10-21 10:14:32 UTC; no lock removed; analysis commit queued behind 40 verified steps')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('Seven paired relinks of a generic `x & (x - 1)` loop-bound candidate gain **0 bodies/0 complete closures**; all three bitmap searches retain the 8,193-jump complexity stop. Whole-image coverage stays **15,341/20,965 compiled units, 3,399 admitted bodies and 3,232 complete closures**. All 58 compiler controls pass. The native oracles finish 12,288 inputs, but BPF fixtures reject, so there are **zero differential execution pairs**. Neither this candidate nor the nested-induction experiment is installed. The leading exact entry failure still concerns 141 typed-input roots; 140 named bodies were not checked. [CSV](comparison.csv) records every outcome, kernel limitations and C++ censuses; raw: `results/p-bit-clear-loop-progress-20261022/`, `results/p-aggregate-symbol-results-20261022/`. The existing Git index lock blocks commit/push.\n')
print('whole image unchanged; CSV rows',len(rows),'bytes',(out/'comparison.csv').stat().st_size)

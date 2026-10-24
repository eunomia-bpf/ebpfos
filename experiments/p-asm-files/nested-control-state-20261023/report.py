from pathlib import Path
import json,csv,gzip,re,collections
r=Path('/workspaces/repository');raw=r/'results/p-nested-control-state-20261023';out=r/'experiments/p-asm-files/nested-control-state-20261023';m=json.load(open(raw/'measurement-summary.json'));cols=['kind','item','before','after','delta','detail'];rows=[]
def add(k,n,b='',a='',detail=''):rows.append(dict(zip(cols,[k,n,b,a,a-b if isinstance(a,int)and isinstance(b,int)else'',detail])))
assert not m['body_gains']and not m['body_losses']and not m['whole_image_gains']and not m['whole_image_losses']
for name,key in [('admitted_original_bodies','named'),('complete_original_closures','closure_complete')]:add('whole_image',name,m['metrics']['retained'][key],m['metrics']['after'][key])
add('whole_image','compiled_original_units',15341,15341,'20965 original image functions; installed bank and compiler unchanged')
pair={a:{x['function']:x for x in json.load(open(raw/a/'verdicts.json'))}for a in ['before','after']};changed=0
for n,b in sorted(pair['before'].items()):
 a=pair['after'][n];i=str(a['id']);different=gzip.decompress((raw/'before/load-objects'/(i+'.o.gz')).read_bytes())!=gzip.decompress((raw/'after/load-objects'/(i+'.o.gz')).read_bytes());changed+=different
 detail=dict(id=a['id'],ELF_changed=different,before_stop=b.get('load_verifier_message')or b.get('verifier_message'),after_stop=a.get('load_verifier_message')or a.get('verifier_message'),before_failed_subprogram=b.get('failed_subprogram'),after_failed_subprogram=a.get('failed_subprogram'),before_body=b.get('own_body_verdict'),after_body=a.get('own_body_verdict'),before_instructions=b.get('load_instructions'),after_instructions=a.get('load_instructions'))
 add('paired_root',n,b.get('rc'),a.get('rc'),json.dumps(detail,separators=(',',':')))
for arm in ['before','after']:
 for key,value in m['metrics'][arm].items():
  if isinstance(value,int):add('cohort_'+arm,key,'',value)
 for key,value in m['metrics'][arm]['stops'].items():add('first_stop_'+arm,key,'',value)
 q=re.search(r'^'+arm+r' roots (\d+) reused (\d+) KVM (\d+)',(raw/'verify-retry.log').read_text(),re.M);assert q;add('fresh_KVM_loads',arm,'',int(q[3]),q[2]+' exact full-ELF/field-authority reuses')
add('cohort','changed_ELFs','',changed)
before=list(csv.DictReader(open(r/'results/p-affine-control-state-20261023/census.csv')));after=list(csv.DictReader(open(raw/'census.csv')));assert len(before)==len(after)
for b,a in zip(before,after):
 assert b['unit']==a['unit']and b['loop']==a['loop']
 if b['finite_bits']!=a['finite_bits']:add('C++_source_census',a['unit']+':'+a['loop'],int(b['finite_bits']),int(a['finite_bits']),json.dumps(a,separators=(',',':')))
for arm in ['before','after']:
 for n in ['__absent_pages_in_range','early_calculate_totalpages','hidinput_locate_usage']:
  text=gzip.decompress((raw/arm/n/'refine.gz').read_bytes()).decode(errors='replace');lines=[line for line in text.splitlines()if 'finite_memory_loop_iterator'in line];add('emitted_iterator_analysis',arm+':'+n,'','; '.join(lines))
control=json.load(open(raw/'controls/summary.json'));assert control['matched']and control['balanced']and control['function_pairs']==131072
add('host_controls','function_pairs','',control['function_pairs'],'Original C and both transformed host IR arms agree; 256 starts x 256 sentinel positions x 2 functions; small radix forces carries; iterator resources balanced; bounded host checks, not KVM executions or a proof')
for arm,counts in control['counts'].items():
 for n,bits in counts.items():add('host_controls','state_bits_'+arm+':'+n,'',int(bits))
assert 'NESTED_DEPENDENCIES_PASS pairs=14'in(raw/'dependency-controls.log').read_text()
for x in csv.DictReader(open(raw/'dependency-controls/comparison.csv')):add('dependency_controls',x['function']+':'+x['arm'],int(x['expected']),int(x['actual']),'Exit values and reachability, child summaries, cross-coupled updates and merge control dependencies; writes, volatility, atomics, missing progress, opaque calls and undefined values retain/refuse the existing proof')
add('source_prototype','rule','','closed continuation dependencies','Complete read-only deterministic source-effect proof and child progress are prerequisites; include outer-header PHI backedge updates, child PHI values and predecessor branch tests; retain original operations and exits')
add('source_prototype','installed','','no','No measured admission/closure benefit; current C++ source and bank retained')
add('setup','initial_host_fixture','','unproved','Clang introduced an undef loop PHI; source proof correctly refuses it. Retained controls-initial/; corrected one-exit test source then passes, without changing the compiler proof')
add('setup','initial_paired_preparation','','missing summary filename','prepare-initial.log/verify-initial.log; completed compile data copied to the expected summary filename before retry; no KVM credit for setup failures')
for n in json.load(open(raw/'execution-names.json')):add('Linux_function_differential',n,'',0,'Native fixture builder returned 8 before oracle/eBPF fixture construction; no Linux-function execution started')
add('preceding_scalar_memory_replay','roots','',166,'287 paired roots; no gain; one fewer retained independent body verdict in both fresh arms; bank withheld; ../scalar-memory-refresh-20261023/')
add('admission_kernel','identity','','Linux 7.1.8 #10','Actual KVM; existing MAX_SUBPROGS=2048 versus upstream 256 and approved typed-store/global-contract extensions; no verifier budget change')
add('compiler','identity','','LLVM 18.1.3; BPF v3','C++ prototype remains only in raw source-after/; no per-function replacement, new entry authority or installed rule')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=cols,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('**No coverage gain; the retained image stays at 3,416 admitted bodies/3,246 complete closures (15,341/20,965 compiled).** A generic C++ dependency prototype reduces two read-only nested-loop bounds from 224 to 32 bits while retaining output accumulators, operations and exits. It passes 131,072 host function comparisons and 14 dependency groups, but eight paired link/KVM admission checks leave every first failure unchanged; the prototype stays outside product code. Linux-function differential execution did not start because fixture preparation refused. The preceding 166-root scalar-memory replay also gains nothing. Admission uses #10 with its existing extensions/limit. [CSV](comparison.csv); raw: `results/p-nested-control-state-20261023/`. The existing Git index lock blocks commit/push.\n')
print('REPORT',len(rows),'rows',(out/'comparison.csv').stat().st_size,'bytes')

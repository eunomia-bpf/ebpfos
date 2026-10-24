from pathlib import Path
import collections,csv,gzip,json,re
r=Path('/workspaces/repository');raw=r/'results/p-affine-control-state-20261023';out=r/'experiments/p-asm-files/affine-control-state-20261023';m=json.load(open(raw/'measurement-summary.json'));metrics=m['metrics'];cols=['kind','item','before','after','delta','detail'];rows=[]
def add(k,n,b='',a='',detail=''):
 rows.append(dict(zip(cols,[k,n,b,a,a-b if isinstance(a,int)and isinstance(b,int)else'',detail])))
assert not m['body_losses']and not m['whole_image_losses']
for name,key in [('admitted_original_bodies','named'),('complete_original_closures','closure_complete')]:
 add('compiler_whole_image',name,metrics['retained'][key],metrics['after'][key]);add('matched_current_source',name,metrics['before'][key],metrics['after'][key])
add('whole_image','compiled_original_units',15341,15341,'20965 original image functions')
add('preceding_evidence_correction','admitted_original_bodies',3406,3408,'separate retained-body-verdicts step; recovered explicit earlier KVM successes, not compiler gain')
add('preceding_evidence_correction','complete_original_closures',3237,3239,'separate report/CSV: ../retained-body-verdicts-20261023/')
for kind,key in [('new_body','body_gains'),('lost_body','body_losses'),('new_complete_closure','whole_image_gains'),('lost_complete_closure','whole_image_losses')]:
 for n in m[key]:add(kind,n,0 if kind.startswith('new')else 1,1 if kind.startswith('new')else 0)
pair={a:{x['function']:x for x in json.load(open(raw/a/'verdicts.json'))}for a in ['before','after']};msg=lambda x:x.get('load_verifier_message')or x.get('verifier_message')or '';changes=0
for n,b in sorted(pair['before'].items()):
 a=pair['after'][n];i=str(a['id']);different=gzip.decompress((raw/'before/load-objects'/(i+'.o.gz')).read_bytes())!=gzip.decompress((raw/'after/load-objects'/(i+'.o.gz')).read_bytes());changes+=different
 detail=dict(id=a['id'],ELF_changed=different,before_failure=msg(b),after_failure=msg(a),before_own_body=b.get('own_body_verdict'),after_own_body=a.get('own_body_verdict'),before_failed_subprogram=b.get('failed_subprogram'),after_failed_subprogram=a.get('failed_subprogram'),before_instructions=b.get('load_instructions'),after_instructions=a.get('load_instructions'))
 add('paired_root',n,b.get('rc','setup_refusal'),a.get('rc','setup_refusal'),json.dumps(detail,separators=(',',':')))
for a in ['before','after']:
 for key in ['roots','candidates','program_loads','closed_program_loads']:add('cohort_'+a,key,'',metrics[a][key])
 for kind,n in metrics[a]['stops'].items():add('next_barriers_'+a,kind,'',n)
add('cohort','changed_ELFs','',changes)
for name in ['cpufreq_driver_resolve_freq','get_next_freq','kernfs_name_hash']:
 x=pair['after'].get(name)
 if x:add('next_barrier',name,'',msg(x))
old=list(csv.DictReader(open(raw/'census-before.csv')));new=list(csv.DictReader(open(raw/'census.csv')))
for b,a in zip(old,new):
 assert b['unit']==a['unit']and b['loop']==a['loop']
 if b['finite_bits']!=a['finite_bits']:add('paired_C++_source_census',a['unit']+':'+a['loop'],int(b['finite_bits']),int(a['finite_bits']),json.dumps(a,separators=(',',':')))
add('source_proof','unsorted_scan_state_bits',224,62,'224 is the withheld absolute-value-only trial; 62 follows the cursor period and all exit/control dependencies; no guessed input bound')
add('source_proof','preconditions','','unchanged','existing MustProgress, deterministic ordinary source effects and no writes; leaf loops only; preserve original operations and source exits')
control=json.load(open(raw/'controls/summary.json'));assert control['native']=='cases=65536 pairs=131072 balanced=1\n'
add('host_controls','function_pairs','',131072,'two arithmetic functions; all 256 byte starts and all 256 exit visits; source results and balanced iterator lifetimes match')
add('host_controls','arithmetic_source_representations',control['counts']['before']['scan'],control['counts']['after']['scan'],'initializer call sites: two-digit source representation becomes one digit; result accumulator is retained')
assert 'CONTROL_DEPENDENCIES_PASS pairs=10'in(raw/'dependency-controls.log').read_text()
for x in csv.DictReader(open(raw/'dependency-controls/control-dependencies.csv')):add('dependency_controls',x['function']+':'+x['arm'],int(x['expected']),int(x['actual']),'output-only state reduces; control-dependent values/reachability, merges, nonaffine cursors and mutable cells retain full state; volatile, missing progress and opaque calls refuse')
execution=json.load(open(raw/'graph-unsorted-summary.json'));assert len(execution)==4
for x in execution:
 if x['arm']=='after':assert x['cases']==4096 and x['return_and_all_bytes_equal']and x['object_bytes']==864
 add('KVM_differential',x['function']+'_'+x['arm'],'',x['cases'],json.dumps(x,separators=(',',':')))
add('KVM_differential','oracle_and_execution','','separate native #10 / eBPF #6','both original Linux functions preserved; BPF rebuilt from unbound IR against actual matching #6 BTF; compare return and every observed policy/table byte; no binding edits')
text=(raw/'verify.log').read_text()
for a in ['before','after']:
 q=re.search(r'^'+a+r' roots (\d+) reused (\d+) KVM (\d+)',text,re.M);assert q;add('fresh_KVM_load_requests',a,'',int(q[3]),q[2]+' exact full-ELF/field-authority reuses')
add('diagnostic_loader','maximum_verbose_storage','','64 MiB','same configured verbose storage as earlier measurements; new collector retains explicit successes across logging retries; no verifier or analysis-budget change')
add('fixture_preparation','initial_parallel_setup','','retried','initial symlink creation raced before a fixture could be prepared; shared tools initialized before independent compilation; failed host-preparation log retained, no KVM credit')
assert not json.load(open(raw/'source-drift.json'));add('source_build','matching_project_dependencies','',len(json.load(open(raw/'tested-dependencies.json'))))
add('compiler','identity','','LLVM 18.1.3; BPF v3','C++ LLVM CFG/SSA proof; ordinary pipeline and linker; known pure integer abs intrinsic retained')
add('admission_kernel','identity','','Linux 7.1.8 #10','actual KVM; existing MAX_SUBPROGS=2048 versus upstream 256 and approved typed-store/global-contract extensions')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=cols,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('**Compiler gain: +1 admitted body/+2 complete closures, now 3,409/3,241 (15,341/20,965 compiled).** Generic C++ read-only loop analysis derives the period of exit values and exit reachability, preserving output accumulators and the existing source progress/effect requirements. Forty-two paired relinks admit `cpufreq_table_index_unsorted` and complete its closure plus `__resolve_freq`, with no losses. Controls pass 131,072 host function comparisons and ten paired dependency groups. Both Linux functions match native Linux on 4,096 KVM inputs each, including returns and all 864 observed bytes. The preceding HID evidence correction contributes a separate +2 bodies/+2 closures. Admission uses #10 with its existing extensions/limit; execution uses matching-BTF #6. [CSV](comparison.csv); raw: `results/p-affine-control-state-20261023/`. The existing Git index lock blocks commit/push.\n')
print('report',len(rows),'rows', (out/'comparison.csv').stat().st_size,'bytes')

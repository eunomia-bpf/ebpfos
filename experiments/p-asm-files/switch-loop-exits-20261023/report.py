from pathlib import Path
import collections,csv,gzip,json,re
r=Path('/workspaces/repository');raw=r/'results/p-switch-loop-exits-20261023';out=r/'experiments/p-asm-files/switch-loop-exits-20261023'
m=json.load(open(raw/'measurement-summary.json'));metrics=m['metrics'];columns=['kind','item','before','after','delta','detail'];rows=[]
def add(kind,item,before='',after='',detail=''):
 rows.append(dict(zip(columns,[kind,item,before,after,after-before if isinstance(before,int)and isinstance(after,int)else'',detail])))
for item,key in [('admitted_original_bodies','named'),('complete_original_closures','closure_complete')]:
 add('whole_image',item,metrics['retained'][key],metrics['after'][key])
 add('isolated_rule',item,metrics['before'][key],metrics['after'][key])
add('whole_image','compiled_original_units',15341,15341,'20965 original image functions')
closed=set(json.load(open(r/'results/p-source-address-arithmetic-20261022/actual-source-closed.json')))
for message,label in [('R1 type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_','typed_entry'),('The sequence of 8193 jumps is too complex.','jump_depth')]:
 counts=[]
 for p in [r/'results/p-multidigit-source-counters-20261023/retained-image-state.json',raw/'after-image-state.json']:
  xs=json.load(open(p));counts.append(sum(x['function']in closed and not x.get('admitted')and(x.get('load_verifier_message')or x.get('verifier_message')or '')==message for x in xs))
 add('source_closed_unadmitted_frontier',label,*counts,'4739 source-closed roots; exact retained first failure: '+message)
for kind,key in [('new_complete_closure','whole_image_gains'),('lost_complete_closure','whole_image_losses'),('new_admitted_body','body_gains'),('lost_admitted_body','body_losses')]:
 for n in m[key]:add(kind,n,0 if kind.startswith('new')else 1,1 if kind.startswith('new')else 0)
pairs={a:{x['function']:x for x in json.load(open(raw/a/'verdicts.json'))}for a in ['before','after']};changed=transitions=0
message=lambda x:x.get('load_verifier_message')or x.get('verifier_message')or x.get('load_verifier_note','')
for n,b in sorted(pairs['before'].items()):
 a=pairs['after'][n];i=str(a['id']);paths=[raw/arm/'load-objects'/(i+'.o.gz')for arm in ['before','after']];different=all(p.exists()for p in paths)and gzip.decompress(paths[0].read_bytes())!=gzip.decompress(paths[1].read_bytes());changed+=different;transitions+=message(a)!=message(b)
 detail=dict(id=a['id'],ELF_changed=different,before_failure=message(b),after_failure=message(a),before_failed_subprogram=b.get('failed_subprogram'),after_failed_subprogram=a.get('failed_subprogram'),before_own_body=b.get('own_body_verdict'),after_own_body=a.get('own_body_verdict'))
 add('paired_root',n,b.get('rc','setup_refusal'),a.get('rc','setup_refusal'),json.dumps(detail,separators=(',',':')))
for arm in ['before','after']:
 for key in ['roots','candidates','program_loads','closed_program_loads']:add('cohort_'+arm,key,'',metrics[arm][key])
 for barrier,count in sorted(metrics[arm]['stops'].items()):add('next_barriers_'+arm,barrier,'',count)
add('cohort','changed_ELFs','',changed);add('cohort','changed_first_failure_messages','',transitions)
add('next_barrier','__resolve_freq','own-body jump depth','cpufreq_table_index_unsorted jump depth','own body independently admitted; callee is not admitted, so no new complete closure or execution')
for x in csv.DictReader(open(raw/'census.csv')):add('C++_switch_exit_census',x['unit']+':'+x['loop'],'',int(x['state_bits']),json.dumps(x,separators=(',',':')))
summary=json.load(open(raw/'all-compile-summary.json'))
add('source_recompile','selected_jump_depth_owners',sum(x['before']['stage']=='compiled'for x in summary.values()),sum(x['after']['stage']=='compiled'for x in summary.values()),'all 62 compiled; selected 3 switch-exit owners plus affected source-closed/admitted ancestors for relink')
add('representation','source_exit','branch only','branch or switch','source bound, original successors and conditions unchanged; exit values dominate the unconditional latch; repeated exit edges receive one cleanup per predecessor/destination pair')
control=json.load(open(raw/'controls/summary.json'));assert control['native']=='cases=196608 balanced=1\n';assert control['counts']['before']['scan']==0 and control['counts']['after']['scan']==1
add('host_controls','switch_exit_inputs','',196608,'separate original/baseline/candidate native executables; three exit tags, all 256 starts and all 256 exit visits; returns match and iterator lifetimes balance')
add('host_controls','excluded_source_groups','',control['exclusions'],'volatile read, missing source progress and nondominating switch remain unchanged')
assert 'COMPLETED,61,errors,0'in(raw/'regressions.log').read_text();add('host_controls','existing_loop_cases','',61)
execution=json.load(open(raw/'graph-hid-summary.json'))
for x in execution:
 name=x['function'];arm=x['arm'];detail=dict(x)
 if x['cases']:assert name=='cpufreq_frequency_table_get_index'and arm=='after'and x['cases']==4096 and x['return_and_all_bytes_equal']
 else:
  log=(raw/'graph-hid-l1'/(name+'-'+arm+'.verifier')).read_text();detail['failure']='pointer store: stored value is not a BTF pointer'if 'pointer store: stored value is not a BTF pointer'in log else 'The sequence of 8193 jumps is too complex.'
 add('KVM_differential',name+'_'+arm,'',x['cases'],json.dumps(detail,separators=(',',':')))
add('KVM_differential','execution_build','','matching #6 BTF','unbound source compiled normally against actual execution image; native original Linux IR runs separately on #10; source function unchanged by fixture')
add('KVM_differential','observed_cpu_frequency_bytes','',864,'private policy and table objects; successful, absent, invalid and sentinel frequencies; return and every byte match on 4096 inputs')
add('KVM_differential','observed_acpi_bytes','',296,'4096 native inputs complete; both eBPF fixtures refuse at the existing stack-pointer store to a typed kernel global on execution image #6; zero ACPI execution credit')
initial=raw/'prepare-execution-initial.log';assert 'live Linux allocation lacks real kernel storage'in initial.read_text();add('fixture_preparation','initial_unmarked_private_inputs','refused','fixed','used existing graph-fixture builder retaining explicit private program-storage role; source allocations and contracts unchanged; failed preparation log retained')
text=(raw/'verify.log').read_text()
for arm in ['before','after']:
 match=re.search(r'^'+arm+r' roots (\d+) reused (\d+) KVM (\d+)',text,re.M);assert match;add('fresh_KVM_load_requests',arm,'',int(match[3]),match[2]+' exact full-ELF/field-authority reuses; no kernel or budget changes')
# Retain the two diagnostics preceding the applicable compiler repair.
entry=r/'results/p-optional-entry-contracts-20261023'
add('C++_entry_census','largest_typed_entry_owners','',len(json.load(open(entry/'candidate-names.json'))),'installed and current-source units; no complete source access proof for broader bounded-memory ABI')
for x in csv.DictReader(open(entry/'census.csv')):
 assert not any(int(x[k])for k in ['scalar_closed','optional_closed','representation_reader'])
 add('C++_entry_formal',x['function']+':'+x['index']+':'+x['arm'],'',int(x['record_bytes']),json.dumps(x,separators=(',',':')))
pointer=r/'results/p-pointer-iterator-state-20261023';pm=json.load(open(pointer/'measurement-summary.json'))
for key in ['named','closure_complete']:add('withheld_pointer_trial',key,pm['metrics']['before'][key],pm['metrics']['after'][key],'4 source owners/40 paired relinks; no changed first failure; no pointer reconstruction installed')
assert 'POINTER_HOST_PASS pairs=49152 boundary_pairs=24 negative_groups=16'in(pointer/'controls.log').read_text();add('withheld_pointer_host_controls','pairs','',49152,'24 carry-boundary pairs and 16 negative groups also pass; host diagnostics only')
add('compiler','identity','','LLVM 18.1.3; BPF v3','C++ generic CFG/SSA lowering and normal linking/codegen')
add('admission_kernel','identity','','Linux 7.1.8 #10','real KVM; existing MAX_SUBPROGS=2048 versus upstream 256 and approved typed-store/global-contract extensions; no verifier/budget change')
add('tested_source','project_dependencies','',len(json.load(open(raw/'tested-dependencies.json'))),'265 distinct compiler dependencies match installed source; raw source-drift.json is empty')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('**Whole-image gain: +3 admitted bodies/+2 complete closures, now 3,405/3,236 (15,341/20,965 compiled).** Generic C++ loop lowering now accepts a dominating switch exit while preserving source conditions, exit values and iterator cleanup. Thirty-nine paired KVM relinks admit `acpi_ns_get_internal_name_length`, `cpufreq_frequency_table_get_index` and the body of `__resolve_freq`; the latter next stops in `cpufreq_table_index_unsorted`. No measured bodies or closures are lost; jump-depth refusals in the source-closed frontier fall from 62 to 59. Controls pass 196,608 host cases and 61 existing cases. CPU-frequency code matches native Linux on 4,096 KVM inputs and all 864 observed bytes; ACPI execution remains blocked by its typed-global stack-pointer store on execution image #6. Admission uses #10 with its existing verifier extensions/limit. [CSV](comparison.csv); raw: `results/p-switch-loop-exits-20261023/`, `results/p-optional-entry-contracts-20261023/`, `results/p-pointer-iterator-state-20261023/`. The existing Git index lock blocks commit/push.\n')
(raw/'paired-summary.json').write_text(json.dumps(dict(changed_ELFs=changed,changed_first_failures=transitions,CSV_rows=len(rows)),indent=2));print('report',len(rows),'rows', (out/'comparison.csv').stat().st_size,'bytes')

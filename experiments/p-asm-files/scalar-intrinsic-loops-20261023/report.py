from pathlib import Path
import collections,csv,gzip,json,re
r=Path('/workspaces/repository');raw=r/'results/p-scalar-intrinsic-loops-20261023';out=r/'experiments/p-asm-files/scalar-intrinsic-loops-20261023';m=json.load(open(raw/'identity-measurement-summary.json'));metrics=m['metrics'];cols=['kind','item','before','after','delta','detail'];rows=[]
def add(kind,item,b='',a='',detail=''):
 rows.append(dict(zip(cols,[kind,item,b,a,a-b if isinstance(a,int)and isinstance(b,int)else'',detail])))
for label,key in [('admitted_original_bodies','named'),('complete_original_closures','closure_complete')]:
 add('whole_image',label,metrics['retained'][key],metrics['after'][key]);add('isolated_rule',label,metrics['before'][key],metrics['after'][key])
assert not m['body_losses']and not m['whole_image_losses'];assert m['metrics']['after']['named']==3406 and m['metrics']['after']['closure_complete']==3237
add('whole_image','compiled_original_units',15341,15341,'20965 original image functions; no new source bodies')
for kind,key in [('new_body','body_gains'),('lost_body','body_losses'),('new_complete_closure','whole_image_gains'),('lost_complete_closure','whole_image_losses')]:
 for n in m[key]:add(kind,n,kind.startswith('lost'),kind.startswith('new'))
pair={a:{x['function']:x for x in json.load(open(raw/arm/'verdicts.json'))}for a,arm in [('before','identity-before'),('after','identity')]};message=lambda x:x.get('load_verifier_message')or x.get('verifier_message')or x.get('load_verifier_note','');changed=0
for n,b in sorted(pair['before'].items()):
 a=pair['after'][n];i=str(a['id']);different=gzip.decompress((raw/'identity-before/load-objects'/(i+'.o.gz')).read_bytes())!=gzip.decompress((raw/'identity/load-objects'/(i+'.o.gz')).read_bytes());changed+=different
 detail=dict(id=a['id'],ELF_changed=different,before_failure=message(b),after_failure=message(a),before_own_body=b.get('own_body_verdict'),after_own_body=a.get('own_body_verdict'),before_failed_subprogram=b.get('failed_subprogram'),after_failed_subprogram=a.get('failed_subprogram'),exact_reuse=a.get('identical_reused'))
 add('paired_root',n,b.get('rc','setup_refusal'),a.get('rc','setup_refusal'),json.dumps(detail,separators=(',',':')))
for a in ['before','after']:
 for key in ['roots','candidates','program_loads','closed_program_loads']:add('cohort_'+a,key,'',metrics[a][key])
 for barrier,count in metrics[a]['stops'].items():add('next_barriers_'+a,barrier,'',count)
add('cohort','changed_ELFs','',changed)
for n in ['hidinput_getkeycode','hidinput_locate_usage']:add('load_only',n,'jump-depth stop','load succeeds; body not independently verified','no named-body or complete-closure credit; raw logs and subprogram evidence retained')
for n in ['cpufreq_generic_frequency_table_verify','hidinput_setkeycode']:
 x=pair['after'][n];add('next_barrier',n,'',message(x))
before=list(csv.DictReader(open(r/'results/p-loop-frontier-cfg-20261023/census.csv')));after=list(csv.DictReader(open(raw/'census.csv')))
for b,a in zip(before,after):
 assert b['unit']==a['unit']and b['loop']==a['loop'];detail=dict(a);detail['trial']='absolute value plus BPF identity; only identity is installed'
 add('C++_loop_census',a['unit']+':'+a['loop'],int(b['finite_bits']),int(a['finite_bits']),json.dumps(detail,separators=(',',':')))
add('C++_loop_census','owners_examined','',59,'largest actionable source-closed jump-depth class; typed-entry class remains 153 without a broader source memory proof')
control=json.load(open(raw/'identity-controls/summary.json'));assert control['native']=='cases=65536 balanced=1\n'and control['exclusions']==4
add('host_controls','arithmetic_inputs','',65536,'all 256 byte starts and all 256 exit visits; expected arithmetic and balanced iterator lifetimes match before and after; only host adapter replaces target identity intrinsic')
add('host_controls','excluded_groups','',4,'volatile reads, missing progress, nondominating exit and still-unsupported absolute-value intrinsic')
assert 'COMPLETED,64,errors,0'in(raw/'identity-regressions.log').read_text();add('host_controls','classification_and_existing_cases','',64,'integer identity accepted; pointer operands refused; absolute value remains excluded')
add('host_control_repair','initial_iterator_model','begin+1 first','begin first','failed model/output retained in controls-initial; model now initializes begin-1 and returns NULL before end; product arithmetic was unchanged')
execution=json.load(open(raw/'graph-hid-summary.json'));assert len(execution)==2
for x in execution:
 if x['arm']=='after':assert x['cases']==4096 and x['return_and_all_bytes_equal']and x['object_bytes']==136
 add('KVM_differential',x['function']+'_'+x['arm'],'',x['cases'],json.dumps(x,separators=(',',':')))
assert all(json.load(open(raw/'identity-execution-artifact-equivalence.json'))[k]for k in ['full_ELF_equal','requests_unchanged','layout_unchanged'])
add('execution_reuse','installed_identity_fixture','identical','identical','full ELF, request bytes and layout equal the tested candidate; actual matching #6 BTF; 4096 inputs compare returns and all 136 observed bytes against separately run original native Linux on #10')
broad=json.load(open(raw/'measurement-summary.json'))
for a in ['before','after']:
 for key in ['named','closure_complete','program_loads']:add('withheld_abs_trial_'+a,key,'',broad['metrics'][a][key],'9 paired roots; this bank is not installed')
for key in ['body_gains','body_losses','whole_image_gains','whole_image_losses']:
 for name in broad[key]:add('withheld_abs_trial_'+key,name,'',1)
for x in json.load(open(raw/'graph-unsorted-summary.json')):
 log=(raw/'graph-unsorted-l1'/(x['function']+'-'+x['arm']+'.verifier')).read_text();failure='processed 1000001 instructions'if 'Processed 1000001 insn'in log else '8193-jump sequence limit'
 add('withheld_abs_KVM_differential',x['function']+'_'+x['arm'],'',x['cases'],failure+'; zero execution credit; 4096 native inputs completed separately')
add('measurement_repair','initial_identity_body_sets','stale broad-trial file','identity-trial file','initial result preserved; final per-arm body-set sizes are asserted equal to the headline before reporting gains/losses')
text=(raw/'verify-fast.log').read_text()
for a in ['before','after']:
 q=re.search(r'^'+a+r' roots (\d+) reused (\d+) KVM (\d+)',text,re.M);assert q;add('fresh_KVM_load_requests',a,'',int(q[3]),q[2]+' exact full-ELF/field-authority reuses; the 5-root installed pair reuses matching completed verdicts')
add('KVM_transport','initial_raw_log_transfer','interrupted','identical ELF retry completed','owned slow serial transfer stopped after results generation; incomplete raw serial retained; no verdict credited from that attempt; retry changed only serial baud')
add('compiler','identity','','LLVM 18.1.3; BPF v3','C++ finite-state loop analysis accepts the existing scalar BPF identity intrinsic; source bounds, conditions, operations and verifier budgets unchanged')
add('admission_kernel','identity','','Linux 7.1.8 #10','real KVM; existing MAX_SUBPROGS=2048 versus upstream 256 and approved typed-store/global-contract extensions')
add('source_build','matching_project_dependencies','',len(json.load(open(raw/'tested-dependencies.json'))),'265 frozen compiler dependencies; no installed-source drift')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=cols,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('**Whole-image gain: +1 admitted body/+1 complete closure, now 3,406/3,237 (15,341/20,965 compiled).** Generic C++ finite-state loop analysis now recognizes LLVM’s scalar BPF identity intrinsic. Five paired relinks admit `cpufreq_frequency_table_verify`; two HID programs load without independent body evidence and receive no body/closure credit. No measured bodies or closures are lost. Controls pass 65,536 arithmetic inputs, 64 regression/classification cases and 4,096 native/eBPF policy inputs with equal returns and all 136 observed bytes. The absolute-value trial is withheld after an instruction-analysis stop and loss of earlier body evidence. Admission uses #10 with its existing extensions/limit; execution uses matching-BTF #6. [CSV](comparison.csv); raw: `results/p-scalar-intrinsic-loops-20261023/` and `results/p-loop-frontier-cfg-20261023/`. The existing Git index lock blocks commit/push.\n')
print('report',len(rows),'rows', (out/'comparison.csv').stat().st_size,'bytes')

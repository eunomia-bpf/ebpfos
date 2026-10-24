from pathlib import Path
import csv,json,collections,gzip,re
r=Path('/workspaces/repository');raw=r/'results/p-bit-clear-induction-20261022';out=Path(__file__).resolve().parent
m=json.load(open(raw/'measurement-final-summary.json'));assert not m['gains']and not m['losses']
assert m['metrics']['baseline']['named']==m['metrics']['v7']['named']==3399
assert m['metrics']['baseline']['closure_complete']==m['metrics']['v7']['closure_complete']==3232
columns=['kind','item','before','after','delta','detail'];rows=[]
def add(kind,item,before='',after='',detail=''):
 rows.append(dict(zip(columns,[kind,item,before,after,after-before if isinstance(before,int)and isinstance(after,int)else'',detail])))
for key in ['named','closure_complete','roots','candidates','program_loads','closed_program_loads']:add('paired_final',key,m['metrics']['baseline'][key],m['metrics']['v7'][key])
add('installed_whole_image','compiled_units',15341,15341,'20965 original image functions; no compiler candidate installed')
pair={a:{x['function']:x for x in json.load(open(raw/a/'verdicts.json'))}for a in ['baseline','v7']};changed_elf=0
for n,b in sorted(pair['baseline'].items()):
 a=pair['v7'][n];before=b.get('load_verifier_message')or b.get('verifier_message','');after=a.get('load_verifier_message')or a.get('verifier_message','');assert before==after,(n,before,after)
 add('paired_root',n,b.get('load_verifier_class')or b.get('verifier_class')or b.get('verification'),a.get('load_verifier_class')or a.get('verifier_class')or a.get('verification'),json.dumps(dict(before_rc=b.get('rc'),after_rc=a.get('rc'),before_instructions=b.get('load_instructions'),after_instructions=a.get('load_instructions'),before_failure_instruction=b.get('verifier_instruction'),after_failure_instruction=a.get('verifier_instruction'),message=after),separators=(',',':')))
 files=[raw/arm/'load-objects'/(str(a['id'])+'.o.gz')for arm in ['baseline','v7']]
 if all(p.exists()for p in files):
  different=gzip.decompress(files[0].read_bytes())!=gzip.decompress(files[1].read_bytes());changed_elf+=different;add('final_ELF_change',n,'',int(different),'full ELF byte comparison; no changed first diagnostic')
add('final_cohort','changed_ELFs','',changed_elf)
for arm in ['baseline','v7']:
 q=re.search(r'^'+arm+r' roots (\d+) reused (\d+) KVM (\d+)',(raw/'verify-final.log').read_text(),re.M);assert q;add('KVM_loads',arm,'',int(q[3]),'exact full-ELF and field-authority reuses '+q[2]+'; all 74 original roots retained')
plan=json.load(open(raw/'plan-v6.json'));add('census','opaque_iterator_frame_owners','',len(plan['changed']),'C++ scan of 15341 retained units; an additional constant eight-byte slot must remain inside its allocation; ordinary memory, variable/unaligned/outside slots and escapes refuse')
state=json.load(open(r/'results/p-shift-loop-progress-20261022/retained-image-state.json'));byid={str(x['id']):x for x in state}
for x in csv.DictReader(open(raw/'gate-census-v4.csv')):add('frame_census',byid[x['id']]['function'],'',x['id'])
for arm in ['after','v2','v3','v4','v5']:
 vals=json.load(open(raw/arm/'verdicts.json'));add('earlier_bitmap_trial',arm,'',sum(x.get('rc')==0 for x in vals),'7 roots, 6 loadable; 1 existing accepted load; source bit-clearing bounds, rank reconstruction and iterator frame variants remain outside product')
for key,path,marker,count in [('opaque_frame','opaque-final-controls.log','OPAQUE_ITERATOR_STACK_PASS cases=15',15),('bit_clear_bound','proof-controls.log','COMPLETED,15,errors,0',15),('loop_regressions','regressions.log','29 existing controls pass',29)]:
 assert marker in(raw/path).read_text();add('host_compiler_control',key,count,count,'compiler diagnostic; no original-kernel execution credit')
for key,folder in [('bit_clear_induction','induction-controls'),('logical_shift_regression','shift-regressions')]:
 s=json.load(open(raw/folder/'summary.json'));assert s['outputs_equal']and s['idempotent'];add('host_compiler_control',key,3,3,'12288 original-C/transformed-IR pairs with host iterator stubs');add('host_function_pairs',key,s['host_pairs'],s['host_pairs'])
assert 'ORDINAL_EXHAUSTIVE_PASS cases=1047040'in(raw/'ordinal-controls.log').read_text();add('host_formula_cases','clear_lowest_set_bits',1047040,1047040,'independent iterative oracle; widths 1/8/16/32/64, exhaustion and large ordinals; arithmetic stays outside product')
for x in json.load(open(raw/'hid-execution-audit.json')):add('KVM_HID_fixture',x['label'],'',x['completed_cases'],json.dumps(x,separators=(',',':')))
add('KVM_differential','completed_native_eBPF_pairs',0,0,'original canonical HID oracle completes 4096 cases; before/after BPF fixtures load, then BPF_PROG_TEST_RUN returns -524 with no completed cases')
readonly=r/'results/p-readonly-object-inputs-20261022';entry_count=len((readonly/'inputs.tsv').read_text().splitlines());entries=list(csv.DictReader(open(readonly/'census.csv')));candidates=[x for x in entries if x['candidate']];assert len(candidates)==2 and all(x['readonly']=='0'for x in candidates)
add('typed_input_census','roots','',entry_count,'C++ inspection; memory-map values are not typed kernel object producers')
add('typed_input_census','record_formals','',len(entries),'two matches are const futex_q_init for writing parameters, supplying no valid readonly producer')
for x in entries:add('typed_record',x['function']+':'+x['argument'],'',x['candidate']or 'none',json.dumps(x,separators=(',',':')))
for x in json.load(open(readonly/'replay/verdicts.json')):add('stack_argument_replay',x['function'],'',x.get('verifier_message'),'fresh KVM refusal; original scalar-packet address versus retained callable-register input remains unresolved')
arithmetic=r/'results/p-source-address-arithmetic-20261022';a=json.load(open(arithmetic/'measurement-summary.json'));assert not a['gains']and not a['losses'];add('arithmetic_inlining','paired_roots',a['metrics']['before']['roots'],a['metrics']['after']['roots'],'6 source candidates, 2 accepted loads in both arms; no installed change')
for key in ['named','closure_complete']:add('arithmetic_inlining',key,a['metrics']['before'][key],a['metrics']['after'][key])
assert 'ADDRESS_SCALAR_CONTROLS_PASS cases=21'in(arithmetic/'controls.log').read_text();add('host_compiler_control','acyclic_scalar_inlining',21,21)
closed=set(json.load(open(arithmetic/'actual-source-closed.json')));add('M2_graph','actual_source_closed_originals','',len(closed),'source closure computed from compiled definitions and actual M2 edges, including indirect/missing callees; absence of a saved closure_blocker does not prove source closure')
frontier=[x for x in state if x['function']in closed and not x.get('admitted')]
for key,count in collections.Counter(x.get('load_verifier_class',x.get('verifier_class','unmeasured'))for x in frontier).most_common():add('source_closed_first_class',key,'',count,'unmeasured means no saved first failure, not a verifier rejection')
for x in json.load(open(raw/'transport-benchmark.json')):add('diagnostic_transport',x['codec'],'',x['seconds'],str(x['bytes'])+' bytes; stronger compression costs 323 seconds and is not adopted; verifier objects, limits and logs unchanged')
add('toolchain','LLVM','','18.1.3; BPF v3','frozen source-v7 compiler tested against original retained units; no live product files changed')
add('kernel','coverage_and_HID','','Linux 7.1.8 #10','legacy MAX_SUBPROGS=2048 versus upstream 256; upstream-stock complete admission remains open; execution test returns -524')
add('publication','existing_index_lock','','blocked','inode 2360920 since 2026-10-21 10:14:32 UTC; no lock removed; one analysis commit queued behind 41 earlier steps')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('**74 paired relinks gain 0 bodies/0 complete closures**, with no losses or changed first failures: coverage stays **15,341/20,965 compiled units, 3,399 admitted bodies and 3,232 complete closures**. A C++ census finds 20 units where iterator-array addresses prevent induction reconstruction; correcting that classification changes '+str(changed_elf)+' ELFs but leaves the jump/instruction-limit stops. Bit-clearing reconstruction and arithmetic inlining also gain nothing; all candidates remain outside product. The typed-input census checks 190 roots and finds no usable constant-object producer. Both HID fixtures load, but execution requests return `-524`; **zero differential pairs** complete. [CSV](comparison.csv) retains controls, next barriers and kernel limitations. Raw: `results/p-bit-clear-induction-20261022/`, `results/p-readonly-object-inputs-20261022/`, `results/p-source-address-arithmetic-20261022/`. The existing Git index lock blocks commit/push.\n')
print('unchanged whole-image coverage; CSV',len(rows),'rows',(out/'comparison.csv').stat().st_size,'bytes; changed ELFs',changed_elf)

from pathlib import Path
import collections,csv,gzip,json,re
r=Path('/workspaces/repository');raw=r/'results/p-loop-state-refresh-20261023';out=r/'experiments/p-asm-files/loop-state-refresh-20261023'
m=json.load(open(raw/'measurement-summary.json'));metrics=m['metrics'];rows=[];cols=['kind','item','before','after','delta','detail']
def add(k,n,b='',a='',detail=''):
 rows.append(dict(zip(cols,[k,n,b,a,a-b if isinstance(a,int)and isinstance(b,int)else'',detail])))
for title,key in [('admitted_original_bodies','named'),('complete_original_closures','closure_complete')]:
 add('whole_image_relink',title,metrics['retained'][key],metrics['after'][key]);add('paired_relink',title,metrics['before'][key],metrics['after'][key])
add('whole_image','compiled_original_units',15341,15341,'20965 original image functions; source compilation already existed')
for kind,key in [('new_body','body_gains'),('lost_body','body_losses'),('new_complete_closure','whole_image_gains'),('lost_complete_closure','whole_image_losses')]:
 for n in m[key]:add(kind,n,0 if kind.startswith('new')else 1,1 if kind.startswith('new')else 0)
pair={a:{x['function']:x for x in json.load(open(raw/a/'verdicts.json'))}for a in ['before','after']};targets=set(json.load(open(raw/'candidate-names.json')))
def stop(x):
 if x.get('rc')==0:return 'loaded'
 return x.get('load_verifier_message')or x.get('verifier_message')or x.get('load_verifier_note')or x.get('verifier_note')or x.get('verification','unmeasured')
def classify(x):return 'loaded'if x.get('rc')==0 else x.get('load_verifier_class')or x.get('verifier_class')or x['verification']
changed=0
for n,b in sorted(pair['before'].items()):
 a=pair['after'][n];ident=str(a['id']);p=raw/'before/load-objects'/(ident+'.o.gz');q=raw/'after/load-objects'/(ident+'.o.gz');different=(gzip.decompress(p.read_bytes())if p.exists()else None)!=(gzip.decompress(q.read_bytes())if q.exists()else None);changed+=different
 detail=dict(id=a['id'],target_8193_jump_root=n in targets,ELF_changed=different,before_stop=stop(b),after_stop=stop(a),before_own_body=b.get('own_body_verdict'),after_own_body=a.get('own_body_verdict'),before_failed_subprogram=b.get('failed_subprogram'),after_failed_subprogram=a.get('failed_subprogram'),before_instructions=b.get('load_instructions'),after_instructions=a.get('load_instructions'))
 add('paired_root',n,b.get('rc','entry_refusal'),a.get('rc','entry_refusal'),json.dumps(detail,separators=(',',':')))
for arm in ['before','after']:
 for key in ['roots','candidates','program_loads','closed_program_loads']:add('cohort_'+arm,key,'',metrics[arm][key])
 for key,value in collections.Counter(classify(x)for x in pair[arm].values()).items():add('first_stop_'+arm,key,'',value)
 for key,value in collections.Counter(classify(pair[arm][n])for n in targets).items():add('target_first_stop_'+arm,key,'',value)
 fresh=re.search(r'^'+arm+r' roots (\d+) reused (\d+) KVM (\d+)',(raw/'verify.log').read_text(),re.M);assert fresh;add('fresh_KVM_loads',arm,'',int(fresh[3]),fresh[2]+' exact full-ELF and field-authority reuses')
add('cohort','changed_ELFs','',changed)
closed=set(json.load(open(r/'results/p-source-address-arithmetic-20261022/actual-source-closed.json')));original=set(json.load(open(r/'results/p-pointer-results-20261020/original-names.json')));closed&=original
for arm,path in [('installed_before',r/'results/p-affine-control-state-20261023/retained-image-state.json'),('after',raw/'after-image-state.json')]:
 counts=collections.Counter(classify(x)for x in json.load(open(path))if x['function']in closed and not x.get('admitted'))
 for key,value in counts.items():add('whole_image_unadmitted_source_closed_'+arm,key,'',value,'First observed load/entry failure; independent body admission excludes admitted bodies even when a callee still fails')

remaining={n for n in targets if '8193 jumps'in stop(pair['after'][n])};moved=targets-remaining
add('target_roots','first_stop_8193_jumps',len(targets),len(remaining),'Counts refer to first observed failure, not all reachable verifier problems')
for n in sorted(moved):add('left_8193_first_stop',n,'8193 jumps',stop(pair['after'][n]))
add('entry_refusal','acpi_is_pnp_device',stop(pair['before']['acpi_is_pnp_device']),stop(pair['after']['acpi_is_pnp_device']),'Refresh acpi_pnp_match to current generic source transport ABI; original acpi_is_pnp_device body unchanged')
add('entry_refusal','acpi_pnp_init',stop(pair['before']['acpi_pnp_init']),stop(pair['after']['acpi_pnp_init']))
assert not json.load(open(raw/'source-drift.json'))
add('compiler','project_dependencies_matching_current_source','',len(json.load(open(raw/'tested-dependencies.json'))))
add('compiler','identity','','LLVM 18.1.3; BPF v3','Existing C++ source induction/finite-state/ABI passes, applied to installed older units; no new compiler rule installed in this step')
add('discarded_prototype','merge_control_projection','','0 census changes','Diagnostic prototype only; not installed or included in measured compiler')
comparisons=json.load(open(raw/'graph-bitmaps-summary.json'));assert len(comparisons)==4
for x in comparisons:
 assert x['cases']==4096 and x['rc']==0 and x['return_and_all_bytes_equal'] and x['matching_execution_image_source_build']
 add('KVM_differential',x['function'],'',x['cases'],json.dumps(x,separators=(',',':')))
add('KVM_differential','total_function_inputs','',16384,'Original Linux IR unchanged; compare returns and all 256/512/768 observed bytes; native #10 and eBPF #6 run separately; BPF source rebuilt against matching #6 BTF')
add('native_oracle','assembly_dependency','','canonical arch/x86/lib/hweight.o','Original assembled object from canonical assembly-source-objects.tar.gz; initial host oracle link failed because __sw_hweight64 has no IR body; no replacements, no native/eBPF coexistence')
add('baseline_relink_gain','match_string',0,1,'Input compiled unit unchanged; current linker emits 257 instructions versus retained 209; own body admitted, strcmp still rejected for an infinite loop; not an evidence-only correction')
add('admission_kernel','identity','','Linux 7.1.8 #10','Actual KVM; existing MAX_SUBPROGS=2048 versus upstream 256 and approved typed-store/global-contract extensions; no verifier budget changes')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=cols,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
b=metrics['retained'];a=metrics['after'];gain=a['named']-b['named'];closure_gain=a['closure_complete']-b['closure_complete'];losses=len(m['body_losses'])+len(m['whole_image_losses'])
text=f'**Refresh gain: {gain:+d} admitted bodies/{closure_gain:+d} complete closures; whole image {a["named"]:,}/{a["closure_complete"]:,} (15,341/20,965 compiled).** Rebuilding 55 jump-limit roots and relinking 173 roots applies existing generic C++ induction and ABI fixes: nine roots leave the 8,193-jump first stop, two ABI refusals disappear, and no bodies/closures are lost. Six body gains require rebuilt units; `match_string` gains during relinking of its unchanged input unit. Four bitmap functions match native Linux on 4,096 KVM inputs each, including returns and every observed byte. Admission uses #10 with its existing extensions/limit; execution uses matching-BTF #6. [CSV](comparison.csv); raw: `results/p-loop-state-refresh-20261023/`. The existing Git index lock blocks commit/push.\n'
(out/'analysis.md').write_text(text);print(text);print('CSV',len(rows),'rows',(out/'comparison.csv').stat().st_size,'bytes','losses',losses)

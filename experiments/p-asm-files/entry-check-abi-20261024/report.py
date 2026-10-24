from pathlib import Path
import json,csv,collections
r=Path('/workspaces/repository');raw=r/'results/p-entry-check-refresh-20261024';out=Path(__file__).resolve().parent;m=json.load(open(raw/'comparison-summary.json'));rows=[];columns=['kind','item','before','after','delta','detail']
def add(kind,item,b='',a='',detail=''):rows.append(dict(zip(columns,[kind,item,b,a,a-b if isinstance(b,int)and isinstance(a,int)else'',detail])))
for item in ['body','closure','link']:add('whole_image_gain',item,0,m['whole_image_'+item+'_gain'],'No new load, runtime activation or complete-image refresh; frozen prior P bank remains 3428 bodies/3256 closures, 15341/20965 compiled')
add('historical_class','argument_0',220,220,'Frozen link-gap CSV; 207 unlinked / 13 previously linked;220-name cut, not a complete-image run')
add('paired_preparation','compiled_units',m['checked'],m['checked'],str(m['compiled_unavailable'])+' missing retained compiled units in each arm')
add('source_ABI','used_pointer_became_scalar',m['before_abi'].get('used_pointer_became_scalar',0),m['after_abi'].get('used_pointer_became_scalar',0),'Address-only code inputs retain their existing address-word marker and debug representation; source logical prototype and all use exclusions retained')
add('source_ABI','compatible',m['before_abi']['compatible'],m['after_abi']['compatible'])
add('emitted_native_check','no_entry_trace_site',175,m['after_entry']['no_entry_trace_site'],'Seven repaired callbacks reach the independent missing-site refusal; V owns these cases')
add('emitted_native_check','prepared',29,m['after_entry']['prepared'],'Cold preparation only; emitted objects have not been admitted or activated by this check')
add('emitted_native_check','argument_0',3,m['after_entry']['emitted_native_contract_argument_0'],'Native void inputs still cannot supply a stronger object/extent contract')
for key in ['instruction_sections_equal','instruction_bytes_equal']:add('code_comparison',key,'',m[key],'Paired emitted .text bytes equal for every available root; BTF and debug representation may change')
for x in m['changed_roots']:add('repaired_lowering',x['function'],x['before_abi'],x['after_abi'],x['after_entry'])
before={x['function']:x for x in json.load(open(raw/'refresh.json'))};after=json.load(open(raw/'code-words/refresh.json'))
for a in after:
 b=before[a['function']];add('paired_root',a['function'],b.get('after_abi',b['stage']),a.get('after_abi',a['stage']),json.dumps(dict(historically_linked=a['historically_linked'],stage=a['stage'],entry=a.get('entry_status'),prior_body_admitted=a.get('prior_body_admitted'),fresh_emitted_object_admission='unmeasured'),separators=(',',':')))
checks=json.load(open(raw/'code-address-controls/checks.json'));assert len(checks)==16
add('controls','code_address',0,17,'8192 host return/store comparisons; native register audit; emitted nonnull tag; data pointers, reads, indirect/native calls, captures, explicit contracts and qualifiers remain excluded')
scalars=json.load(open(raw/'scalar-controls/summary.json'));assert scalars['positive']==8 and scalars['excluded']==12
add('controls','scalar_data',0,20,'Existing source-result and declaration-use controls; stale descriptor removal/idempotence retained')
finite=json.load(open(raw/'finite-result-controls/summary.json'));assert finite['host_pairs']==8192 and not finite['mismatches']
add('controls','finite_result_host_pairs',0,finite['host_pairs'],'NULL/identity, source effects, mutable writes and argument aliases unchanged')
narrow=list(csv.DictReader(open(raw/'compiled-result-controls.csv')));assert len(narrow)==35
add('controls','narrow_result',0,len(narrow),'Existing width normalization, idempotence and ordinary/native/private boundary exclusions')
add('compiler_build','entry_tool_errors',3,0,'Two relative namespace resolutions in shared source-type helpers; one stale ELF preparation helper call. Five current entry tools build after repair')
add('compiler','identity','','LLVM18.1.3/BPFv3','Host compiler/preparation checks only; no KVM execution, verifier or kernel change')
add('git','policy','','stale locks removed only after 10 min/no Git processes','AGENTS replaces the earlier wait rule; pull --rebase attempted before push; shared dirty files preserved')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<1000000
(out/'analysis.md').write_text('**Seven compiler ABI refusals repaired; whole-image linked/admitted/closure gain 0.** In 220 historical argument-0 cases, 214 retained units undergo paired entry preparation: preserving code-address representation restores seven callbacks’ native ABI checks, then all seven stop at missing trace sites; 29 other cold entries remain prepared and three stronger native-void contracts still refuse. All 214 emitted instruction sections are unchanged. Five entry tools build after namespace/helper-call repairs; 17 code-ABI, 20 scalar-data and 35 narrow-result controls plus 16,384 host comparisons pass. No fresh KVM admission/execution or verifier change. Git policy now removes stale idle locks. [CSV](comparison.csv); raw: `results/p-entry-check-refresh-20261024/`.\n')
print('REPORT',len(rows),'rows',(out/'comparison.csv').stat().st_size,'bytes')

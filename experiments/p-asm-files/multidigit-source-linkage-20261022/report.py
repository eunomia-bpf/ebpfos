from pathlib import Path
import collections,csv,gzip,json,re

r=Path('/workspaces/repository');raw=r/'results/p-multidigit-source-linkage-20261022';out=Path(__file__).resolve().parent
m=json.load(open(raw/'measurement-summary.json'));assert not m['gains']and not m['losses']
assert m['metrics']['before']['named']==3399 and m['metrics']['after']['named']==3400
assert m['metrics']['before']['closure_complete']==m['metrics']['after']['closure_complete']==3232
columns=['kind','item','before','after','delta','detail'];rows=[]
def add(kind,item,before='',after='',detail=''):
    rows.append(dict(zip(columns,[kind,item,before,after,after-before if isinstance(before,int)and isinstance(after,int)else'',detail])))
for key in ['roots','candidates','program_loads','named','closure_complete']:
    add('candidate_bank',key,m['metrics']['before'][key],m['metrics']['after'][key],'61-root paired comparison; candidate is not installed')
for key,value in [('compiled_originals',15341),('admitted_original_bodies',3399),('complete_original_closures',3232)]:add('installed_bank',key,value,value,'20965 original image functions; no product code change')
add('baseline_correction','fresh_admitted_bodies',3398,3399,'previous trial used older /tmp/p-finite-recursion-reach-20261022/after-compiler/units; current extractor already preserves shared source definitions')
add('baseline_correction','duplicate_mutable_state_refusals',3,0,'current /tmp/p-source-data-linkage-20261022/installed-units; xstate_offsets and memblock now coalesce through existing checked source linkage')
pair={a:{x['function']:x for x in json.load(open(raw/a/'verdicts.json'))}for a in ['before','after']}
changes=0;transitions=0
for name,b in sorted(pair['before'].items()):
    a=pair['after'][name];files=[raw/arm/'load-objects'/(str(b['id'])+'.o.gz')for arm in ['before','after']]
    different=gzip.decompress(files[0].read_bytes())!=gzip.decompress(files[1].read_bytes());changes+=different
    before=b.get('load_verifier_message')or b.get('verifier_message','');after=a.get('load_verifier_message')or a.get('verifier_message','');transitions+=before!=after
    detail=dict(before_rc=b.get('rc'),after_rc=a.get('rc'),before_class=b.get('load_verifier_class')or b.get('verifier_class'),after_class=a.get('load_verifier_class')or a.get('verifier_class'),before_instructions=b.get('load_instructions'),after_instructions=a.get('load_instructions'),ELF_changed=different,before_own_body=b.get('own_body_verdict'),after_own_body=a.get('own_body_verdict'),after_failed_subprogram=a.get('failed_subprogram'))
    add('paired_root',name,before,after,json.dumps(detail,separators=(',',':')))
assert changes==27;add('paired_cohort','changed_ELFs','',changes);add('paired_cohort','changed_first_diagnostics','',transitions)
for arm in ['before','after']:
    q=re.search(r'^'+arm+r' roots (\d+) reused (\d+) KVM (\d+)',(raw/'verify.log').read_text(),re.M);assert q
    add('fresh_KVM_loads',arm,'',int(q[3]),q[2]+' exact full-ELF and field-authority reuses')
add('new_body','acpi_info_matches_ids',0,1,'independent global-body admission; its strcmp callee is still rejected, so no complete closure')
add('uncredited_load','xstate_calculate_size','rejected','load accepted','root lacks independent global-prototype admission; no original-body or closure credit')
audit=json.load(open(raw/'execution-audit.json'));assert audit[0]['completed_cases']==4096 and all(x['completed_cases']==0 for x in audit[1:])
for x in audit:
    add('KVM_execution',x['mode']+':'+x['arm'],'',x['completed_cases'],json.dumps(x,separators=(',',':')))
add('KVM_differential','completed_native_eBPF_pairs',0,0,'native oracle completes 4096 inputs; before BPF stops at 8193 jumps, after BPF stops at strcmp infinite-loop rejection')
for arm in ['before','after']:
    text=(raw/'graph-hid-l1'/('acpi_info_matches_ids-'+arm+'.verifier')).read_text()
    diagnostic='The sequence of 8193 jumps is too complex.'if arm=='before'else'infinite loop detected at insn 365'
    assert diagnostic in text;add('execution_load_stop',arm,'',diagnostic,'all kernel members and caller compiled normally against the execution kernel BTF; no numeric binding edits')
add('execution_input','private_object_bytes','',224,'4096 shared inputs; original native acpi_info_matches_ids and strcmp bodies compare unchanged with canonical IR')
add('execution_input','native_kernel','','Linux 7.1.8 #10','canonical image; native oracle runs separately')
add('execution_input','BPF_kernel','','Linux 7.1.8 #6','matching execution-image vmlinux BTF; before and after fixture loads fail, with no test-run credit')
for label,file in [('ordinary_host_pairs','controls/summary.json'),('carry_boundary_host_pairs','controls/boundary-summary.json')]:
    data=json.load(open(r/'results/p-multidigit-induction-20261022'/file));assert data['equal'];add('retained_compiler_controls',label,'',data.get('host_pairs',data.get('pairs')),'same frozen candidate compiler; prior raw controls retained, not new KVM execution')
assert 'COMPLETED,61,errors,0'in(r/'results/p-multidigit-induction-20261022/regressions.log').read_text()
add('retained_compiler_controls','existing_loop_controls',61,61)
add('test_preparation','private_input_storage','','restored','generated caller map uses existing program-storage role; source storage checks remain active; native function bodies are unchanged')
assert json.load(open(raw/'program-storage-summary.json'))['rc']==0
add('host_compiler_controls','existing_program_storage','',1,'existing C++ assertion suite completes successfully, including refusal to mark Linux source allocations as generated input storage')
ordered=list(csv.DictReader(open(raw/'ordered-census.csv')))
add('read_only_census','strict_ordered_backedges','',len(ordered),'44 possible owners; no unadmitted source-closed loop-bound/verifier-limit root is selected; no additional compiler candidate built')
add('toolchain','compiler','','LLVM 18.1.3; BPF v3','unchanged verifier semantics and budgets')
add('kernel_limit','admission','','Linux 7.1.8 #10','legacy MAX_SUBPROGS=2048 versus upstream 256; upstream-stock complete admission remains open')
add('publication','index_lock','','blocked','inode 2360920 since 2026-10-21 10:14:32 UTC; no lock removed')
with(out/'comparison.csv').open('w',newline='')as f:
    writer=csv.DictWriter(f,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('**Corrected candidate measurement: +1 admitted body/0 complete closures (3,400/3,232).** Using the current extractor removes three duplicate-state setup refusals from the preceding trial; current C++ already preserves shared definitions. Across 61 paired relinks, 27 ELFs change and `acpi_info_matches_ids` gains body admission. Its `strcmp` closure remains rejected. A separate native KVM oracle completes 4,096 inputs; both eBPF execution fixtures fail admission, after reconstruction at the string loop, so **zero differential pairs** complete. The candidate stays outside product; the installed bank remains **15,341/20,965 compiled units, 3,399 bodies and 3,232 closures**. [CSV](comparison.csv) records every paired root, next barrier and kernel limitation. Raw: `results/p-multidigit-source-linkage-20261022/`. The existing Git index lock blocks commit/push.\n')
print('candidate +1 body, 0 closures; installed unchanged; CSV rows',len(rows))

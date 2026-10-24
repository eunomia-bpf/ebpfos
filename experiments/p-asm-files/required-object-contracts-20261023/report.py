from pathlib import Path
import csv,gzip,json,re

r=Path('/workspaces/repository');raw=r/'results/p-required-publication-inputs-20261022';out=Path(__file__).resolve().parent
m=json.load(open(raw/'final-measurement-summary.json'))
assert m['whole_image_gains']==m['body_gains']==['__hrtimer_get_next_event','hrtimer_update_next_event']
assert not any(m[k]for k in ['whole_image_losses','body_losses','gains','losses'])
assert m['metrics']['live']['named']==3401 and m['metrics']['live']['closure_complete']==3234
columns=['kind','item','before','after','delta','detail'];rows=[]
def add(kind,item,before='',after='',detail=''):
    rows.append(dict(zip(columns,[kind,item,before,after,after-before if isinstance(before,int)and isinstance(after,int)else'',detail])))
for item,key in [('admitted_original_bodies','named'),('complete_original_closures','closure_complete')]:
    add('whole_image',item,m['metrics']['retained'][key],m['metrics']['live'][key],'gain comes from recompiling current source contracts; also present in matched current-source baseline')
    add('isolated_rule',item,m['metrics']['live-before'][key],m['metrics']['live'][key],'new inferred-object rule adds no further admissions and loses none')
add('whole_image','compiled_original_units',15341,15341,'20965 original image functions; closure graph unchanged')
pair={arm:{x['function']:x for x in json.load(open(raw/arm/'verdicts.json'))}for arm in ['live-before','live']}
changes=transitions=0
for name,b in sorted(pair['live-before'].items()):
    a=pair['live'][name];paths=[raw/arm/'load-objects'/(str(b['id'])+'.o.gz')for arm in ['live-before','live']]
    different=gzip.decompress(paths[0].read_bytes())!=gzip.decompress(paths[1].read_bytes());changes+=different
    before=b.get('load_verifier_message')or b.get('verifier_message')or b.get('load_verifier_note','')
    after=a.get('load_verifier_message')or a.get('verifier_message')or a.get('load_verifier_note','');transitions+=before!=after
    detail=dict(id=a['id'],ELF_changed=different,before_rc=b.get('rc'),after_rc=a.get('rc'),before_class=b.get('load_verifier_class')or b.get('verifier_class'),after_class=a.get('load_verifier_class')or a.get('verifier_class'),before_own_body=b.get('own_body_verdict'),after_own_body=a.get('own_body_verdict'),before_instructions=b.get('load_instructions'),after_instructions=a.get('load_instructions'))
    add('paired_root',name,before,after,json.dumps(detail,separators=(',',':')))
assert(changes,transitions)==(3,3)
add('paired_cohort','roots',62,62)
add('paired_cohort','program_loads',36,36)
add('paired_cohort','changed_ELFs','',changes)
add('paired_cohort','changed_first_refusals','',transitions,'two later body failures; one stricter entry now rejects missing typed input')
census=list(csv.DictReader(open(raw/'census.csv')))
add('C++_retained_unit_census','nullable_trusted_formals','',len(census),'source-closed failures mentioning nullable pointers; retained contracts can precede current source-effect rules')
add('C++_retained_unit_census','mandatory_bounded_access_formals','',sum(x['required_memory']=='1'for x in census),'24 initial candidates; current-source replay changes only the three inferred contracts below')
for change in json.load(open(raw/'live-contract-changes.json')):
    assert change['before']['llvm_nonnull']==change['after']['llvm_nonnull']=='0'
    add('inferred_contract',change['function']+':'+str(change['index']),change['before']['tags'],change['after']['tags'],'only compiler-inferred optional-object role changes; no LLVM nonnull attribute or runtime guard')
for name in m['whole_image_gains']:
    x=pair['live'][name];assert x['admitted']and x['global_root_verified']
    add('new_complete_closure',name,0,1,'also admitted in matched baseline; current per-function extraction retains full-source memory requirements')
for arm,file in [('before','verify.log'),('after','verify.log'),('live-before','verify-live-before.log'),('live','verify-live.log')]:
    q=re.search(r'^'+arm+r' roots (\d+) reused (\d+) KVM (\d+)',(raw/file).read_text(),re.M);assert q
    add('fresh_KVM_loads',arm,'',int(q[3]),q[2]+' exact full-ELF and field-authority reuses; frozen trial and current-source pair labeled separately')
assert 'required object controls passed: 14'in(raw/'live-controls.log').read_text()
assert 'IMAGE_NONNULL_ARGUMENTS cases=152 instructions_preserved=1 contracts_recomputed=1'in(raw/'live-existing-controls.log').read_text()
add('host_C++_controls','new_required_object_controls','',14,'mandatory loads/stores/atomics; optional/NULL-sensitive accesses and explicit roles preserved; idempotence and no instruction changes')
add('host_C++_controls','existing_nonnull_controls','',152)
diffs=json.load(open(raw/'live-body-diff-summary.json'));assert len(diffs)==24 and all(x['rc']==0 for x in diffs)
add('LLVM_comparison','unchanged_instruction_modules','',24,'llvm-diff ignores the intended debug/BTF contract metadata changes; not an execution comparison')
source=json.load(open(raw/'installed-source-equivalence.json'));assert not source['different']
add('source_build','tested_product_dependencies','',source['transitive_source_files'],'installed C++ source and transitive project headers exactly match tested snapshot')
add('source_build','current_vs_frozen_changed_owners','',4,'canon_copy_from_read_buf; copy_from_read_buf; input_handle_abs_event; seq_hlist_next_percpu; current-source baseline/candidate recompiled and reverified')
add('execution','differential_pairs',0,0,'admission-only experiment; no new execution claim; body instruction structure unchanged')
add('compiler','identity','','LLVM 18.1.3; BPF v3','ordinary pipeline and linker; no native function replacements')
add('admission_kernel','identity','','Linux 7.1.8 #10','real KVM; generic typed-store/global-contract extensions; legacy MAX_SUBPROGS=2048 versus upstream 256 remains; no verifier or budget changes')
add('publication','index_lock','','blocked','inode 2360920 since 2026-10-21 10:14:32 UTC; no lock removed')
with(out/'comparison.csv').open('w',newline='')as f:
    writer=csv.DictWriter(f,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('**Whole-image gain: +2 admitted bodies/+2 complete closures, now 3,401/3,234 (15,341/20,965 compiled).** Refreshing current source contracts recovers the two hrtimer closures; the matched baseline already gains them. The new generic C++ rule strengthens only inferred optional-object contracts when a mandatory bounded access becomes visible. In 62 paired relinks, three parameter-nullability stops change to a store refusal, a loaded nullable pointer, and missing typed entry input; the rule adds no further admissions or losses. Fourteen new and 152 existing controls pass; 24 LLVM modules retain instruction structure. No differential execution is claimed. KVM admission uses Linux 7.1.8 #10 with its legacy 2,048-subprogram limit. [CSV](comparison.csv); raw: `results/p-required-publication-inputs-20261022/`. The existing Git index lock blocks commit/push.\n')
print('whole image +2 bodies/+2 closures; isolated rule +0/+0; 3 changed refusals; CSV rows',len(rows))

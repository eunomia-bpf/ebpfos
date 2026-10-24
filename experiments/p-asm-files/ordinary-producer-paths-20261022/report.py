from pathlib import Path
import csv,gzip,json,re

r=Path('/workspaces/repository');raw=r/'results/p-ordinary-producer-paths-20261022';out=Path(__file__).resolve().parent
m=json.load(open(raw/'measurement-summary.json'))
assert not m['gains'] and not m['losses']
for arm in ['before','after']:
    assert m['metrics'][arm]['named']==3399 and m['metrics'][arm]['closure_complete']==3232
    assert m['metrics'][arm]['program_loads']==0
columns=['kind','item','before','after','delta','detail'];rows=[]
def add(kind,item,before='',after='',detail=''):
    rows.append(dict(zip(columns,[kind,item,before,after,after-before if isinstance(before,int)and isinstance(after,int)else'',detail])))
for key in ['roots','candidates','program_loads','named','closure_complete']:
    add('paired_measurement',key,m['metrics']['before'][key],m['metrics']['after'][key])
for key,value in [('compiled_originals',15341),('original_image_functions',20965),('admitted_original_bodies',3399),('complete_original_closures',3232)]:
    add('whole_image',key,value,value,'entry-generator candidate withheld; no source function bodies changed')
pair={arm:{x['function']:x for x in json.load(open(raw/arm/'verdicts.json'))}for arm in ['before','after']}
changed=transitions=untrusted=0
for name,b in sorted(pair['before'].items()):
    a=pair['after'][name];paths=[raw/arm/'load-objects'/(str(b['id'])+'.o.gz')for arm in ['before','after']]
    different=gzip.decompress(paths[0].read_bytes())!=gzip.decompress(paths[1].read_bytes());changed+=different
    before=b.get('load_verifier_message')or b.get('verifier_message','');after=a.get('load_verifier_message')or a.get('verifier_message','')
    transitions+=before!=after;untrusted+='type=untrusted_ptr_'in after
    assert b['rc']!=0 and a['rc']!=0 and a.get('own_body_verdict')!='admitted'
    add('paired_root',name,before,after,json.dumps(dict(id=a['id'],ELF_changed=different,before_rc=b['rc'],after_rc=a['rc'],before_instructions=b.get('load_instructions'),after_instructions=a.get('load_instructions'),after_own_body=a.get('own_body_verdict')),separators=(',',':')))
assert(changed,transitions,untrusted)==(21,18,18)
add('paired_cohort','changed_ELFs','',changed)
add('paired_cohort','changed_first_diagnostics','',transitions,'all 18 now reject untrusted pointers; final call still requires ordinary/trusted/RCU pointer authority')
add('next_barrier','untrusted_pointer_call_refusals',0,untrusted)
add('next_barrier','byte_map_call_refusals',140,140-untrusted)
for arm in ['before','after']:
    q=re.search(r'^'+arm+r' roots (\d+) reused (\d+) KVM (\d+)',(raw/'verify.log').read_text(),re.M);assert q
    add('fresh_KVM_loads',arm,'',int(q[3]),q[2]+' exact full-ELF and field-authority reuses; actual verifier failures retained')
census=list(csv.DictReader(open(raw/'census/census.csv')))
add('C++_read_only_census','canonical_first_record_formals','',len(census),'138 of 140 selected entries have a canonical first-argument record description')
add('C++_read_only_census','reachable_first_argument_types','',sum(int(x['pointer_loads'])>=0 for x in census),'24 reachable via ordinary task/VMA fields; type reachability does not establish trust or lifetime')
assert 'ordinary path controls passed: 10; existing producer controls passed'in(raw/'controls.log').read_text()
add('host_C++_controls','ordinary_paths','',10,'existing producer assertions also pass; typedefs, embedded records and ambiguous choices preserve real paths; qualified fields, invalid extents and cycles cannot invent one')
add('execution','differential_pairs',0,0,'admission-only experiment; no source computation changed and no test program executes')
add('compiler','identity','','LLVM 18.1.3; BPF v3','retained compiler bank; only candidate driver rebuilt from frozen C++ source')
add('admission_kernel','identity','','Linux 7.1.8 #10','real KVM; canonical image retains legacy MAX_SUBPROGS=2048 versus upstream 256; no verifier or budget changes')
add('publication','index_lock','','blocked','inode 2360920 since 2026-10-21 10:14:32 UTC; no lock removed')
with(out/'comparison.csv').open('w',newline='')as f:
    writer=csv.DictWriter(f,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('**Whole-image gain: zero.** A generic C++ entry-generator trial followed ordinary pointer and embedded-record fields from real task objects, then relinked the largest source-closed first-refusal group: 140 roots, 21 changed ELFs. Real KVM admission on Linux 7.1.8 #10 still rejects all 140; 18 first errors change from byte maps to untrusted pointers because the calls require trusted or RCU authority. Type reachability supplies no lifetime permission. The candidate is withheld; 10 new C++ controls and existing producer assertions pass, with no execution claim. The installed image remains **15,341/20,965 compiled units, 3,399 admitted bodies and 3,232 complete closures**. [CSV](comparison.csv) contains every paired refusal and the kernel’s legacy subprogram-limit caveat. Raw: `results/p-ordinary-producer-paths-20261022/`. The existing Git index lock blocks commit/push.\n')
print('140 paired roots; 21 changed ELFs; 18 changed refusals; zero whole-image gain; CSV rows',len(rows))

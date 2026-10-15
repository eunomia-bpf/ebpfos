"""Normal original loads, independent controls and source identity stay separate."""
from pathlib import Path
import csv,gzip,hashlib,json,re,sys,tarfile
from prepare import ROOT,B,R,IMAGES
H=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));sys.path.insert(0,str(ROOT/'tools/componentizer'))
from subprograms import own_verdict
from verifier_diagnostics import verifier_failure,classify
from test_elf_types import sections
def write(name,rows):
 rows=list(rows)
 with(H/name).open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(H/name).stat().st_size<=1000000
rows=json.load(gzip.open(R/'objects.json.gz','rt'));measured=json.load(gzip.open(R/'measured-objects.json.gz','rt'))
assert rows==measured,'final compiler changed measured objects'
parsed=[];verdicts=[];members=[]
for x in rows:
 stem=f"scope-{x['id']}-{x['arm']}";receipt=json.load(gzip.open(R/(stem+'.json.gz'),'rt'));log=gzip.open(R/(stem+'.verifier.gz'),'rt').read();msg,ins=verifier_failure(log)
 assert not receipt['verifier_log_full']
 if receipt['rc']==0:msg='';ins=None
 row=dict(x,**receipt,verification='admitted'if receipt['rc']==0 else'verifier_failure',stock_verifier_attempted=True,verifier_message=msg,verifier_instruction=ins,verifier_class=classify(msg));own_verdict(row,log,verifier_failure,classify);parsed.append(row)
 verdicts.append(dict(group=x['group'],id=x['id'],function=x['function'],arm=x['arm'],body=row['own_body_verdict'],rc=row['rc'],instruction=ins,message=msg,processed=next(iter(re.findall(r'processed (\d+) insns',log)),''),object_sha256=x['object_sha256'],authority_sha256=x['authority_sha256']))
for id in sorted({r['id']for r in rows}):
 before,after=[next(x for x in parsed if x['id']==id and x['arm']==arm)for arm in ['before','after']]
 assert before['authority_sha256']==after['authority_sha256']
 def text(arm):return sections((B/str(id)/(arm+'.o')).read_bytes())[1]['.text'][1]
 assert text('before')==text('after')
 members.append(dict(group=before['group'],id=id,function=before['function'],before=before['own_body_verdict'],after=after['own_body_verdict'],newly_admitted=int(not before['admitted']and after['admitted']),lost=int(before['admitted']and not after['admitted']),elf_changed=int(before['object_sha256']!=after['object_sha256']),body_text_equal=1,authority_equal=1))
write('verdicts.csv',verdicts);write('membership.csv',members)
groups=[]
for group in ['ownership','publication']:
 selected=[x for x in members if x['group']==group]
 groups.append(dict(group=group,functions=len(selected),before=sum(x['before']=='admitted'for x in selected),after=sum(x['after']=='admitted'for x in selected),newly_admitted=sum(x['newly_admitted']for x in selected),lost=sum(x['lost']for x in selected),changed_elfs=sum(x['elf_changed']for x in selected),original_executions=0))
assert groups[0]['before']==groups[0]['after']==1 and groups[1]['before']==groups[1]['after']==0
assert all(x['prior_object_equal']for x in rows if x['group']=='ownership')
write('groups.csv',groups)
callers=[]
for mode in ['null','scalar','map','interior','wrong-record','untrusted']:
 receipt=json.load(gzip.open(R/f'caller-{mode}.json.gz','rt'));log=gzip.open(R/f'caller-{mode}.verifier.gz','rt').read();msg,ins=verifier_failure(log)
 assert not receipt['verifier_log_full']and((receipt['rc']==0)==(mode=='null'))
 if mode=='null':msg='';ins=None;assert 'is safe for any args that match its prototype'in log
 callers.append(dict(caller=mode,rc=receipt['rc'],instruction=ins,message=msg,processed=next(iter(re.findall(r'processed (\d+) insns',log)),''),normal_original_admission_credit=0,executed=0))
write('callers.csv',callers)
write('controls.csv',[dict(control='actual source publication requirement',cases=9,result='all pass, including expected-only counterexample, loaded pointer, scalar slot, narrowing, arithmetic, missing bindings and unknown escapes'),dict(control='existing object arguments',cases=20,result='all pass, eight unchanged source bodies, layout/qualifier refusals, unused inputs, repeat identity and wide packet'),dict(control='ordinary source-field inputs',cases=8,result='all new cases pass; previous trusted/embedded path controls retained; bad extents, qualified, duplicate and indirect fields refuse'),dict(control='original paired KVM scope',cases=19,result='largest ownership17 retained1; publication2 retained0; final objects exact measured objects; all text/authority equal'),dict(control='load-only callers',cases=6,result='literal NULL admits independently; scalar/map/interior/wrong-record/explicit untrusted reject; no normal admission credit')])
paths=[B/n for n in ['types-before.so','types-after.so','driver-before','driver-after','publication-controls','field-controls','binaries/loader']]+[p/n for p in IMAGES.values()for n in ['vmlinux','arch/x86/boot/bzImage']]
write('identities.csv',(dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for p in paths))
with tarfile.open(R/'final-source.tar.gz','w:gz')as a:
 a.add(B/'tools',arcname='tools');a.add(H,arcname='study')
with tarfile.open(R/'final-derived.tar.gz','w:gz')as a:
 for p in B.iterdir():
  if p.name not in ['tools','guests']:a.add(p,arcname=p.name)
(R/'final-verdicts.json.gz').write_bytes(gzip.compress(json.dumps(parsed).encode()))
print('Ownership17: 1 ->1; publication2: 0 ->0; final38 objects exact. NULL diagnostic body admits; five invalid callers reject; executions0.')

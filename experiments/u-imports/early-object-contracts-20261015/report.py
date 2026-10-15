"""Separate new U diagnostics from exact reproduction of V's measured scope."""
from pathlib import Path
import csv,gzip,json,sys,hashlib,tarfile
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-early-object-contracts-20261015';R=ROOT/'results/u-early-object-contracts-20261015';P=R/'initial-old-subprogram-plugin';H=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from verifier_diagnostics import verifier_failure

def write(name,rows):
 rows=list(rows)
 with(H/name).open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(H/name).stat().st_size<=1000000
screens=json.load(gzip.open(R/'screens.json.gz'));assert len(screens)==84
assert all(r['early_bytes_equal']for r in screens if r['group']=='v-controls')
write('screens.csv',screens)
rows=json.load(gzip.open(P/'objects.json.gz'));parsed=[]
for x in rows:
 d=B/'measured'/str(x['id']);arm=x['arm'];assert hashlib.sha256((d/(arm+'.o')).read_bytes()).hexdigest()==x['object_sha256'];assert hashlib.sha256((d/(arm+'.fields')).read_bytes()).hexdigest()==x['authority_sha256']
 j=json.load(gzip.open(P/f"scope-{x['id']}-{arm}.json.gz"));log=gzip.open(P/f"scope-{x['id']}-{arm}.verifier.gz",'rt').read();msg,ins=verifier_failure(log)
 parsed.append(dict(group='ownership17',id=x['id'],function=x['function'],arm=arm,admitted=int(j['rc']==0),rc=j['rc'],instruction=ins,message=msg or 'pre-verifier native symbol lookup failed',object_sha256=x['object_sha256'],authority_sha256=x['authority_sha256'],evidence=str(P.relative_to(ROOT)/f"scope-{x['id']}-{arm}.json.gz")))
for a,b in zip(parsed[::2],parsed[1::2]):assert a['object_sha256']==b['object_sha256']and a['authority_sha256']==b['authority_sha256']and a['admitted']==b['admitted']
v=json.load(gzip.open(ROOT/'results/v-native-contracts-before-reads-20261015/verdicts.json.gz'))
for r in v:
 j=r['verdict'];parsed.append(dict(group='walk2'if r['id']in [13101,13104]else'scalar65',id=r['id'],function=r['function'],arm='before'if r['arm']=='baseline'else'after',admitted=int(j['admitted']),rc=j['rc'],instruction=j['load_verifier_instruction'],message=j['load_verifier_message'],object_sha256=r['object_sha256'],authority_sha256='',evidence='results/v-native-contracts-before-reads-20261015/verdicts.json.gz'))
write('verdicts.csv',parsed)
groups=[]
for g,n,advanced,kind in [('ownership17',17,0,'new scoped KVM diagnostic'),('scalar65',65,1,'exact early-module reproduction of V paired KVM'),('walk2',2,0,'exact early-module reproduction of V paired KVM')]:
 before=[r for r in parsed if r['group']==g and r['arm']=='before'];after=[r for r in parsed if r['group']==g and r['arm']=='after'];assert len(before)==len(after)==n
 admitted=sum(a['admitted']and not b['admitted']for b,a in zip(before,after));lost=sum(b['admitted']and not a['admitted']for b,a in zip(before,after));assert admitted==lost==0
 groups.append(dict(group=g,size=n,advanced=advanced,admitted=admitted,lost=lost,before=sum(r['admitted']for r in before),after=sum(r['admitted']for r in after),evidence=kind,original_executions=0))
write('groups.csv',groups)
write('controls.csv',[dict(control='native argument controls',cases=65,result='pass without early pass'),dict(control='native argument controls with early pass',cases=65,result='pass; unchanged source bodies and exclusions'),dict(control='frozen object argument controls',cases=20,result='pass; eight source bodies unchanged, repeat identity, wide packet'),dict(control='saved V early modules',cases=67,result='all byte-identical including both walk regressions'),dict(control='new ownership ELF/authority pairs',cases=17,result='all pairs identical; no candidate admission loss')])
with tarfile.open(R/'final-source.tar.gz','w:gz')as t:
 t.add(B/'tools',arcname='tools');t.add(H,arcname='study')
with tarfile.open(R/'final-derived.tar.gz','w:gz')as t:
 for p in B.iterdir():
  if p.name not in ['tools','guests']:t.add(p,arcname=p.name)
(R/'groups.json.gz').write_bytes(gzip.compress(json.dumps(groups).encode()))
print(groups)

"""Extract the complete four-root KVM pair and separate-native control."""
from pathlib import Path
import csv, gzip, hashlib, json, re, tarfile
ROOT=Path('/workspaces/repository');HERE=Path(__file__).resolve().parent
B=ROOT/'.build/u-verifier-jumps-20261014';R=ROOT/'results/u-verifier-jumps-20261014'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def table(name,rows):
 with (HERE/name).open('w')as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
  assert f.tell()<1_000_000
objects=json.load(gzip.open(R/'objects.json.gz','rt'));assert len(objects)==8
rows=[]
for item in objects:
 label=str(item['id'])+'-'+item['arm'];d=B/str(item['id']);arm=item['arm']
 receipt=json.load(gzip.open(R/('scope-'+label+'.json.gz'),'rt'))
 log=gzip.decompress((R/('scope-'+label+'.verifier.gz')).read_bytes()).decode()
 assert not receipt['verifier_log_full'] and receipt['stage']=='load'
 assert digest(d/(arm+'.o'))==item['sha256']
 fs=B/'guests/scope-stats-fs'
 assert (fs/(label+'.o')).read_bytes()==(d/(arm+'.o')).read_bytes()
 assert (fs/(label+'.fields')).read_bytes()==(d/(arm+'.fields')).read_bytes()
 work=int(re.search(r'processed (\d+) insns',log)[1])
 verdict='admitted' if receipt['rc']==0 else '8193 jumps' if '8193 jumps' in log else log.splitlines()[0]
 rows.append(dict(**item,rc=receipt['rc'],verdict=verdict,processed=work,
     global_functions=receipt['global_functions'],authority_sha256=digest(d/(arm+'.fields'))))
assert sum(x['rc']==0 for x in rows if x['arm']=='before')==0
assert sum(x['rc']==0 for x in rows if x['arm']=='after')==1
for ident in {x['id']for x in objects}:
 d=B/str(ident)
 assert (d/'before.fields').read_bytes()==(d/'after.fields').read_bytes()
 if ident!=12108:assert (d/'before.o').read_bytes()==(d/'after.o').read_bytes()
table('verdicts.csv',rows)
records={}
for arm in ('after','native'):
 text=gzip.decompress((R/('fixture-'+arm+'-records.gz')).read_bytes()).decode()
 assert 'COMPLETED,560,errors,0' in text
 assert gzip.decompress((R/('fixture-'+arm+'-rc.gz')).read_bytes()).strip()==b'0'
 records[arm]=[line for line in text.splitlines()if line.startswith('RESULT,')]
 assert len(records[arm])==560
assert records['after']==records['native']
native=json.load(gzip.open(R/'fixture-first-objects.json.gz','rt'))
for name,sha in native.items():assert digest(B/name)==sha
table('differential.csv',[dict(case=i,native=line,compiled=records['after'][i],equal=1)
 for i,line in enumerate(records['native'])])
table('controls.csv',[dict(group=g,cases=n,result='pass')for g,n in
 [('step-local scalar',20),('retained read interface',15),('numeric address observations',12),
  ('existing step-local packets',15),('separate-native full records',560)]])
image=ROOT/'.build/p-trace-bindings-bulk-20261014/image'
paths=[B/p for p in ('before.so','after.so','arg-packets-before.so','arg-packets-after.so',
 'types-before-refactor.so','types-final.so','stats-loader')]+[
 image/'arch/x86/boot/bzImage',image/'vmlinux',image/'tools/bpf/resolve_btfids/libbpf/libbpf.a',
 ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage']
table('identities.csv',[dict(path=str(p.relative_to(ROOT)),sha256=digest(p))for p in paths])
with tarfile.open(R/'final-compiler-source.tar.gz','w:gz')as out:
 out.add(B/'source/tools',arcname='candidate/tools')
 out.add(B/'before-source/tools',arcname='baseline/tools')
with tarfile.open(R/'final-derived-artifacts.tar.gz','w:gz')as out:
 for ident in {x['id']for x in objects}:
  d=B/str(ident)
  for p in d.iterdir():
   if p.is_file():out.add(p,arcname=str(ident)+'/'+p.name)
 for p in paths[:7]:out.add(p,arcname='tools/'+p.name)
 for p in (B/'fixture-after.o',B/'fixture-before.o',B/'execute-native',B/'execute-bpf'):
  out.add(p,arcname='fixture/'+p.name)
print('group=4 new_full_loads=1 losses=0 native_records=560 manual_annotations_added=0')

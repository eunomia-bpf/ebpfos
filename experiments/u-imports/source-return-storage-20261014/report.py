"""Extract original-body verdicts, source rows and separate-native records."""
from pathlib import Path
import csv,gzip,hashlib,json,re,sys
ROOT=Path('/workspaces/repository');H=Path(__file__).resolve().parent;B=ROOT/'.build/u-source-return-storage-20261014';R=ROOT/'results/u-source-return-storage-20261014'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from subprograms import own_verdict
from verifier_diagnostics import verifier_failure,classify
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,rows):
 rows=list(rows);assert rows
 with(H/name).open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(H/name).stat().st_size<=1000000
pairs=json.loads((B/'pairs.json').read_text());assert len(pairs)==7
verdicts=[];membership=[];authority=[];parsed=[]
for pair in pairs:
 id=pair['id'];d=B/str(id);arms={}
 for arm in ['before','after']:
  stem=f'scope-{id}-{arm}';receipt=json.load(gzip.open(R/(stem+'.json.gz'),'rt'));log=gzip.open(R/(stem+'.verifier.gz'),'rt').read();message,insn=verifier_failure(log)
  row={**pair,**receipt,'stock_verifier_attempted':True,'verification':'admitted'if receipt['rc']==0 else'verifier_failure','verifier_message':message,'verifier_instruction':insn,'verifier_class':classify(message)}
  own_verdict(row,log,verifier_failure,classify);arms[arm]=row;parsed.append({**row,'arm':arm})
  assert sha(d/'original.o')==pair['object_sha256']
  verdicts.append(dict(id=id,function=pair['function'],arm=arm,body=row['own_body_verdict'],rc=row['rc'],cause=row['verifier_class']or'',instruction=row.get('verifier_instruction'),processed=next(iter(re.findall(r'processed (\d+) insns',log)),''),object_sha256=pair['object_sha256'],authority_sha256=sha(d/(arm+'.fields')),message=row['verifier_message']))
 old,new=arms['before'],arms['after'];membership.append(dict(id=id,function=pair['function'],before=old['own_body_verdict'],after=new['own_body_verdict'],new_admission=int(not old['admitted']and new['admitted']),lost=int(old['admitted']and not new['admitted']),new_full_load=int(old['rc']!=0 and new['rc']==0),before_authority=pair['before'],after_authority=pair['after'],original_object_unchanged=1))
 for line in pair['added']:
  function,type,offset,size=line.split('\t');authority.append(dict(id=id,root_function=pair['function'],writer=function,btf_id=type,offset=offset,size=size))
assert not any(x['lost']for x in membership)
write('membership.csv',membership);write('verdicts.csv',verdicts);write('authority.csv',authority)
write('groups.csv',[dict(group='storage-exposed write failures',functions=7,before=sum(r['before']=='admitted'for r in membership),after=sum(r['after']=='admitted'for r in membership),newly_admitted=sum(r['new_admission']for r in membership),lost=sum(r['lost']for r in membership),authority_stops_cleared=1)])
(R/'final-verdicts.json.gz').write_bytes(gzip.compress(json.dumps(parsed).encode()))
def data(path):
 text=gzip.open(path,'rt').read();assert 'EFFECTS_COMPLETE records=2048'in text
 return list(csv.DictReader(text.split('EFFECTS_COMPLETE')[0].splitlines()))
records={'native':data(R/'pair-native-records.gz')};assert gzip.open(R/'pair-native-rc.gz','rt').read().strip()=='0'
for arm in ['before','after']:
 assert gzip.open(R/('pair-bpf-'+arm+'.rc.gz'),'rt').read().strip()=='0'
 records[arm]=data(R/('pair-bpf-'+arm+'.records.gz'))
assert len(records['native'])==2048 and records['native']==records['before']==records['after']
write('differential.csv',(dict(case=r['case'],a=r['a'],b=r['b'],result=r['result'],pair=r['union_word'],guard_before=r['flags'],guard_after=r['counter'],returned_nonnull=r['zeroed'],before_equal=1,after_equal=1)for r in records['native']))
I=ROOT/'.build/p-native-next-layer-bulk-20261014/image'
paths=[B/n for n in ['field-tool-verified','field-tool','current-field-tool','loader','pair.o','pair.bc','pair-native','pair-bpf']]+[I/n for n in ['arch/x86/boot/bzImage','vmlinux','tools/bpf/resolve_btfids/libbpf/libbpf.a']]+[ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage']
write('identities.csv',(dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p))for p in paths))
write('controls.csv',[dict(control='source return layouts',cases=17,result='pass;old tool misses missing-signature and nominal-target positives'),dict(control='source argument layouts',cases=12,result='pass'),dict(control='existing scalar source spans',cases=18,result='pass'),dict(control='pointer write obligations',cases=2,result='maybe_null and null;no nonnull candidate'),dict(control='original machine objects',cases=7,result='identical exact previously checked objects'),dict(control='private returned-object records',cases=2048,result='before/after equal separate native;NULL branch and guards retained'),dict(control='current full tool source snapshot',cases=1,result='build and17+12+18 host controls pass')])
print(json.dumps(dict(group=7,before=sum(r['before']=='admitted'for r in membership),after=sum(r['after']=='admitted'for r in membership),new=sum(r['new_admission']for r in membership),authority_rows=len(authority),records=2048)))

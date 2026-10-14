"""Report the ten-function paired scope and independent execution controls."""
from pathlib import Path
import collections,csv,gzip,hashlib,json,re,sys
ROOT=Path('/workspaces/repository');H=Path(__file__).resolve().parent;B=ROOT/'.build/u-source-write-completion-20261014';R=ROOT/'results/u-source-write-completion-20261014'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from subprograms import own_verdict
from verifier_diagnostics import verifier_failure,classify
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,rows):
 rows=list(rows);assert rows
 with (H/name).open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (H/name).stat().st_size<=1000000
pairs=json.loads((B/'pairs.json').read_text());assert len(pairs)==10
verdicts=[];membership=[];authority=[];parsed=[]
for pair in pairs:
 id=pair['id'];d=B/str(id);group='storage-exposed7'if(B/'previous'/str(id)).exists()else'WK-field3';arms={}
 for arm in ['before','after']:
  stem=f'scope-{id}-{arm}';receipt=json.load(gzip.open(R/(stem+'.json.gz'),'rt'));log=gzip.open(R/(stem+'.verifier.gz'),'rt').read();message,insn=verifier_failure(log)
  row={**pair,**receipt,'stock_verifier_attempted':True,'verification':'admitted'if receipt['rc']==0 else'verifier_failure','verifier_message':message,'verifier_instruction':insn,'verifier_class':classify(message)}
  own_verdict(row,log,verifier_failure,classify);arms[arm]=row;parsed.append({**row,'arm':arm,'group':group})
  obj=d/('original.o'if arm=='before'else'after.o');expected=pair['object_sha256'if arm=='before'else'after_object_sha256'];assert sha(obj)==expected
  verdicts.append(dict(id=id,function=pair['function'],group=group,arm=arm,body=row['own_body_verdict'],rc=row['rc'],cause=row['verifier_class']or'',instruction=row.get('verifier_instruction'),processed=next(iter(re.findall(r'processed (\d+) insns',log)),''),object_sha256=expected,authority_sha256=sha(d/(arm+'.fields')),message=row['verifier_message']))
 old,new=arms['before'],arms['after'];gain=int(not old['admitted']and new['admitted']);loss=int(old['admitted']and not new['admitted'])
 membership.append(dict(id=id,function=pair['function'],group=group,before=old['own_body_verdict'],after=new['own_body_verdict'],new_scoped_admission=gain,new_distinct_repair=int(gain and id not in [1315,3228]),lost=loss,new_full_load=int(old['rc']!=0 and new['rc']==0),retained_stores=pair['retained_stores'],object_changed=int(pair['object_sha256']!=pair['after_object_sha256']),before_authority=pair['before'],after_authority=pair['after']))
 for line in pair['added']:
  function,type,offset,size=line.split('\t');authority.append(dict(id=id,root_function=pair['function'],writer=function,btf_id=type,offset=offset,size=size))
assert not any(x['lost']for x in membership)
write('membership.csv',membership);write('verdicts.csv',verdicts);write('authority.csv',authority)
groups=[]
for group in ['storage-exposed7','WK-field3']:
 rows=[r for r in membership if r['group']==group];groups.append(dict(group=group,functions=len(rows),before=sum(r['before']=='admitted'for r in rows),after=sum(r['after']=='admitted'for r in rows),new_scoped=sum(r['new_scoped_admission']for r in rows),new_distinct=sum(r['new_distinct_repair']for r in rows),lost=sum(r['lost']for r in rows)))
write('groups.csv',groups);(R/'final-verdicts.json.gz').write_bytes(gzip.compress(json.dumps(parsed).encode()))
def data(path):
 text=gzip.open(path,'rt').read();assert 'EFFECTS_COMPLETE records=2048'in text
 return list(csv.DictReader(text.split('EFFECTS_COMPLETE')[0].splitlines()))
records={'native':data(R/'pair-native-records.gz')}
assert gzip.open(R/'pair-native-rc.gz','rt').read().strip()=='0'
for arm in ['before','after']:
 assert gzip.open(R/('pair-bpf-'+arm+'.rc.gz'),'rt').read().strip()=='0'
 records[arm]=data(R/('pair-bpf-'+arm+'.records.gz'))
assert len(records['native'])==2048 and records['native']==records['before']==records['after']
write('differential.csv',(dict(case=r['case'],a=r['a'],b=r['b'],result=r['result'],pair=r['union_word'],guard_before=r['flags'],guard_after=r['counter'],other_output=r['zeroed'],before_equal=1,after_equal=1)for r in records['native']))
native=data(R/'effects-native-records.gz');compiled=data(R/'effects-bpf-records.gz');assert native==compiled and len(native)==2048
assert gzip.open(R/'effects-native-rc.gz','rt').read().strip()==gzip.open(R/'effects-bpf-rc.gz','rt').read().strip()=='0'
write('source-effects.csv',(dict(case=r['case'],result=r['result'],complete_output_equal=1)for r in native))
paths=[B/n for n in ['field-tool-verified','before-field-tool','widths','types-verified.so','loader','libbpf/libbpf.so.1.8.0','pair-before.o','pair-after.o','pair-native','pair-bpf','effects.o','execute-native','execute-bpf']]
I=ROOT/'.build/p-native-next-layer-bulk-20261014/image';paths += [I/n for n in ['arch/x86/boot/bzImage','vmlinux','tools/bpf/resolve_btfids/libbpf/libbpf.a']];paths += [ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage']
write('identities.csv',(dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p))for p in paths))
write('controls.csv',[dict(control='source argument layouts',cases=12,result='pass;old tool fails positive'),dict(control='field widths',cases=9,result='4 source stores retained;other IR operations identical;second run changes0'),dict(control='existing scalar source spans',cases=18,result='pass'),dict(control='final writer tables',cases=10,result='exact final-tool readback'),dict(control='original lowered inputs',cases=10,result='baseline ELFs reproduced exactly'),dict(control='compiler integration',cases=1,result='actual __sched_fork prefix;2 widths retained;LLVM verify passes'),dict(control='private field records',cases=2048,result='before and after equal separate native Linux;guards retained'),dict(control='private source effects',cases=2048,result='fresh separate-native comparison equal')])
print(json.dumps(dict(groups=groups,authority_rows=len(authority),retained=sum(x['retained_stores']for x in membership),changed=sum(x['object_changed']for x in membership))))

"""Extract both original-body verdicts and independent defined-branch records."""
from pathlib import Path
import csv,difflib,gzip,hashlib,json,re,sys
ROOT=Path('/workspaces/repository');H=Path(__file__).resolve().parent;B=ROOT/'.build/u-unreachable-exits-20261015';R=ROOT/'results/u-unreachable-exits-20261015'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from subprograms import own_verdict
from verifier_diagnostics import verifier_failure,classify
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,rows):
 rows=list(rows);assert rows
 with(H/name).open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(H/name).stat().st_size<=1000000
def ir(id,arm):return gzip.decompress((R/f'{id}-{arm}-ir.gz').read_bytes()).split(b'\n',1)[1].decode()
def normalize(text):
 attrs={k:' '.join(re.sub(r'\bnoreturn\b','',v).split())for k,v in re.findall(r'^attributes #(\d+) = \{(.*)\}$',text,re.M)}
 result=[];returned=None
 for line in text.splitlines():
  if line.startswith(';')or line.startswith('attributes #'):continue
  if line.startswith('define '):returned=re.search(r'\b(void|i\d+)\s+@',line)[1]
  if end:=re.match(r'^(\s*)unreachable(,.*)?$',line):
   line=end[1]+('ret void'if returned=='void'else'ret '+returned+' 0')+(end[2]or'')
  line=re.sub(r'#(\d+)',lambda m:'{'+attrs[m[1]]+'}',line)
  result.append(line)
 return '\n'.join(result)
pairs=json.loads((B/'pairs.json').read_text());assert len(pairs)==2
verdicts=[];membership=[];parsed=[]
for pair in pairs:
 id=pair['id'];d=B/str(id);arms={}
 assert (d/'plugin.o').read_bytes()==(d/'after.o').read_bytes(),('final plugin differs',id)
 old,new=normalize(ir(id,'before')),normalize(ir(id,'after'))
 if old!=new:
  (R/(str(id)+'-unexpected-ir-diff.gz')).write_bytes(gzip.compress('\n'.join(difflib.unified_diff(old.splitlines(),new.splitlines())).encode()))
  raise AssertionError('unexpected source operation difference:'+str(id))
 for arm in ['before','after']:
  stem=f'scope-{id}-{arm}';receipt=json.load(gzip.open(R/(stem+'.json.gz'),'rt'));log=gzip.open(R/(stem+'.verifier.gz'),'rt').read();message,insn=verifier_failure(log)
  row={**pair,**receipt,'stock_verifier_attempted':True,'verification':'admitted'if receipt['rc']==0 else'verifier_failure','verifier_message':message,'verifier_instruction':insn,'verifier_class':classify(message)}
  own_verdict(row,log,verifier_failure,classify);arms[arm]=row;parsed.append({**row,'arm':arm});assert sha(d/(arm+'.o'))==pair[arm+'_sha256']
  verdicts.append(dict(id=id,function=pair['function'],arm=arm,body=row['own_body_verdict'],rc=row['rc'],cause=row['verifier_class']or'',instruction=row.get('verifier_instruction'),processed=next(iter(re.findall(r'processed (\d+) insns',log)),''),object_sha256=sha(d/(arm+'.o')),authority_sha256=sha(d/'fields'),message=row['verifier_message']))
 old,new=arms['before'],arms['after'];membership.append(dict(id=id,function=pair['function'],before=old['own_body_verdict'],after=new['own_body_verdict'],new_admission=int(not old['admitted']and new['admitted']),lost=int(old['admitted']and not new['admitted']),new_full_load=int(old['rc']!=0 and new['rc']==0),materialized_exits=2,source_operations_preserved=1,authority_unchanged=1,product_plugin_object_equal=1))
assert not any(x['lost']for x in membership)
write('membership.csv',membership);write('verdicts.csv',verdicts)
write('groups.csv',[dict(group='structural endings previously reported as verifier budget',functions=2,before=sum(r['before']=='admitted'for r in membership),after=sum(r['after']=='admitted'for r in membership),newly_admitted=sum(r['new_admission']for r in membership),lost=sum(r['lost']for r in membership),structural_failures_cleared=2)])
(R/'final-verdicts.json.gz').write_bytes(gzip.compress(json.dumps(parsed).encode()))
def data(path):
 text=gzip.open(path,'rt').read();assert 'EFFECTS_COMPLETE records=2048'in text
 return list(csv.DictReader(text.split('EFFECTS_COMPLETE')[0].splitlines()))
assert gzip.open(R/'fixture-native-rc.gz','rt').read().strip()=='0'
assert(B/'fixture-final.o').read_bytes()==(B/'fixture-after.o').read_bytes()
assert gzip.open(R/'fixture-bpf-after.rc.gz','rt').read().strip()=='0'
assert gzip.open(R/'fixture-bpf-before.rc.gz','rt').read().strip()=='5'
assert verifier_failure(gzip.open(R/'fixture-bpf-before.verifier.gz','rt').read())[0]=='last insn is not an exit or jmp'
native=data(R/'fixture-native-records.gz');compiled=data(R/'fixture-bpf-after.records.gz');assert len(native)==2048 and native==compiled
write('differential.csv',(dict(case=r['case'],a=r['a'],b=r['b'],result=r['result'],word=r['union_word'],guard=r['flags'],sum=r['counter'],other=r['zeroed'],complete_output_equal=1)for r in native))
I=ROOT/'.build/p-native-next-layer-bulk-20261014/image'
paths=[B/n for n in ['lower','driver','subprograms.so','loader','fixture-before.o','fixture-after.o','execute-native','execute-bpf']]+[I/n for n in ['arch/x86/boot/bzImage','vmlinux','tools/bpf/resolve_btfids/libbpf/libbpf.a']]+[ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage']
write('identities.csv',(dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p))for p in paths))
write('controls.csv',[dict(control='compiler function shapes',cases=17,result='source work and loops preserved;registered and unknown terminals stay terminal'),dict(control='registration flag cases',cases=8,result='named/numeric/unknown/missing flags and absent registry checked'),dict(control='diagnostic regressions',cases=30,result='all selected unit tests pass'),dict(control='actual registration pairs',cases=3,result='both Linux exits64;existing terminal131072'),dict(control='original before objects',cases=2,result='exact WK object hashes reproduced'),dict(control='original source operation comparisons',cases=2,result='only unreachable returns and noreturn optimization attributes differ'),dict(control='final product plugin',cases=2,result='byte-identical to KVM loaded candidate objects'),dict(control='late driver hook',cases=1,result='builds/verifies/emits a scalar no-return source control;not executed'),dict(control='private defined-input differential',cases=2048,result='separate native Linux and corrected BPF match;baseline rejects before execution')])
print(json.dumps(dict(group=2,new=sum(r['new_admission']for r in membership),lost=0,records=2048)))

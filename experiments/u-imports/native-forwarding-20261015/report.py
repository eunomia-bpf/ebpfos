"""Extract all 17 paired body verdicts, unchanged operations and lock records."""
from pathlib import Path
import csv,gzip,hashlib,json,re,subprocess,sys
ROOT=Path('/workspaces/repository');H=Path(__file__).resolve().parent;B=ROOT/'.build/u-native-forwarding-20261015';R=ROOT/'results/u-native-forwarding-20261015'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from subprograms import own_verdict;from verifier_diagnostics import verifier_failure,classify
def write(name,rows):
 rows=list(rows);assert rows
 with(H/name).open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(H/name).stat().st_size<=1000000
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
objects=json.loads((B/'objects.json').read_text());assert len(objects)==34
parsed=[];verdicts=[]
for x in objects:
 stem=f"scope-{x['id']}-{x['arm']}";receipt=json.load(gzip.open(R/(stem+'.json.gz'),'rt'));log=gzip.open(R/(stem+'.verifier.gz'),'rt').read();msg,ins=verifier_failure(log)
 row={**x,**receipt,'verification':'admitted'if receipt['rc']==0 else'verifier_failure','stock_verifier_attempted':True,'verifier_message':msg,'verifier_instruction':ins,'verifier_class':classify(msg)};own_verdict(row,log,verifier_failure,classify);parsed.append(row)
 verdicts.append(dict(id=x['id'],function=x['function'],arm=x['arm'],body=row['own_body_verdict'],rc=row['rc'],cause=row['verifier_class']or'',instruction=row.get('verifier_instruction'),processed=next(iter(re.findall(r'processed (\d+) insns',log)),''),message=row['verifier_message'],object_sha256=x['object_sha256'],authority_sha256=x['authority_sha256']))
members=[];checks=[]
for id in sorted({x['id']for x in parsed}):
 d=B/str(id);before,after=[next(x for x in parsed if x['id']==id and x['arm']==arm)for arm in ['before','after']]
 assert before['authority_sha256']==after['authority_sha256']
 for arm in ['before','after']:(d/(arm+'-diff.bc')).write_bytes(gzip.decompress((R/(str(id)+'-'+arm+'-types.bc.gz')).read_bytes()))
 p=subprocess.run(['llvm-diff-18',str(d/'before-diff.bc'),str(d/'after-diff.bc')],capture_output=True);(R/(str(id)+'-source-diff.gz')).write_bytes(gzip.compress(p.stdout+p.stderr));assert p.returncode==0,(id,p.stderr)
 values=[]
 for arm in ['before','after']:
  (d/(arm+'-diff.bc')).unlink();p=d/(arm+'.text');subprocess.run(['llvm-objcopy-18','--dump-section','.text='+str(p),str(d/(arm+'.o'))],check=True,capture_output=True);values.append(p.read_bytes());p.unlink()
 assert values[0]==values[1],id
 checks.append(dict(id=id,function=before['function'],llvm_diff_rc=0,text_bytes=len(values[0]),both_text_sha256=hashlib.sha256(values[0]).hexdigest(),authority_sha256=before['authority_sha256']))
 members.append(dict(id=id,function=before['function'],before=before['own_body_verdict'],after=after['own_body_verdict'],new_admission=int(not before['admitted']and after['admitted']),lost=int(before['admitted']and not after['admitted']),elf_changed=int(before['object_sha256']!=after['object_sha256']),first_ownership_stop_cleared=int(before['verifier_class']=='ownership'and after['verifier_class']!='ownership')))
write('verdicts.csv',verdicts);write('membership.csv',members);write('operations.csv',checks)
write('groups.csv',[dict(group='current WK ownership',functions=17,before=sum(x['before']=='admitted'for x in members),after=sum(x['after']=='admitted'for x in members),newly_admitted=sum(x['new_admission']for x in members),lost=sum(x['lost']for x in members),elf_changed=sum(x['elf_changed']for x in members),first_ownership_stop_cleared=sum(x['first_ownership_stop_cleared']for x in members))])
(R/'final-verdicts.json.gz').write_bytes(gzip.compress(json.dumps(parsed).encode()))
native=gzip.open(R/'fixture-native-records.gz','rt').read();compiled=gzip.open(R/'fixture-after-records.gz','rt').read()
def records(s):return sorted([tuple(map(int,x.split(',')))for x in re.findall(r'RESULT,([0-9,]+)',s)],key=lambda x:x[0])
assert 'COMPLETED,512,errors,0'in native and 'COMPLETED,512,errors,0'in compiled
assert gzip.open(R/'fixture-native-rc.gz','rt').read().strip()=='0'and gzip.open(R/'fixture-after-rc.gz','rt').read().strip()=='0'
n,c=records(native),records(compiled);assert len(n)==512 and n==c
write('differential.csv',(dict(case=x[0],input=x[1],locked_and_link_present=x[2],count=x[3],cpu=x[4],observed_cpu=x[5],result=x[6],complete_record_equal=1)for x in n))
invalid=[]
for mode in ['map','null','scalar']:
 receipt=json.load(gzip.open(R/('invalid-'+mode+'.json.gz'),'rt'));log=gzip.open(R/('invalid-'+mode+'.verifier.gz'),'rt').read();msg,ins=verifier_failure(log);assert receipt['rc']!=0
 invalid.append(dict(caller=mode,rc=receipt['rc'],instruction=ins,message=msg,executed=0))
write('invalid-callers.csv',invalid)
assert json.load(gzip.open(R/'fixture-before-before.json.gz','rt'))['rc']==0
write('controls.csv',[dict(control='forwarding host cases',cases=65,result='32 checked trusted requirements; source bodies unchanged; pointer overlays/qualifiers/offsets/conditional consumers refuse'),dict(control='pointer-overlay trial',cases=1,result='initial candidate fails new overlay exclusion; final guard passes'),dict(control='original operation comparisons',cases=17,result='LLVM diff0; complete .text and writer tables identical'),dict(control='invalid typed callers',cases=3,result='map,NULL,nonzero scalar reject before execution'),dict(control='lock source differential',cases=512,result='native module and actual typed-log_wait BPF path agree'),dict(control='baseline fixture',cases=1,result='ordinary-memory fixture admits; not executed; no fixture admission gain claimed')])
I=ROOT/'.build/p-native-next-layer-bulk-20261014/image'
paths=[B/n for n in ['types-before.so','types-after.so','abi.so','driver','loader','fixture-before.o','fixture-after.o','execute','native-module/oracle.ko']]+[I/n for n in ['arch/x86/boot/bzImage','vmlinux','tools/bpf/resolve_btfids/libbpf/libbpf.a']]+[ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage']
write('identities.csv',(dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p))for p in paths))
print(json.dumps(dict(group=17,new=sum(x['new_admission']for x in members),lost=sum(x['lost']for x in members),first_stop_cleared=sum(x['first_ownership_stop_cleared']for x in members),records=512)))

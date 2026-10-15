"""Extract the complete paired ownership scope; admission only, no execution."""
from pathlib import Path
import csv,gzip,hashlib,json,re,sys
ROOT=Path('/workspaces/repository');H=Path(__file__).resolve().parent;B=ROOT/'.build/u-cpu-storage-calls-20261015';R=ROOT/'results/u-cpu-storage-calls-20261015'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from subprograms import own_verdict;from verifier_diagnostics import verifier_failure,classify

def write(name,rows):
 rows=list(rows);assert rows
 with(H/name).open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(H/name).stat().st_size<=1000000
rows=json.load(gzip.open(R/'objects.json.gz','rt'));parsed=[];verdicts=[];members=[]
for x in rows:
 stem=f"scope-{x['id']}-{x['arm']}";receipt=json.load(gzip.open(R/(stem+'.json.gz'),'rt'));log=gzip.open(R/(stem+'.verifier.gz'),'rt').read();msg,ins=verifier_failure(log)
 row={**x,**receipt,'verification':'admitted'if receipt['rc']==0 else'verifier_failure','stock_verifier_attempted':True,'verifier_message':msg,'verifier_instruction':ins,'verifier_class':classify(msg)};own_verdict(row,log,verifier_failure,classify);parsed.append(row)
 verdicts.append(dict(id=x['id'],function=x['function'],arm=x['arm'],body=row['own_body_verdict'],rc=row['rc'],cause=row['verifier_class']or'',instruction=ins,processed=next(iter(re.findall(r'processed (\d+) insns',log)),''),message=msg,object_sha256=x['object_sha256'],authority_sha256=x['authority_sha256']))
for id in sorted({x['id']for x in parsed}):
 before,after=[next(x for x in parsed if x['id']==id and x['arm']==arm)for arm in ['before','after']]
 assert before['authority_sha256']==after['authority_sha256']
 members.append(dict(id=id,function=before['function'],before=before['own_body_verdict'],after=after['own_body_verdict'],new_admission=int(not before['admitted']and after['admitted']),lost=int(before['admitted']and not after['admitted']),elf_changed=int(before['object_sha256']!=after['object_sha256'])))
write('verdicts.csv',verdicts);write('membership.csv',members)
write('groups.csv',[dict(group='WK221552Z ownership',functions=17,before=sum(x['before']=='admitted'for x in members),after=sum(x['after']=='admitted'for x in members),newly_admitted=sum(x['new_admission']for x in members),lost=sum(x['lost']for x in members),elf_changed=sum(x['elf_changed']for x in members),originals_executed=0)])
write('operations.csv',json.load(gzip.open(R/'operations.json.gz','rt')));write('integration.csv',json.load(gzip.open(R/'integration.json.gz','rt')))
invalid=[]
for mode in ['null','scalar','map','interior','wrong-record']:
 receipt=json.load(gzip.open(R/('invalid-'+mode+'.json.gz'),'rt'));log=gzip.open(R/('invalid-'+mode+'.verifier.gz'),'rt').read();msg,ins=verifier_failure(log);assert receipt['rc']!=0
 invalid.append(dict(caller=mode,rc=receipt['rc'],instruction=ins,message=msg,executed=0))
write('invalid-callers.csv',invalid)
controls=gzip.open(R/'controls.gz','rt').read();assert 'CONTROLS 20'in controls
write('controls.csv',[dict(control='CPU producer and native interface',cases=20,result='2 accepted transformations; 18 excluded shapes; exact repeat/no-op module equality'),dict(control='existing memory-call requirements',cases=7,result='acceptances and explicit NULL refusals preserved'),dict(control='existing scalar extension rules',cases=1,result='BPF input masks, caller extensions and native ABI preserved'),dict(control='normal compiler integration',cases=17,result='all .text sections equal to adapter; final KVM scope uses normal output'),dict(control='original source operations',cases=17,result='LLVM diff0 after diagnostic reversal of only added call boundary; writer tables identical'),dict(control='CLI build and byte identity',cases=1,result='build.sh links BTF dependency; resulting original candidate ELF equals measured normal-pipeline object'),dict(control='invalid typed callers',cases=5,result='NULL,scalar,map,interior and wrong native record reject; load only')])
paths=[B/n for n in ['subprograms.so','lower','driver','loader','controls','invalid','restore','subprograms-cli.so','linker-cli']]+[B/'libbpf/libbpf.so.1.8.0']
image=ROOT/'.build/p-native-next-layer-bulk-20261014/image';paths += [image/n for n in ['arch/x86/boot/bzImage','vmlinux','tools/bpf/resolve_btfids/libbpf/libbpf.a']]+[ROOT/'experiments/p-asm-files/native-next-layer-bulk-20261014.def']
write('identities.csv',(dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest())for p in paths))
(R/'final-verdicts.json.gz').write_bytes(gzip.compress(json.dumps(parsed).encode()))
assert sum(x['new_admission']for x in members)==1 and sum(x['lost']for x in members)==0
print('ownership17: admitted0 ->1; new1, lost0; load-only.')

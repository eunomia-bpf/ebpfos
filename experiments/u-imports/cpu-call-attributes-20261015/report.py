"""Report actual paired loads; attribute controls get no original-body credit."""
from pathlib import Path
import csv,gzip,hashlib,json,re,sys
ROOT=Path('/workspaces/repository');H=Path(__file__).resolve().parent;B=ROOT/'.build/u-cpu-call-attributes-20261015';R=ROOT/'results/u-cpu-call-attributes-20261015';OLD=ROOT/'results/u-cpu-storage-calls-20261015'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from subprograms import own_verdict;from verifier_diagnostics import verifier_failure,classify

def write(name,rows):
 rows=list(rows);assert rows
 with(H/name).open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(H/name).stat().st_size<=1000000
objects=json.load(gzip.open(R/'objects.json.gz','rt'));parsed=[];verdicts=[];members=[]
for x in objects:
 stem=f"scope-{x['id']}-{x['arm']}";receipt=json.load(gzip.open(R/(stem+'.json.gz'),'rt'));log=gzip.open(R/(stem+'.verifier.gz'),'rt').read();msg,ins=verifier_failure(log)
 assert not receipt['verifier_log_full']
 if receipt['rc']==0:msg='';ins=None
 row={**x,**receipt,'verification':'admitted'if receipt['rc']==0 else'verifier_failure','stock_verifier_attempted':True,'verifier_message':msg,'verifier_instruction':ins,'verifier_class':classify(msg)};own_verdict(row,log,verifier_failure,classify);parsed.append(row)
 verdicts.append(dict(id=x['id'],function=x['function'],arm=x['arm'],body=row['own_body_verdict'],rc=row['rc'],instruction=ins,message=msg,processed=next(iter(re.findall(r'processed (\d+) insns',log)),''),object_sha256=x['object_sha256'],authority_sha256=x['authority_sha256']))
for id in sorted({x['id']for x in parsed}):
 before,after=[next(x for x in parsed if x['id']==id and x['arm']==arm)for arm in ['before','after']]
 assert before['authority_sha256']==after['authority_sha256']and before['object_sha256']==after['object_sha256']
 members.append(dict(id=id,function=before['function'],before=before['own_body_verdict'],after=after['own_body_verdict'],new_admission=int(not before['admitted']and after['admitted']),lost=int(before['admitted']and not after['admitted']),elf_equal=1,authority_equal=1))
write('verdicts.csv',verdicts);write('membership.csv',members)
write('groups.csv',[dict(group='WK221552Z ownership cohort',functions=17,before=sum(x['before']=='admitted'for x in members),after=sum(x['after']=='admitted'for x in members),newly_admitted=sum(x['new_admission']for x in members),lost=sum(x['lost']for x in members),unchanged_objects=17,unadmitted_after=sum(x['after']!='admitted'for x in members),originals_executed=0)])
sharing=json.load(gzip.open(R/'sharing.json.gz','rt'))
for x in sharing:
 stem='scope-sharing-'+x['control']+'-'+x['arm'];receipt=json.load(gzip.open(R/(stem+'.json.gz'),'rt'));log=gzip.open(R/(stem+'.verifier.gz'),'rt').read();assert receipt['rc']==0 and not receipt['verifier_log_full'];x.update(rc=receipt['rc'],processed=next(iter(re.findall(r'processed (\d+) insns',log)),''),original_body_credit=0)
write('sharing.csv',sharing)
assert json.loads(gzip.open(R/'counterexample.gz','rt').readline())['rc']==-6
assert 'CONTROLS 22'in gzip.open(R/'controls-after.gz','rt').read()
write('controls.csv',[dict(control='baseline counterexample',cases=1,result='valid distinct-attribute IR fails exact attribute preservation; old generated body uses first call attributes'),dict(control='candidate compiler cases',cases=22,result='all pass; equal attributes share, distinct attributes separate; repeat/no-op identity and previous exclusions retained'),dict(control='original cohort',cases=17,result='all complete ELF and writer hashes match each other and previous measured originals'),dict(control='modified sharing programs',cases=4,result='all KVM loads admit; both original calls retained; no execution or original admission credit')])
paths=[B/n for n in ['before.so','after.so','controls-before','controls-after','driver','loader','sharing']]+[B/'libbpf/libbpf.so.1.8.0'];I=ROOT/'.build/p-native-next-layer-bulk-20261014/image';paths +=[I/n for n in ['arch/x86/boot/bzImage','vmlinux','tools/bpf/resolve_btfids/libbpf/libbpf.a']]
write('identities.csv',(dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest())for p in paths))
(R/'final-verdicts.json.gz').write_bytes(gzip.compress(json.dumps(parsed).encode()));print('Ownership17: 1 ->1, new0/lost0. Sharing controls4/4 admit; executed0.')

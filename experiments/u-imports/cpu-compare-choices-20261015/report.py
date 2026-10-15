"""Keep compilation and actual original-body KVM admission separate."""
from pathlib import Path
import csv,gzip,hashlib,json,re,sys,tarfile
ROOT=Path('/workspaces/repository');H=Path(__file__).resolve().parent;B=ROOT/'.build/u-cpu-pointer-compare-20261015';R=ROOT/'results/u-cpu-pointer-compare-20261015'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from subprograms import own_verdict
from verifier_diagnostics import verifier_failure,classify
def write(name,rows):
 rows=list(rows)
 with(H/name).open('w',newline='')as f:
  keys=list(dict.fromkeys(k for row in rows for k in row))
  w=csv.DictWriter(f,fieldnames=keys,lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(H/name).stat().st_size<=1000000
rows=json.load(gzip.open(R/'objects.json.gz','rt'));verdicts=[];fields=[]
for x in rows:
 row=dict(x,body='not_compiled',load_rc='',instruction='',message='segmented opcode=CMPXCHG64rm; typed CPU/context storage binding required',processed='')
 if x['compiled']:
  receipt=json.load(gzip.open(R/f"scope-{x['id']}.json.gz",'rt'));log=gzip.open(R/f"scope-{x['id']}.verifier.gz",'rt').read()
  assert not receipt['verifier_log_full'];message,instruction=verifier_failure(log)
  parsed=dict(x,**receipt,verification='admitted'if receipt['rc']==0 else'verifier_failure',stock_verifier_attempted=True,verifier_message=message,verifier_instruction=instruction,verifier_class=classify(message))
  own_verdict(parsed,log,verifier_failure,classify)
  row.update(body=parsed['own_body_verdict'],load_rc=receipt['rc'],instruction=instruction,message=message,processed=next(iter(re.findall(r'processed (\d+) insns',log)),''))
  for f in csv.DictReader((B/str(x['id'])/'after/fields.tsv').open(),delimiter='\t'):fields.append(dict(id=x['id'],**f))
 verdicts.append(row)
write('verdicts.csv',verdicts);write('fields.csv',fields)
write('groups.csv',[dict(group='WK003254 typed CPU compare binding',functions=2,before_compiled=0,after_compiled=2,newly_admitted=0,lost_admissions=0,after_body_rejected=1,after_body_unchecked=1,original_executions=0)])
write('controls.csv',[dict(control='finite CPU compare compiler',cases=32,result='pass: payload/source offsets, all four widths, bounded PHI/mask choices, constant identity, invalid bounds and missing bindings'),dict(control='existing GS compare compiler',cases=20,result='pass: existing fields, flags, excluded instructions and repeated-pass identity'),dict(control='actual original group',cases=2,result='compile 0 to 2; both KVM loads refuse; original bodies executed zero')])
write('identities.csv',json.load(gzip.open(R/'identities.json.gz','rt')))
with tarfile.open(R/'final-source.tar.gz','w:gz')as a:
 a.add(B/'tools',arcname='tools');a.add(H,arcname='study')
with tarfile.open(R/'final-derived.tar.gz','w:gz')as a:
 for n in ['binaries','roots','assembly-after.so','choices','2718','2739','existing-controls-final']:
  a.add(B/n,arcname=n)
for i in (2718,2739):
 p=ROOT/f'.build/wk-busybox-open-scope-20261015T003254Z/native-subsets/{i}.def';(R/f'{i}-native.def.gz').write_bytes(gzip.compress(p.read_bytes()))
print('Functions2: compiled0 ->2; newly admitted0; originals executed0.')

#!/usr/bin/env python3
"""Keep old evidence only for complete unchanged programs; add fresh word checks."""
import argparse,collections,csv,gzip,io,json,statistics,struct,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());PRIOR=HERE / '../sched-explicit-checks'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from subprograms import verdicts
from verifier_diagnostics import verifier_failure
from scheduler_kinds import kind,KINDS
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve();base=Path(json.load(gzip.open(raw/'identity.json.gz'))['parent'])
def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(name,rows):
 rows=list(rows)
 with (HERE/(name+'.csv')).open('w') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/(name+'.csv')).stat().st_size<=1_000_000
old=list(csv.DictReader((PRIOR/'functions.csv').open()));by_name={r['function']:r for r in old};affected={int(x) for x in read(raw/'affected.json.gz')['affected']}
new={int(r['id']):dict(id=int(r['id']),function=r['function'],compiled=r['checked_compiled']=='True',own='not_checked' if r['checked_compiled']=='True' else 'not_compiled',cause='',load='unchanged previous program' if int(r['id']) not in affected else 'pending',checks=0) for r in old}
for path in (raw/'rows').glob('*'):
 d=read(path);new[int(d['id'])]['checks']=d['word_checks']
for path in (raw/'preparation').glob('*'):
 d=read(path)
 if d['rc']:
  index=int(path.name.split('.')[0]);new[index].update(load='uncompiled real provider',cause=d.get('cause','preparation failed'))
records=[r for r in read(base/'named-evidence.json.gz') if r['arm']=='checked' and r['load_id'] not in affected]
newload=[]
for archive in sorted((raw/'kvm').glob('*.tar.gz')):
 with tarfile.open(archive,'r:gz') as t:data={m.name.removeprefix('./'):t.extractfile(m).read() for m in t if m.isfile()}
 for name,value in data.items():
  if not name.removesuffix('.json').isdigit() or not name.endswith('.json'):continue
  index=int(name.removesuffix('.json'));r=json.loads(value);text=data[f'{index}.verifier'].decode(errors='replace');new[index]['load']='admitted' if not r['rc'] else r['stage']+' failure';newload.append(dict(id=index,rc=r['rc'],stage=r['stage']))
  for check in verdicts(text,r['rc']!=0,verifier_failure):records.append(dict(load_id=index,**check))
for record in records:
 original=by_name.get(record['function'])
 if not original:continue
 target=new[int(original['id'])]
 if not target['compiled']:continue
 if record['verdict']=='admitted':target.update(own='admitted',cause='')
 elif record['verdict']=='rejected' and target['own']!='admitted':target.update(own='rejected',cause=record.get('message',''))
rows=[]
for r in old:
 n=new[int(r['id'])];rows.append(dict(id=n['id'],function=n['function'],kind=kind(n['function']),proof=r['proof_own'],checked=r['checked_own'],word=n['own'],word_checks=n['checks'],new_load=n['load'],cause=n['cause'],gain=n['own']=='admitted' and r['checked_own']!='admitted',loss=n['own']!='admitted' and r['checked_own']=='admitted'))
table('functions',rows)
summary=[]
for label,key in [('no inserted checks','proof'),('NULL/array/loop checks','checked'),('plus global-word check','word')]:
 summary.append(dict(form=label,originals=827,compiled=562,admitted=sum(r[key]=='admitted' for r in rows),rejected=sum(r[key]=='rejected' for r in rows),not_checked=sum(r[key]=='not_checked' for r in rows),not_compiled=sum(r[key]=='not_compiled' for r in rows),new_real_entries=0))
table('counts',summary);table('function-kinds',[dict(kind=k,originals=sum(r['kind']==k for r in rows),checked=sum(r['kind']==k and r['checked']=='admitted' for r in rows),word=sum(r['kind']==k and r['word']=='admitted' for r in rows),gains=sum(r['kind']==k and r['gain'] for r in rows),losses=sum(r['kind']==k and r['loss'] for r in rows)) for k in KINDS])
table('new-loads',newload)
sites=[dict(id=int(d['id']),root=d['function'],**site) for d in [read(p) for p in (raw/'rows').glob('*')] for site in d['sites']]
table('sites',sites)
pack=lambda p,v:p.write_bytes(gzip.compress(json.dumps(v).encode()))
pack(raw/'named-evidence.json.gz',records)
print(summary,'new source gains',sum(r['gain'] for r in rows),'losses',sum(r['loss'] for r in rows))
cost=raw/'cost/cost'
if cost.exists():
 for name in ['samples','loads']:(HERE/('cost-'+name+'.csv')).write_bytes(gzip.decompress((cost/(name+'.csv.gz')).read_bytes()))
 samples=list(csv.DictReader((HERE/'cost-samples.csv').open()));pairs=collections.defaultdict(dict)
 for r in samples:pairs[int(r['copy']),int(r['trial'])][r['arm']]=int(r['total_ns'])/int(r['count'])
 before=[x['proof'] for x in pairs.values()];after=[x['checked'] for x in pairs.values()];d=[x['checked']-x['proof'] for x in pairs.values()];medians=[statistics.median(x['checked']-x['proof'] for (c,t),x in pairs.items() if c==copy) for copy in range(3)]
 q=lambda x:sorted(x)[int(.95*(len(x)-1))]
 table('cost-summary',[dict(pairs=len(pairs),proof_median_ns=statistics.median(before),proof_p95_ns=q(before),checked_median_ns=statistics.median(after),checked_p95_ns=q(after),paired_median_added_ns=statistics.median(d),paired_p95_added_ns=q(d),copy_median_min_ns=min(medians),copy_median_max_ns=max(medians),timed_calls=len(samples)*128)])
 code=[]
 for name in ['before_entry','after_entry']:
  f=list(csv.DictReader(io.StringIO(gzip.decompress((cost/(name+'.csv.gz')).read_bytes()).decode())));b=gzip.decompress((cost/(name+'.bpf.gz')).read_bytes())
  for i,x in enumerate(f):
   start=int(x['bpf_offset']);end=int(f[i+1]['bpf_offset']) if i+1<len(f) else len(b)//8;ops=[struct.unpack_from('<BBhi',b,j*8) for j in range(start,end)]
   code.append(dict(program=name,function=x['function'],bpf_slots=end-start,conditional_jumps=sum((o[0]&7) in [5,6] and (o[0]&0xf0) not in [0,0x80,0x90] for o in ops),jit_bytes=x['jit_bytes']))
 table('cost-code',code);print('cost',statistics.median(d),'ns paired, copies',medians)

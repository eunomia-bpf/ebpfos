#!/usr/bin/env python3
"""Keep old evidence only for complete unchanged programs; add fresh operand checks."""
import argparse,collections,csv,gzip,json,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());PRIOR=HERE / '../sched-global-word-checks'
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
old=list(csv.DictReader((PRIOR/'functions.csv').open()));compiled_rows={r['id']:r for r in csv.DictReader((HERE / '../sched-explicit-checks/functions.csv').open())};by_name={r['function']:r for r in old};affected={int(x) for x in read(raw/'affected.json.gz')['affected']}
new={int(r['id']):dict(id=int(r['id']),function=r['function'],compiled=compiled_rows[r['id']]['checked_compiled']=='True',own='not_checked' if compiled_rows[r['id']]['checked_compiled']=='True' else 'not_compiled',cause=r['cause'] or compiled_rows[r['id']]['checked_cause'],load='unchanged previous program' if int(r['id']) not in affected else 'pending',checks=0) for r in old}
for path in (raw/'rows').glob('*'):
 d=read(path);new[int(d['id'])]['checks']=d['operand_checks']
for path in (raw/'preparation').glob('*'):
 d=read(path)
 if d['rc']:
  index=int(path.name.split('.')[0]);new[index].update(load='uncompiled real provider',cause=d.get('cause','preparation failed'))
records=[r for r in read(base/'named-evidence.json.gz') if int(r['load_id']) not in affected]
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
 n=new[int(r['id'])];rows.append(dict(id=n['id'],function=n['function'],kind=kind(n['function']),proof=r['proof'],checked=r['checked'],word=r['word'],operand=n['own'],operand_checks=n['checks'],new_load=n['load'],cause=n['cause'],gain=n['own']=='admitted' and r['word']!='admitted',loss=n['own']!='admitted' and r['word']=='admitted'))
table('functions',rows)
summary=[]
for label,key in [('no inserted checks','proof'),('NULL/array/loop checks','checked'),('plus global-word check','word'),('plus per-CPU operand NULL check','operand')]:
 summary.append(dict(form=label,originals=827,compiled=562,admitted=sum(r[key]=='admitted' for r in rows),rejected=sum(r[key]=='rejected' for r in rows),not_checked=sum(r[key]=='not_checked' for r in rows),not_compiled=sum(r[key]=='not_compiled' for r in rows),new_real_entries=0))
table('counts',summary);table('function-kinds',[dict(kind=k,originals=sum(r['kind']==k for r in rows),checked=sum(r['kind']==k and r['checked']=='admitted' for r in rows),word=sum(r['kind']==k and r['word']=='admitted' for r in rows),operand=sum(r['kind']==k and r['operand']=='admitted' for r in rows),gains=sum(r['kind']==k and r['gain'] for r in rows),losses=sum(r['kind']==k and r['loss'] for r in rows)) for k in KINDS])
table('new-loads',newload)
sites=[dict(id=int(d['id']),root=d['function'],**site) for d in [read(p) for p in (raw/'rows').glob('*')] for site in d['sites']]
table('sites',sites)
pack=lambda p,v:p.write_bytes(gzip.compress(json.dumps(v).encode()))
pack(raw/'named-evidence.json.gz',records)
print(summary,'new source gains',sum(r['gain'] for r in rows),'losses',sum(r['loss'] for r in rows))

assert all(r['new_load']!='pending' for r in rows)
assert len(newload)==sum(read(p)['rc']==0 and not read(p)['identical_program'] for p in (raw/'preparation').glob('*'))
assert not any(r['loss'] for r in rows), 'an earlier own-body admission was lost'

failures=collections.Counter((r['operand'],r['cause']) for r in rows if r['operand']!='admitted')
table('failure-classes',[dict(own=own,cause=cause,functions=n) for (own,cause),n in failures.most_common()])
table('host-controls',read(raw/'host-controls.json.gz'))

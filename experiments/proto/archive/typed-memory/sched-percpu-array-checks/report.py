#!/usr/bin/env python3
"""Join one fresh source-body admission with the unchanged checked cut."""
import argparse,collections,csv,gzip,hashlib,io,json,re,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from subprograms import verdicts
from verifier_diagnostics import verifier_failure
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve()
def read(p):return json.load(gzip.open(p,'rt'))
def table(name,rows):
 rows=list(rows);assert rows;fields=list(dict.fromkeys(k for r in rows for k in r))
 with (HERE/(name+'.csv')).open('w') as f:
  writer=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert (HERE/(name+'.csv')).stat().st_size<=1_000_000
identity=read(raw/'identity.json.gz');name='account_system_index_time';loads=[]
for folder in ['comparison','payload-comparison','authority-comparison']:
 programs={r['id']:r for r in read(raw/folder/'programs.json.gz')}
 seen=set()
 for archive in (raw/folder/'kvm').glob('*.tar.gz'):
  with tarfile.open(archive) as t:data={m.name.removeprefix('./'):t.extractfile(m).read() for m in t if m.isfile()}
  for index,program in programs.items():
   if str(index)+'.json' not in data:continue
   assert index not in seen;seen.add(index)
   result=json.loads(data[str(index)+'.json']);log=data[str(index)+'.verifier'].decode(errors='replace')
   named=[r for r in verdicts(log,bool(result['rc']),verifier_failure) if r['function']==name];assert len(named)==1
   named=named[0];processed=re.findall(r'processed (\d+) insns \(limit (\d+)\)',log)
   mode='source-derived authority' if folder=='authority-comparison' else program['mode']
   loads.append(dict(form=mode,function=name,rc=result['rc'],body=named['verdict'],instruction=named.get('instruction',''),cause=named.get('message',''),processed=processed[-1][0],limit=processed[-1][1],reported_program_slots=result['load_instructions'],slot_scope='post-verifier translated' if not result['rc'] else 'pre-verifier libbpf',object_sha256=hashlib.sha256(gzip.decompress((raw/folder/'load-objects'/(str(index)+'.o.gz')).read_bytes())).hexdigest(),authority_sha256=hashlib.sha256(gzip.decompress((raw/folder/'field-authority.tsv.gz').read_bytes())).hexdigest(),raw=str(archive.relative_to(ROOT))))
 assert seen==set(programs)
assert len(loads)==5
assert [r['form'] for r in loads if r['body']=='admitted']==['source-derived authority']
payload=next(r for r in loads if r['form']=='payload');final=loads[-1]
assert payload['object_sha256']==final['object_sha256'] and payload['authority_sha256']!=final['authority_sha256']
table('loads',loads)
shapes=[]
for mode in ['range','select','payload']:
 records=[read(p) for p in (raw/mode/'rows').glob('*')];assert len(records)==778
 changed=[r for r in records if r['checks']];assert len(changed)==1 and changed[0]['function']==name
 shapes.append(dict(form=mode,inspected=778,changed_units=1,checks=1,array_elements=10,case_instructions=1 if mode=='range' else 10,payload=149408,writer_table='original WK'))
table('shapes',shapes)
delta=read(raw/'authority/authority-delta.json.gz');assert len(delta['added'])==10 and not delta['removed']
table('authority',[dict(zip(['function','btf_id','offset','size'],r.split('\t'))) for r in delta['added']])
prior=list(csv.DictReader((HERE / '../sched-atomic-word-checks/all-checks-functions.csv').open()));assert len(prior)==827
assert sum(r['after']=='admitted' for r in prior)==282
root=next(r for r in prior if r['function']==name)
assert root['checks']=='0' and root['fresh_program']=='False' and root['after']=='rejected'
preparation=read(raw/'payload/preparation/4110.json.gz');assert preparation['members']==[name] and preparation['elf_functions']==2
rows=[]
for row in prior:
 current=row['after'];changed=row['function']==name
 rows.append(dict(function=row['function'],kind=row['kind'],compiled=row['compiled'],wk_control=row['before'],prior_checked=current,after='admitted' if changed else current,changed_by_this_step=changed,cause='' if changed else row['cause']))
assert sum(r['after']=='admitted' for r in rows)==283
assert not any(r['prior_checked']=='admitted' and r['after']!='admitted' for r in rows)
table('functions',rows)
table('gains',[r for r in rows if r['changed_by_this_step']])
table('counts',[dict(form=form,originals=827,compiled=778,**{v:sum(r[key]==v for r in rows) for v in ['admitted','rejected','not_checked','not_compiled']},source_executions=0,new_timing_calls=0) for form,key in [('WK existing checks','wk_control'),('prior four extra rules','prior_checked'),('plus checked per-CPU instruction offsets','after')]])
table('kinds',[dict(kind=k,originals=sum(r['kind']==k for r in rows),before=sum(r['kind']==k and r['prior_checked']=='admitted' for r in rows),after=sum(r['kind']==k and r['after']=='admitted' for r in rows)) for k in sorted({r['kind'] for r in rows})])
table('host-controls',read(raw/'host-controls.json.gz'))
code=[]
for mode in ['control','range','select','payload']:
 lines=gzip.decompress((raw/(mode+'-symbols.gz')).read_bytes()).decode().split('\n',1)[1].splitlines()
 for line in lines:
  fields=line.split()
  if len(fields)>=8 and fields[3]=='FUNC' and fields[6]!='UND':
   code.append(dict(form=mode,function=fields[-1],elf_bpf_slots=int(fields[2])//8,scope='before ordinary verifier expansion; not JIT code or runtime'))
table('code',code)
table('route-comparison',[
 dict(compiler='1b25d387c',compiled=562,control='without inserted NULL/backedge checks',control_admitted=118,checked_admitted=217,pure_proof_comparison=True),
 dict(compiler='fab7fa73a',compiled=778,control='WK already has NULL/backedge checks',control_admitted=271,checked_admitted=283,pure_proof_comparison=False)])
table('cost-scope',[
 dict(check='NULL',added_median_min_ns=.3125,added_median_max_ns=.3125,source='sched-explicit-checks/cost-summary.csv',scope='isolated same-image fixture'),
 dict(check='ordinary word',added_median_min_ns=.625,added_median_max_ns=.625,source='sched-global-word-checks/cost-summary.csv',scope='isolated same-image fixture'),
 dict(check='fixed array',added_median_min_ns=.625,added_median_max_ns=1.875,source='sched-explicit-checks/cost-summary.csv',scope='isolated same-image fixture'),
 dict(check='atomic word',added_median_min_ns=0,added_median_max_ns=.078125,source='sched-atomic-word-checks/cost-summary.csv',scope='isolated same-image fixture; net address work changes'),
 dict(check='iteration budget',added_median_min_ns=13.4,added_median_max_ns=24.5,source='sched-explicit-checks/prior-budget-cost.csv',scope='older image; 16-128 iterations'),
 dict(check='new per-CPU selection',added_median_min_ns='',added_median_max_ns='',source='loads.csv; code.csv',scope='not timed; source body load-only')])
print('Five ordinary KVM loads; one new named body. Checked admissions 282 -> 283, losses 0.')
print(json.dumps(loads,indent=2))

#!/usr/bin/env python3
"""Compare fresh unchecked bodies with the byte-matched checked source cut."""
import argparse,collections,csv,gzip,hashlib,json,re,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from subprograms import verdicts
from verifier_diagnostics import verifier_failure
def failure(log):
 message,instruction=verifier_failure(log)
 if message.startswith('no terminating verifier diagnostic'):
  # Observed refusal not recognized by the shared diagnostic vocabulary.
  matches=re.findall(r'^R\d+ tried to subtract pointer from scalar$',log,re.M)
  if matches:message=matches[-1]
 return message,instruction
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve()
def read(path):return json.load(gzip.open(path,'rt'))
def table(name,rows):
 rows=list(rows);assert rows;fields=list(dict.fromkeys(k for r in rows for k in r))
 with (HERE/(name+'.csv')).open('w') as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/(name+'.csv')).stat().st_size<=1_000_000
identity=read(raw/'identity.json.gz');base=Path(identity['baseline'])
checked={r['function']:r for r in csv.DictReader((HERE / '../sched-percpu-array-checks/functions.csv').open())}
older={r['function']:r for r in csv.DictReader((HERE / '../sched-explicit-checks/functions.csv').open())}
records={read(p)['function']:read(p) for p in (raw/'rows').glob('*')};assert len(records)==len(checked)==len(older)==827
for name,r in records.items():
 assert r.get('control',{}).get('compiled',False)==(checked[name]['compiled']=='True')
 if r.get('control',{}).get('compiled'):assert r['control']['matches_recorded_unit']
def arm_results(arm):
 prepared={read(p)['id']:read(p) for p in (raw/arm/'preparation').glob('*')}
 expected={i for i,r in prepared.items() if r['rc']==0};loaded=[];named=[];stops={}
 for archive in sorted((raw/arm/'kvm').glob('*.tar.gz')):
  with tarfile.open(archive) as t:data={m.name.removeprefix('./'):t.extractfile(m).read() for m in t if m.isfile()}
  for filename,blob in data.items():
   if not filename.endswith('.json') or not filename[:-5].isdigit():continue
   index=int(filename[:-5]);result=json.loads(blob);log=data[filename[:-5]+'.verifier'].decode(errors='replace')
   checks=verdicts(log,bool(result['rc']),failure)
   if result['rc']:
    stops[index]=failure(log)[0]
    if not stops[index]:stops[index]=failure(data.get(filename[:-5]+'.libbpf',b'').decode(errors='replace'))[0] or 'no saved terminating diagnostic; stage='+result['stage']
   named.extend(dict(load_id=index,**r) for r in checks)
   processed=re.findall(r'processed (\d+) insns \(limit (\d+)\)',log)
   loaded.append(dict(arm=arm,id=index,rc=result['rc'],stage=result['stage'],functions=result['global_functions'],reported_slots=result['load_instructions'],log_bytes=result['verifier_log_bytes'],log_capacity=result['verifier_log_capacity'],log_full=result['verifier_log_full'],instruction_check=bool(processed),processed=processed[-1][0] if processed else '',limit=processed[-1][1] if processed else '',raw=str(archive.relative_to(ROOT))))
 assert {r['id'] for r in loaded}==expected and len(loaded)==len(expected)==763
 evidence={name:dict(verdict='not_checked' if r.get(arm,{}).get('compiled') else 'not_compiled',cause=r.get(arm,{}).get('cause') or r.get('cause') or '',load_id='',instruction='') for name,r in records.items()}
 for r in sorted(named,key=lambda x:x['load_id']):
  if r['function'] not in evidence or not records[r['function']].get(arm,{}).get('compiled'):continue
  n=evidence[r['function']]
  if r['verdict']=='admitted':n.update(verdict='admitted',cause='',load_id=r['load_id'],instruction='')
  elif r['verdict']=='rejected' and n['verdict'] not in ['admitted','rejected']:n.update(verdict='rejected',cause=r.get('message') or r.get('diagnostic_note',''),load_id=r['load_id'],instruction=r.get('instruction',''))
 for name,r in records.items():
  if evidence[name]['verdict']=='not_compiled' and r.get(arm,{}).get('outside_bodies'):evidence[name]['cause']='source-cut refusal: '+','.join(r[arm]['outside_bodies'])
  if evidence[name]['verdict']=='not_checked':
   if prepared.get(r['id'],{}).get('rc'):evidence[name]['cause']=prepared[r['id']]['cause']
   elif r['id'] in stops:evidence[name]['cause']='load stopped before this body: '+stops[r['id']]
 (raw/('named-'+arm+'-evidence.json.gz')).write_bytes(gzip.compress(json.dumps(named).encode()))
 return evidence,loaded,prepared
proof,proof_loads,proof_prepared=arm_results('proof')
control,control_loads,control_prepared=arm_results('control')
loaded=proof_loads+control_loads
preparation_controls=[]
assert set(proof_prepared)==set(control_prepared)
for index,p in sorted(proof_prepared.items()):
 c=control_prepared[index];assert p['members']==c['members'] and p['rc']==c['rc']
 row=dict(id=index,function=p['function'],members=len(p['members']),rc=p['rc'])
 if not p['rc']:
  blobs={arm:gzip.decompress((raw/arm/'load-objects'/(str(index)+'.o.gz')).read_bytes()) for arm in ['proof','control']}
  row.update(identical_elf=blobs['proof']==blobs['control'],proof_sha256=hashlib.sha256(blobs['proof']).hexdigest(),control_sha256=hashlib.sha256(blobs['control']).hexdigest())
 preparation_controls.append(row)
table('preparation-controls',preparation_controls)
rows=[];sources=[]
for name,prior in checked.items():
 record=records[name];index=record['id'];p=proof[name];c=control[name]
 null_all=null_root=loop_all=loop_root=0
 log=raw/'compile'/str(index)/'control/types.gz'
 if log.exists():
  for line in gzip.decompress(log.read_bytes()).decode(errors='replace').splitlines()[1:]:
   if line.startswith('{'):
    d=json.loads(line)
    if 'checked_null_uses' in d:
     null_all=d['checked_null_uses'];null_root=sum(f['inserted_checks'] for f in d['functions'] if f['function']==name)
 log=raw/'compile'/str(index)/'control/loop-checks.gz'
 if log.exists():
  for function,n in re.findall(r'checked_loop_backedges (\S+) edges=(\d+)',gzip.decompress(log.read_bytes()).decode(errors='replace')):
   loop_all+=int(n);loop_root+=int(n) if function==name else 0
 sources.append(dict(id=index,function=name,control_compiled=record.get('control',{}).get('compiled',False),proof_compiled=record.get('proof',{}).get('compiled',False),control_byte_match=record.get('control',{}).get('matches_recorded_unit',''),unit_differs=record.get('proof',{}).get('unit_sha256')!=record.get('control',{}).get('unit_sha256'),null_checks_root=null_root,null_checks_unit=null_all,loop_edges_root=loop_root,loop_edges_unit=loop_all))
 rows.append(dict(id=index,function=name,kind=prior['kind'],old_compiled=older[name]['checked_compiled']=='True',control_compiled=prior['compiled']=='True',proof_compiled=record.get('proof',{}).get('compiled',False),proof=p['verdict'],direct_checks=c['verdict'],direct_cause=c['cause'],direct_load_id=c['load_id'],direct_instruction=c['instruction'],gain_direct=c['verdict']=='admitted' and p['verdict']!='admitted',loss_direct=c['verdict']!='admitted' and p['verdict']=='admitted',wk_checks=prior['wk_control'],extra_checks=prior['after'],proof_cause=p['cause'],proof_load_id=p['load_id'],proof_instruction=p['instruction']))
table('functions',rows);table('source-controls',sources);table('loads',loaded)
table('counts',[dict(form=label,originals=827,compiled=sum(r[compiled] for r in rows),**{v:sum(r[key]==v for r in rows) for v in ['admitted','rejected','not_checked','not_compiled']},new_real_entries=0) for label,key,compiled in [('without inserted NULL/backedge passes','proof','proof_compiled'),('matched inserted NULL/backedge passes','direct_checks','control_compiled'),('WK prior load preparation','wk_checks','control_compiled'),('prior incremental five-rule census','extra_checks','control_compiled')]])
table('gains',[r for r in rows if r['gain_direct']]);table('losses',[r for r in rows if r['loss_direct']] or [dict(function='',loss_direct=False,scope='none')]);table('reference-deltas',[r for r in rows if r['direct_checks']!=r['wk_checks']])
table('kinds',[dict(kind=k,originals=sum(r['kind']==k for r in rows),proof=sum(r['kind']==k and r['proof']=='admitted' for r in rows),direct_checks=sum(r['kind']==k and r['direct_checks']=='admitted' for r in rows),wk_checks=sum(r['kind']==k and r['wk_checks']=='admitted' for r in rows),extra_checks=sum(r['kind']==k and r['extra_checks']=='admitted' for r in rows),gains=sum(r['kind']==k and r['gain_direct'] for r in rows),losses=sum(r['kind']==k and r['loss_direct'] for r in rows)) for k in sorted({r['kind'] for r in rows})])
table('cohorts',[dict(cohort=label,originals=sum(test(r) for r in rows),proof=sum(test(r) and r['proof']=='admitted' for r in rows),direct_checks=sum(test(r) and r['direct_checks']=='admitted' for r in rows),wk_checks=sum(test(r) and r['wk_checks']=='admitted' for r in rows),extra_checks=sum(test(r) and r['extra_checks']=='admitted' for r in rows)) for label,test in [('previously compiled',lambda r:r['old_compiled']),('newly compiled',lambda r:not r['old_compiled'] and r['control_compiled']),('still uncompiled',lambda r:not r['old_compiled'] and not r['control_compiled'])]])
causes=collections.Counter((r['proof'],r['proof_cause']) for r in rows if r['gain_direct'])
table('gain-causes',[dict(proof=verdict,cause=cause,functions=n) for (verdict,cause),n in causes.most_common()])
table('preparation-stops',[dict(arm=arm,id=r['id'],function=r['function'],rc=r['rc'],cause=r['cause']) for arm,prepared in [('proof',proof_prepared),('control',control_prepared)] for r in prepared.values() if r['rc']])
table('check-totals',[dict(source_units=len(sources),control_byte_matches=sum(r['control_byte_match'] is True for r in sources),changed_units=sum(r['unit_differs'] and r['control_compiled'] for r in sources),root_null_checks=sum(r['null_checks_root'] for r in sources),compiled_root_null_checks=sum(r['null_checks_root'] for r in sources if r['control_compiled']),unit_null_checks_with_duplicate_support=sum(r['null_checks_unit'] for r in sources),root_budget_edges=sum(r['loop_edges_root'] for r in sources),compiled_root_budget_edges=sum(r['loop_edges_root'] for r in sources if r['control_compiled']),unit_budget_edges_with_duplicate_support=sum(r['loop_edges_unit'] for r in sources),fresh_loads=len(loaded),instruction_checks=sum(r['instruction_check'] for r in loaded),complete_loads=sum(r['rc']==0 for r in loaded),max_elf_functions=max(r['elf_functions'] for prepared in [proof_prepared,control_prepared] for r in prepared.values() if not r['rc']))])
table('cost-scope',[
 dict(check='NULL',paired_median_min_ns=.3125,paired_median_max_ns=.3125,source='sched-explicit-checks/cost-summary.csv',scope='same-image fixture; not scheduler body timing'),
 dict(check='ordinary word',paired_median_min_ns=.625,paired_median_max_ns=.625,source='sched-global-word-checks/cost-summary.csv',scope='same-image fixture'),
 dict(check='array selector',paired_median_min_ns=.625,paired_median_max_ns=1.875,source='sched-explicit-checks/cost-summary.csv',scope='same-image fixture'),
 dict(check='atomic word',paired_median_min_ns=0,paired_median_max_ns=.078125,source='sched-atomic-word-checks/cost-summary.csv',scope='same-image fixture; net address work changes'),
 dict(check='per-CPU checked selector',paired_median_min_ns=.234375,paired_median_max_ns=1.171875,source='sched-percpu-check-cost/summary.csv',scope='same-image fixture; two guests kept separate in source table'),
 dict(check='iteration budget',paired_median_min_ns=13.4,paired_median_max_ns=24.5,source='sched-explicit-checks/prior-budget-cost.csv',scope='different older image;16-128 iterations')])
table('compiler-stops',[dict(arm=arm,id=r['id'],function=name,stage=r.get(arm,{}).get('stage') or r.get('stage') or r.get('status'),cause=evidence[name]['cause']) for arm,evidence in [('proof',proof),('control',control)] for name,r in records.items() if evidence[name]['verdict']=='not_compiled'])
table('first-stops',[dict(arm=arm,verdict=v,cause=cause,functions=n) for arm,evidence in [('proof',proof),('control',control)] for (v,cause),n in collections.Counter((r['verdict'],r['cause']) for r in evidence.values() if r['verdict']!='admitted').most_common()])
print('proof/direct/WK/prior extended admissions',*[sum(r[key]=='admitted' for r in rows) for key in ['proof','direct_checks','wk_checks','extra_checks']])
print('matched gains/losses',sum(r['gain_direct'] for r in rows),sum(r['loss_direct'] for r in rows),'fresh loads',len(loaded))

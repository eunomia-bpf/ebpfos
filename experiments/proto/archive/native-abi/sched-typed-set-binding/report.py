#!/usr/bin/env python3
"""Extract actual complete-object failures and the storage/caller changes."""
from pathlib import Path
import argparse,csv,gzip,hashlib,io,json,re
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def data(p):return gzip.decompress(p.read_bytes()).decode()
def decode(name):return bytes.fromhex(name[9:]).decode() if name.startswith('__wk_btf_') else name
def write(name,rows):
 rows=list(rows)
 with (HERE/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/name).stat().st_size<=1000000

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out
 selected=list(csv.DictReader((HERE / '../sched-set-binding/whole-cohort.csv').open()))
 names={r['function'] for r in selected};assert len(names)==135
 verdicts=[];lastsafe={};object_hashes=[]
 for label in ['04-load','06-load','10-load']:
  log=data(out/label/'component.verifier.gz');receipt=json.loads(data(out/label/'component.json.gz'))
  safe={decode(n):int(i) for i,n in re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args",log)}
  matches=re.findall(r'Validating (\S+)\(\) func#(\d+)',log);function,index=matches[-1]
  error=[l for l in log.splitlines() if l.startswith('pointer store:')][-1]
  processed,limit=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\)',log)[-1]);assert limit==1000000
  assert receipt['rc']==-13 and not receipt['verifier_log_full'] and 'type=map_value expected' not in log
  for n in ['clock-before','clock-after']:assert data(out/label/(n+'.gz')).strip()=='tsc'
  rows=list(csv.DictReader(io.StringIO(data(out/'attempts'/label/'fields.tsv.gz')),delimiter='\t'))
  digest=json.loads(data(out/'attempts'/label/'object.json.gz'))['sha256'];object_hashes.append(digest)
  verdicts.append(dict(attempt=label,rc=receipt['rc'],slots=receipt['load_instructions'],processed=processed,limit=limit,writer_rows=len(rows),completed_global_checks=len(safe),completed_selected_global_checks=sum(n in names for n in safe),first_failure=decode(function),function_index=index,error=error,full_object_admitted=0,active_members=0,object_sha256=digest))
  lastsafe=safe
 assert len(set(object_hashes))==1
 assert [r['first_failure'] for r in verdicts]==['__init_swait_queue_head','calc_global_load_tick','set_sched_topology']
 write('admission.csv',verdicts)
 write('members.csv',(dict(function=r['function'],source_id=r['id'],final_independent_check_completed=int(r['function'] in lastsafe),function_index=lastsafe.get(r['function'],'')) for r in selected))
 storage=[]
 for f in sorted((out/'attempts/01-build').glob('storage-[0-9]*.log.gz')):
  row=json.loads(data(f).split('\n',1)[1]);assert row['native_kernel_storage']
  for b in row['bindings']:storage.append(dict(source_id=f.name.split('-')[1].split('.')[0],**b))
 assert len(storage)==62
 write('storage.csv',storage)
 allocations=list(csv.DictReader(io.StringIO(data(out/'allocations.csv.gz'))));bad=[r for r in allocations if r['declaration']=='0' and r['constant']=='0' and not r['name'].startswith('__wk_')];assert not bad
 args=list(csv.DictReader(io.StringIO(data(out/'arguments.csv.gz'))));args=[r for r in args if r['caller']=='__wk_load_component' and r['callee'] in ['calc_global_load_tick','update_rq_avg_idle']];assert len(args)==2 and all('i64 154' in r['producer'] and '@runqueues' in r['producer'] for r in args)
 write('runqueue-arguments.csv',args)
 write('type-map.csv',csv.DictReader(io.StringIO(data(out/'type-map.csv.gz'))))
 old=list(csv.DictReader(io.StringIO(data(out/'attempts/06-load/fields.tsv.gz')),delimiter='\t'));new=list(csv.DictReader(io.StringIO(data(out/'attempts/10-load/fields.tsv.gz')),delimiter='\t'));columns=list(new[0]);before={tuple(r[k] for k in columns) for r in old};after={tuple(r[k] for k in columns) for r in new}
 write('writer-delta.csv',[dict(change=change,**dict(zip(columns,r))) for change,rows in [('removed',before-after),('added',after-before)] for r in sorted(rows)])
 write('counts.csv',[dict(item=k,count=v) for k,v in [('selected_members',135),('functions_in_object',153),('source_units_with_typed_storage_enabled',135),('storage_bindings_across_units',62),('ksyms_declarations',sum(r['section']=='.ksyms' for r in allocations)),('private_mutable_source_definitions',len(bad)),('final_completed_selected_global_checks',sum(n in names for n in lastsafe)),('full_object_admissions',0),('published_members',0),('timed_calls',0)]])
 print(json.dumps(verdicts,indent=2))
if __name__=='__main__':main()

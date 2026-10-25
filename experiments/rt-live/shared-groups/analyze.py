"""Extract bounded getgroups PoC evidence; execution uses the shared RT pipeline."""
import argparse,csv,gzip,hashlib,io,json,math,statistics,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
from runtime.process.task_cohort import collect
from runtime.link.named_cohort import write

def packed(path):return json.loads(gzip.decompress(path.read_bytes()))
def table(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();r,o=a.raw,a.out;o.mkdir(parents=True,exist_ok=True)
 observed=r/'groups-observed-final';cost=r/'groups-cost-final'
 _,metrics=collect(observed,o/'live')
 diffs=[];processes=[];overlap=[];objects=[]
 for run in [observed,cost]:
  plan=packed(run/'plan.json.gz');check_plan(plan,run)
  diffs.extend(dict(run=run.name,**v)for v in packed(run/'differential.json.gz'))
  for arm in ['native','compiled']:
   for phase in ['compiled','after-refusal','native','restored']:
    pair=[]
    for group in range(2):
     rows=table(run/arm/f'groups-{group}-{phase}-process.csv.gz');assert len(rows)==1
     row=rows[0];assert int(row['checks'])==11 and int(row['errors'])==0 and row['pid']==row['pgrp'];pair.append(row)
     processes.append(dict(run=run.name,arm=arm,phase=phase,**row))
    assert pair[0]['pid']!=pair[1]['pid'] and pair[0]['pgrp']!=pair[1]['pgrp']
    ns=min(int(v['end_ns'])for v in pair)-max(int(v['begin_ns'])for v in pair)
    assert ns>0,(run,arm,phase,ns)
    overlap.append(dict(run=run.name,arm=arm,phase=phase,overlap_ns=ns))
 for session in range(2):objects.extend(dict(session=session,**v)for v in table(observed/'compiled'/f'session-{session}/object-identities.csv.gz'))
 assert len(objects)==18
 for tag,number in [('1',1),('2',6),('3',1)]:
  rows=[v for v in objects if v['tag']==tag];assert len(rows)==6 and len({v['address']for v in rows})==number and all(int(v['address'])for v in rows)
 assert {v['pid']for v in objects}=={v['pid']for v in processes if v['run']==observed.name and v['arm']=='compiled'and v['phase']!='native'}
 samples=[];distributions=[]
 plan=packed(cost/'plan.json.gz');assert 'observer.o'not in plan['files']and 'sample.json'not in plan['files'];assert not any(v.get('env')for v in plan['sessions'])
 for arm in ['native','compiled']:
  for group in range(2):
   for phase in ['compiled','after-refusal','native','restored']:
    rows=table(cost/arm/f'groups-{group}-{phase}-times.csv.gz');assert len(rows)==512 and all(v['correct']=='1'for v in rows)
    assert [int(v['sample'])for v in rows]==list(range(512))
    samples.extend(dict(arm=arm,group=group,phase=phase,**v)for v in rows)
    values=sorted(int(v['ns'])for v in rows)
    distributions.append(dict(arm=arm,group=group,phase=phase,samples=len(values),median_ns=statistics.median(values),p95_ns=values[math.ceil(.95*len(values))-1],p99_ns=values[math.ceil(.99*len(values))-1],max_ns=max(values)))
 sources=[];identities=[]
 for name in ['original-resolved-user8','pairs-fault-user8','incompatible-user8']:
  row=packed(r/name/'verified.json.gz')[0];verdict=row['verdict'];fields=Path(row['fields']);writes=fields.read_text().strip().splitlines()
  # The first TSV row is its header; no good version requests native writes.
  sources.append(dict(version=name,compiled=row['ready'],admitted=verdict.get('rc')==0,rc=verdict.get('rc'),instructions=verdict.get('load_instructions'),field_records=max(0,len(writes)-1),source_sha256=row['source_sha256'],reason=packed(r/name/'prepared.json.gz')[0].get('reason','')))
  for kind,path in [('source',Path(row['source_c'])),('load-object',Path(row['object'])),('fields',fields)]:
   identities.append(dict(version=name,kind=kind,path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
  for member in packed(r/name/'prepared.json.gz'):
   for kind in ['object','fields']:
    if kind in member:
     path=Path(member[kind]);identities.append(dict(version=name,kind='entry-'+kind,path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
 assert sources[0]['admitted']and sources[1]['admitted']and not sources[2]['admitted']
 assert sources[0]['field_records']==sources[1]['field_records']==0 and sources[2]['field_records']==1
 assert 'destination is not writable'in sources[2]['reason']
 for kind,path in plan['files'].items():
  q=Path(path);identities.append(dict(version='both-final-runs',kind=kind,path=str(q),sha256=hashlib.sha256(q.read_bytes()).hexdigest()))
 for kind,path in [('image',Path(plan['image'])),('native-set',r/'native-set.def')]:identities.append(dict(version='both-final-runs',kind=kind,path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
 failures=[]
 for run in ['groups-odd-before']:
  for arm in ['native','compiled']:
   for path in sorted((r/run/arm).glob('g*-*.csv.gz')):
    content=gzip.decompress(path.read_bytes()).decode().splitlines()
    for line in content:
     if line.startswith(('odd-fault-prefix','concurrent-queries')):
      check,value=line.split(',');failures.append(dict(run=run,arm=arm,file=path.name,check=check,passed=value))
 assert any(v['arm']=='compiled'and v['check']=='odd-fault-prefix-values'and v['passed']=='0'for v in failures)
 for name,rows in [('differentials',diffs),('processes',processes),('overlap',overlap),('objects',objects),('cost-samples',samples),('cost-distributions',distributions),('source-admission',sources),('identities',identities),('odd-prefix-before',failures)]:write(o/(name+'.csv'),rows)
 write(o/'summary.csv',[dict(metric=k,value=v)for k,v in dict(**metrics,final_native_compiled_pairs=2,output_differentials=len(diffs),differential_failures=0,worker_checks=sum(int(v['checks'])for v in processes),overlapping_windows=len(overlap),shared_group_info_objects=1,per_call_samples=len(samples),host_controls=27,new_linked_names=0).items()])
 assert all(v.stat().st_size<=1000000 for v in o.rglob('*.csv'))
 print(json.dumps(metrics))
if __name__=='__main__':main()

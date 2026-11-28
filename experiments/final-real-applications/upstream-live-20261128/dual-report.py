"""Read the original scoped PostgreSQL logs; never launch a guest or workload."""
import argparse,bisect,csv,gzip,json,math,tarfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);run=a.source/'run'
def read(name,json_value=False):
 path=run/(name+'.gz')
 if not path.exists():return None
 value=gzip.open(path,'rt',errors='replace').read()
 return json.loads(value)if json_value else value.strip()
def save(name,value):(a.out/name).write_text(json.dumps(value,indent=2)+'\n')
def csvout(name,rows):
 if not rows:return
 keys=list(dict.fromkeys(k for r in rows for k in r))
 with(a.out/name).open('w')as f:
  w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
markers=read('duo-markers.txt')or'';bounds={};switches={}
for line in markers.splitlines():
 fields=line.split()
 if len(fields)!=6:continue
 kind,event,index,variant,mono,real=fields;item=dict(variant=variant,monotonic_ns=int(mono),realtime_ns=int(real))
 if kind=='CS2_SEGMENT':bounds.setdefault(int(index),{})[event]=item
 elif kind=='CS2_SWITCH':switches[(event,int(index))]=item
brackets=[]
for (event,index),begin in switches.items():
 if not event.endswith('_begin'):continue
 end=switches.get((event[:-6]+'_end',index))
 if end:brackets.append(dict(transition=event[:-6],index=index,begin_ns=begin['realtime_ns'],end_ns=end['realtime_ns'],guest_bracket_ms=(end['monotonic_ns']-begin['monotonic_ns'])/1e6))
def population(name):
 clients={};errors=[]
 for path in run.glob('duo-'+name+'-pgbench.*.gz'):
  suffix=path.name[len('duo-'+name+'-pgbench.'):-3]
  if not all(x.isdecimal()for x in suffix.split('.')):continue
  with gzip.open(path,'rt')as f:
   for lineno,line in enumerate(f,1):
    fields=line.split()
    try:
     client=int(fields[0]);end=int(fields[4])*10**9+int(fields[5])*1000;latency=round(float(fields[2])*1000)
    except(ValueError,IndexError):errors.append(dict(file=path.name,line=lineno,text=line.strip()));continue
    clients.setdefault(client,[]).append((end-latency,end))
 for samples in clients.values():samples.sort(key=lambda x:x[1])
 rows=[];gaps=[]
 for index,interval in sorted(bounds.items()):
  if not all(k in interval for k in ('begin','end')):continue
  b,e=interval['begin']['realtime_ns'],interval['end']['realtime_ns'];latencies=sorted((end-start)/1e6 for samples in clients.values()for start,end in samples if b<=end<e)
  rows.append(dict(instance=name,segment=index,selection=interval['begin']['variant']if name=='a'else'image',seconds=(e-b)/1e9,transactions=len(latencies),tps=len(latencies)/((e-b)/1e9),p99_ms=latencies[math.ceil(.99*len(latencies))-1]if latencies else None))
 for client,samples in clients.items():
  completions=[end for start,end in samples]
  for bracket in brackets:
   b,e=bracket['begin_ns'],bracket['end_ns'];lo=max(0,bisect.bisect_left(completions,b)-1);hi=min(len(samples),bisect.bisect_right(completions,e)+1)
   gs=[samples[i][1]-samples[i-1][1]for i in range(max(1,lo),hi)if samples[i-1][1]<=e and samples[i][1]>=b]
   ls=[end-start for start,end in samples[lo:hi]if start<=e and end>=b]
   gaps.append(dict(instance=name,client=client,**bracket,max_response_gap_ms=max(gs)/1e6 if gs else None,max_inflight_ms=max(ls)/1e6 if ls else None))
 return rows,gaps,dict(instance=name,transactions=sum(map(len,clients.values())),clients=len(clients),parse_errors=errors)
with ThreadPoolExecutor(max_workers=2)as pool:pop=list(pool.map(population,('a','b')))
rows=[r for result in pop for r in result[0]];gaps=[r for result in pop for r in result[1]]
csvout('segments.csv',rows);csvout('client-switch-gaps.csv',gaps)
controller=read('segment-controller.json',True)or{};result=read('dual-pg-result.json',True)or{};publication=read('publication.json',True)or{}
# Full function-level receipt is preserved in the raw archive, not duplicated in a readable summary.
publication={k:v for k,v in publication.items()if k in ('returncode','loaded_programs','publication_attempted','linked_entries','restored_entries','linked_operations','restored_operations','publication_error','restoration_error','pipeline_bugs','function_counts')}
statuses={name:read(name)for name in ('controller.rc','a-pg-check.rc','b-pg-check.rc','a-pg-stop.rc','b-pg-stop.rc','complete')}
summary=dict(observation='two simultaneous PostgreSQL server process groups; three B/U/B windows, no five-pair decision',segments=rows,transaction_populations=[x[2]for x in pop],statuses=statuses,processes=result,controller=controller,publication=publication,retained_version=read('retained-version.json',True),dependency=read('map-create-publication.json',True),switch_brackets=brackets,limits='The selection rule targets A cgroup, while B remains on image selection. Shared superblock state and background workers are not isolated. Transaction completion timestamps are guest realtime; response gaps include scheduling and workload effects, not isolated kernel pauses. A missing adjacent completion leaves the corresponding gap unavailable. Code held resident until VM shutdown is not retirement evidence.')
save('summary.json',summary)
# Preserve every original file, partitioning numeric transaction logs by worker.
groups={}
for path in a.source.rglob('*'):
 if not(path.is_file()or path.is_symlink()):continue
 suffix=path.name.rsplit('.',2)
 group='logs-'+suffix[-2]if 'pgbench.'in path.name and len(suffix)>2 and suffix[-2].isdecimal()else'metadata'
 groups.setdefault(group,[]).append(path)
def archive(item):
 group,paths=item;target=a.out/(group+'.raw.tar.gz')
 with tarfile.open(target,'w:gz',compresslevel=1)as f:
  for path in sorted(paths):f.add(path,arcname=str(path.relative_to(a.source)),recursive=False)
 return dict(file=target.name,bytes=target.stat().st_size,files=len(paths))
with ThreadPoolExecutor(max_workers=4)as pool:manifest=list(pool.map(archive,groups.items()))
save('raw-manifest.json',manifest)
print(json.dumps(dict(segments=rows,statuses=statuses,selection_scope=controller.get('selection_scope'),clients_alive=result.get('clients_alive_at_end'),errors=result.get('errors'),archive_bytes=sum(x['bytes']for x in manifest))))

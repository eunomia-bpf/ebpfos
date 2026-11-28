"""Read a finished per-file PostgreSQL cohort and preserve its observations."""
import argparse,csv,gzip,json,re,statistics,tarfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tree',type=Path,required=True);p.add_argument('--cohort',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
raw=a.tree/'raw'/('mballoc-r4-pg-cohort-'+a.cohort)
def text(path):
 if path.exists():return path.read_text(errors='replace')
 q=Path(str(path)+'.gz')
 return gzip.open(q,'rt',errors='replace').read()if q.exists()else None
def js(path):
 value=text(path);return json.loads(value)if value is not None else{}
def match(pattern,value):
 m=re.search(pattern,value or'');return float(m[1])if m else None
def csvout(name,rows):
 if not rows:return
 with(a.out/name).open('w')as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
status={}
for line in(text(raw/'status.txt')or'').splitlines():
 m=re.fullmatch(r'pair-(\d+)-(original|r4) (runner|measure) (\d+)',line)
 if m:status[(m[1],m[2],m[3])]=int(m[4])
keep=('returncode','loaded_programs','publication_attempted','linked_entries','restored_entries','linked_operations','restored_operations','publication_error','restoration_error','pipeline_bugs')
def arm(item):
 pair,version=item;source=a.tree/'raw/usecase-applications'/('mballoc-r4-pg-'+a.cohort+'-pair-'+pair+'-'+version);guest=source/'run';scan=text(guest/'database-scan.txt');database=text(guest/'database.txt');receipt=js(guest/'publication.json');metrics=js(source/'switch-metrics.json').get('metrics',{});context=js(source/'contention.json');observations=js(source/'switch-observations.json')
 phases={q.name[:-len('.integrity-rc.gz')]:gzip.open(q,'rt').read().strip()for q in guest.glob('*.integrity-rc.gz')}
 codes={name:text(guest/name).strip()if text(guest/name)is not None else None for name in ('launch.rc','database-scan.rc','database-integrity.rc',*[app+'.'+kind+'-rc'for app in ('nginx','redis','database')for kind in ('worker','client')])}
 row=dict(pair=pair,arm=version,runner_rc=status.get((pair,version,'runner')),measure_rc=status.get((pair,version,'measure')),disk_unmount_rc=text(guest/'service-data-unmount.rc'),scan_ms=match(r'Execution Time: ([\d.]+) ms',scan),heap_bytes=match(r'\n\s*(\d+)\s*\|',scan),memtotal_kib=match(r'MemTotal:\s+(\d+)',text(guest/'database-scan-meminfo.txt')),tps=match(r'\ntps = ([\d.]+)',database and '\n'+database),pg_failures=match(r'number of failed transactions:\s+(\d+)',database),host_load1_max=context.get('host_load1_max'),host_runqueue_wait_ms=context.get('host_vcpu_runqueue_wait_ms'),returncodes=json.dumps(codes),phase_integrity_codes=json.dumps(phases),publication=json.dumps({k:receipt.get(k)for k in keep})if receipt else None,active_clients=json.dumps(observations.get('active_clients')))
 for name,value in metrics.items():row[name]=value.get('value')
 successful=row['runner_rc']==0 and all(v=='0'for v in codes.values())and bool(phases)and all(v=='0'for v in phases.values())
 if version=='r4':successful=successful and bool(receipt)and receipt.get('returncode')==0 and receipt.get('publication_error')==0 and receipt.get('restoration_error')==0 and receipt.get('linked_entries')==receipt.get('restored_entries')
 row['original_outcomes_passed']=successful
 extent_dir=raw/('pair-'+pair+'-'+version+'-extents');extents=[]
 if(extent_dir/'extents.csv').exists():
  for r in csv.DictReader((extent_dir/'extents.csv').open()):extents.append(dict(pair=pair,arm=version,**r))
 return row,extents,source,extent_dir
items=[(f'{i:02d}',v)for i in range(5)for v in ('original','r4')]
with ThreadPoolExecutor(max_workers=4)as pool:results=list(pool.map(arm,items))
rows=[r[0]for r in results];csvout('arms.csv',rows);csvout('per-file-extents.csv',[x for r in results for x in r[1]])
pairs=[]
for i in range(5):
 b,u=rows[2*i:2*i+2];r=dict(pair=f'{i:02d}')
 for metric,sign in (('scan_ms',-1),('tps',1)):
  r[metric+'_original']=b[metric];r[metric+'_r4']=u[metric];r[metric+'_benefit']=sign*(u[metric]-b[metric])if b[metric]is not None and u[metric]is not None else None
 pairs.append(r)
csvout('pairs.csv',pairs)
outcomes=all(r['original_outcomes_passed']for r in rows);decisions={}
for metric in ('scan_ms','tps'):
 values=[r[metric+'_benefit']for r in pairs if r[metric+'_benefit']is not None];median=statistics.median(values)if len(values)==5 else None
 decisions[metric]=dict(benefits=values,median_benefit=median,decision='INCOMPLETE'if median is None else'KEEP'if median>0 and outcomes else'WITHDRAW')
history=Path(__file__).with_name('pg-cohort-pairs.csv')
summary=dict(decisions=decisions,original_outcomes_passed=outcomes,arms=rows,extent_rows=sum(len(r[1])for r in results),historical_pairs_separate=[r for r in csv.DictReader(history.open())if r['pair']in ('00','01')],historical_not_pooled=True,limits='Five new pairs only; shared-host load and runqueue retained, no significance claim. r4 trusted tier does not establish static verification. Startup database-cgroup and nested global client-window publications are not separately reconstructed by a final single receipt. Historical extents have incomplete directory populations and do not establish a comparable layout gain. New disk_unmount_rc is reported separately, without adding a performance gate. Extents are original read-only debugfs measurements of per-arm disks retained in Workspace, not copied into Git. The coordinator may losslessly gzip closed measured images; raw and gzip storage observations are recorded separately, and both image forms are excluded from archives. If both forms exist, gzip may still be in progress. Gunzip before any later image-dependent operation. Finite-client status flags remain observations; original phase integrity, pg_amcheck and publication outcomes are separate.')
(a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
def archive(item):
 row,extents,source,extent_dir=item;tag=row['pair']+'-'+row['arm'];target=a.out/(tag+'.raw.tar.gz');count=0
 with tarfile.open(target,'w:gz',compresslevel=1)as f:
  for root,prefix in ((source,'run'),(extent_dir,'extents')):
   if not root.exists():continue
   for path in sorted(root.rglob('*')):
    if path.is_file()or path.is_symlink():f.add(path,arcname=prefix+'/'+str(path.relative_to(root)),recursive=False);count+=1
 disk=raw/('pair-'+tag+'.ext4');compressed=Path(str(disk)+'.gz')
 def observed_stat(path):
  try:return path.stat()
  except FileNotFoundError:return None
 stat=observed_stat(disk);packed=observed_stat(compressed)
 return dict(file=target.name,files=count,bytes=target.stat().st_size,disk=str(disk),disk_bytes=stat.st_size if stat else None,disk_allocated_bytes=stat.st_blocks*512 if stat else None,compressed_disk=str(compressed)if packed else None,compressed_disk_bytes=packed.st_size if packed else None,compressed_disk_allocated_bytes=packed.st_blocks*512 if packed else None,disk_storage_observed='raw_and_gzip'if stat and packed else'gzip_only'if packed else'raw_only'if stat else'absent')
with ThreadPoolExecutor(max_workers=4)as pool:manifest=list(pool.map(archive,results))
target=a.out/'cohort-metadata.raw.tar.gz'
with tarfile.open(target,'w:gz',compresslevel=1)as f:
 for path in sorted(raw.iterdir()):
  if path.is_file()and not path.name.endswith(('.ext4','.ext4.gz')):f.add(path,arcname=path.name,recursive=False)
manifest.append(dict(file=target.name,bytes=target.stat().st_size))
(a.out/'raw-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(dict(decisions=decisions,original_outcomes_passed=outcomes,extent_rows=summary['extent_rows'],archives=len(manifest))))

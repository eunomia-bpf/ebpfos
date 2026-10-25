"""Extract successful file operations, task engagement and matched costs."""
from pathlib import Path
import gzip,json,re,statistics,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import report as common,rows,table,table_rows
NAMES=['__x64_sys_'+n for n in ['fallocate','fchown','fdatasync','fsync','ftruncate','sync_file_range']]
PRIMARY_TABLES=['measurement-jobs','measurement-commands','measurement-runs',
 'measurement-phases','measurement-command-costs','measurement-task-engagement',
 'measurement-peers','windows','contexts','per-subprogram','loads','bindings',
 'window-summary','window-contrasts','peer-overlap','call-counts','engagement','summary']

def report(raw,out):
 out.mkdir(parents=True,exist_ok=True);result=common(raw,out);assert result['boots']==4
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:plan=json.loads(z.read('build/plan.json'))
 clock=plan.get('clock','CLOCK_MONOTONIC_RAW')
 windows=[];contexts=[];programs=[];loads=[];bindings=[]
 for boot in sorted((raw/'kvm').iterdir()):
  if not boot.is_dir():continue
  launch=json.loads(gzip.decompress((raw/'kvm'/(boot.name+'-command.json.gz')).read_bytes()));argv=launch['argv']
  contexts.append(dict(arm=boot.name,image_sha256=launch['image_sha256'],CPUs=argv[argv.index('-smp')+1],memory_MiB=argv[argv.index('-m')+1],clock=clock))
  for job in rows(boot/'measurement-jobs.csv.gz'):
   for role in ['selected','native-peer']:
    prefix='job-'+job['job']+('-peer'if role=='native-peer'else'')
    sample=rows(boot/(prefix+'-file-success.csv.gz'));assert len(sample)==1;sample=sample[0]
    pid=job['pid']if role=='selected'else rows(boot/(prefix+'-receipt.csv.gz'))[0]['pid']
    assert sample['pid']==pid and sample['workload']==job['workload']
    assert sample['clock']==clock and sample['errors']=='0'and sample['filesystem']=='tmpfs'
    assert int(sample['end_ns'])-int(sample['begin_ns'])==int(sample['elapsed_ns'])>0
    record=sample['workload']=='records'
    assert sample['controls']=='12'and int(sample['records_checked'])==(64 if record else 0)
    assert int(sample['bytes_checked'])==(262144 if record else 0)
    assert int(sample['timed_calls'])==(384 if record else 8192)and int(sample['setup_truncate'])==int(record)
    elapsed=int(job['elapsed_ns'])if role=='selected'else int(rows(boot/(prefix+'-receipt.csv.gz'))[0]['elapsed_ns'])
    windows.append(dict(arm=boot.name,job=job['job'],round=job['round'],phase=job['phase'],variant=job['variant'],linked=job['linked']if role=='selected'else'0',warmup=job['warmup'],role=role,subprocess_ns=elapsed,**sample))
  if boot.name not in ['counted','priced']:continue
  for path in sorted((boot/'server').glob('candidate*.verifier.gz')):
   text=gzip.decompress(path.read_bytes()).decode();assert 'limit 1000000'in text
   named={name:n for n,name in re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype",text)}
   exports=rows(path.with_name(path.name.replace('.verifier.gz','.exports.csv.gz')))
   programs.extend(dict(arm=boot.name,file=path.name,function=r['function'],subprogram=named.get(r['function'],''),own_body_admitted=int(r['function']in named),whole_object_loaded=1,scope='actual named universal global-subprogram log; checked native imports retained, not all-eBPF closure')for r in exports)
  for path in sorted((boot/'server').glob('candidate*.load-attempts.csv.gz')):
   for row in rows(path):assert row['load_rc']=='0';loads.append(dict(arm=boot.name,file=path.name,**row))
  for i,line in enumerate(gzip.decompress((boot/'command-replies.jsonl.gz').read_bytes()).decode().splitlines()):
   reply=json.loads(line);bindings.extend(dict(arm=boot.name,command=i,operation=reply['op'],**r)for r in reply['bindings'])
 engagement=table_rows(out,'measurement-task-engagement');actual={n:0 for n in NAMES};expected={n:0 for n in NAMES}
 active=[r for r in engagement if r['arm']=='counted'and r['linked']=='1']
 assert len(active)==plan['rounds']*(plan['samples']+plan['warmups'])*len(plan['workloads'])*len(NAMES)
 for r in active:
  n=r['function'];want=2
  if r['workload']=='records':want+=64+int(n=='__x64_sys_ftruncate')
  elif n=='__x64_sys_fsync':want+=8192
  assert int(r['compiled_entries'])==want,(r,want)
  actual[n]+=int(r['compiled_entries']);expected[n]+=want
 assert all(r['peer_compiled_entries']=='0'and(r['linked']=='1'or r['compiled_entries']=='0')for r in engagement if r['arm']=='counted')
 aggregate=rows(raw/'kvm/counted/server/call-counts.csv.gz')
 assert sum(actual.values())==sum(int(r['calls'])for r in aggregate)
 contrasts=[];groups=[]
 for arm in sorted({r['arm']for r in windows}):
  for role in ['selected','native-peer']:
   for workload in ['records','fsync']:
    population=[r for r in windows if r['arm']==arm and r['role']==role and r['workload']==workload and r['warmup']=='0']
    for field in ['elapsed_ns','subprocess_ns']:
     for phase in range(3):
      pop=[int(r[field])for r in population if int(r['phase'])==phase]
      groups.append(dict(arm=arm,role=role,workload=workload,window=field,phase=phase,samples=len(pop),median_ns=statistics.median(pop),min_ns=min(pop),max_ns=max(pop),scope='tmpfs writes/metadata/sync loop or fsync syscall window; full subprocess includes controls/mount/readback'))
     ratios=[]
     for rnd in range(plan['rounds']):
      pop=[r for r in population if int(r['round'])==rnd];before=[int(r[field])for r in pop if r['phase']=='0'];middle=[int(r[field])for r in pop if r['phase']=='1'];after=[int(r[field])for r in pop if r['phase']=='2']
      ratios.extend(c/min(a,z)for a,c,z in zip(before,middle,after))
     contrasts.append(dict(arm=arm,role=role,workload=workload,window=field,paired_samples=len(ratios),middle_vs_faster_native=statistics.median(ratios),min_ratio=min(ratios),max_ratio=max(ratios),scope='same argv/round/sample; peer and native-only arms are sham controls; not binding-only cost'))
 pairs={}
 for row in windows:pairs.setdefault((row['arm'],row['job']),{})[row['role']]=row
 overlap=[]
 for (arm,job),pair in pairs.items():
  a,b=pair['selected'],pair['native-peer']
  overlap.append(dict(arm=arm,job=job,workload=a['workload'],linked=a['linked'],warmup=a['warmup'],selected_pid=a['pid'],peer_pid=b['pid'],inner_overlap_ns=max(0,min(int(a['end_ns']),int(b['end_ns']))-max(int(a['begin_ns']),int(b['begin_ns']))),clock=clock,scope='actual inner intervals; sibling launch alone does not guarantee overlap'))
 for stem,data in [('windows',windows),('contexts',contexts),('per-subprogram',programs),('loads',loads),('bindings',bindings),('window-summary',groups),('window-contrasts',contrasts),('peer-overlap',overlap),('call-counts',aggregate),('engagement',[dict(function=n,actual_compiled_entries=actual[n],expected_compiled_entries=expected[n],matches=1)for n in NAMES])]:table(out,stem,data)
 result.update(total_workload_jobs=len(windows),functional_controls=sum(int(r['controls'])for r in windows),bytes_checked=sum(int(r['bytes_checked'])for r in windows),records_checked=sum(int(r['records_checked'])for r in windows),counted_compiled_calls=sum(actual.values()),peer_compiled_calls=0,new_linked_names=0,new_witnessed_names=0)
 table(out,'summary',[result]);return result

if __name__=='__main__':print(json.dumps(report(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve()if len(sys.argv)>2 else HERE)))

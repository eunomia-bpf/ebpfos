"""Read real task-selected SQLite/mmap work and unselected co-running peers."""
from pathlib import Path
import csv,gzip,hashlib,json,re,statistics,sys,zipfile
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R))
from runtime.measure.measurement import report as common,rows,table
H=Path(__file__).resolve().parent;TARGET='__x64_sys_mmap'
def report(raw,out):
 result=common(raw,out);assert result['boots']==4
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:plan=json.loads(z.read('build/plan.json'))
 work=[];checks=[];contexts=[];subprograms=[];loads=[];journals=[];bindings=[];roots=[]
 for b in sorted((raw/'kvm').iterdir()):
  if not b.is_dir():continue
  command=json.loads(gzip.decompress((raw/'kvm'/(b.name+'-command.json.gz')).read_bytes()));argv=command['argv']
  contexts.append(dict(arm=b.name,image_sha256=command['image_sha256'],vcpus=argv[argv.index('-smp')+1],memory_MiB=argv[argv.index('-m')+1],clock='CLOCK_MONOTONIC_RAW',scope='same retained L1 image/configuration/limits; actual caller-task selection'))
  for job in rows(b/'measurement-jobs.csv.gz'):
   for role in ['selected','native-peer']:
    prefix='job-'+job['job']+('-peer'if role=='native-peer'else'');c=rows(b/(prefix+'-workload.csv.gz'));assert len(c)==1;c=c[0]
    assert c['workload']==job['workload']and c['errors']=='0'and c['clock']=='CLOCK_MONOTONIC_RAW'
    assert int(c['end_ns'])-int(c['begin_ns'])==int(c['elapsed_ns'])>0
    if role=='selected':assert c['pid']==job['pid']
    else:assert c['pid']==rows(b/(prefix+'-receipt.csv.gz'))[0]['pid']
    assert int(c['units'])==(10000 if c['workload']=='pairs'else 1)
    if c['workload']=='sqlite':assert gzip.decompress((b/(prefix+'.log.gz')).read_bytes())==b'memory-ok\n'
    cc=rows(b/(prefix+'-checks.csv.gz'));assert len(cc)==6 and [int(r['input'])for r in cc]==[0,4096,8192,1,4095,4097]and all(r['passed']=='1'for r in cc)
    tag=dict(arm=b.name,job=job['job'],round=job['round'],phase=job['phase'],variant=job['variant'],linked=job['linked']if role=='selected'else'0',warmup=job['warmup'],role=role)
    work.append(dict(**tag,**c));checks.extend(dict(**tag,**r)for r in cc)
  if b.name not in ['counted','priced']:continue
  for p in sorted((b/'server').glob('candidate*.verifier.gz')):
   text=gzip.decompress(p.read_bytes()).decode();assert 'limit 1000000'in text
   named={f:n for n,f in re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype",text)}
   exported=rows(p.with_name(p.name.replace('.verifier.gz','.exports.csv.gz')));assert any(r['function']==TARGET for r in exported)
   for row in exported:
    subprograms.append(dict(arm=b.name,file=p.name,function=row['function'],number=named.get(row['function'],''),whole_object_loaded=1,own_body_admitted=int(row['function']in named),scope='named universal own-body message only; real helper bodies/native imports retained'))
    if row['function']==TARGET:roots.append(dict(arm=b.name,file=p.name,**row))
  for p in sorted((b/'server').glob('*.load-attempts.csv.gz')):
   for r in rows(p):assert r['load_rc']=='0';loads.append(dict(arm=b.name,file=p.name,**r))
  journals.extend(dict(arm=b.name,**r)for r in rows(b/'server/task-journal.csv.gz'))
  for index,line in enumerate(gzip.decompress((b/'command-replies.jsonl.gz').read_bytes()).decode().splitlines()):
   r=json.loads(line);bindings.extend(dict(arm=b.name,command=index,operation=r['op'],**binding)for binding in r['bindings'])
 engagement=list(csv.DictReader((out/'measurement-task-engagement.csv').open()));counted=[r for r in engagement if r['arm']=='counted'];active=[r for r in counted if r['linked']=='1'];assert len(active)==80
 for r in active:assert int(r['compiled_entries'])>=(10006 if r['workload']=='pairs'else 1)
 assert all(r['compiled_entries']=='0'for r in counted if r['linked']=='0')and all(r['peer_compiled_entries']=='0'for r in counted)
 hit_total=sum(int(r['compiled_entries'])for r in active);aggregate=rows(raw/'kvm/counted/server/call-counts.csv.gz');total=sum(int(r['calls'])for r in aggregate)
 assert total==hit_total # This observed run has no extra controller hit;never assume that for another plan.
 sums=[];contrasts=[]
 for arm in sorted({r['arm']for r in work}):
  for role in ['selected','native-peer']:
   for target in ['sqlite','pairs']:
    for variant in ['native','original','proposal']:
     pop=[r for r in work if r['arm']==arm and r['role']==role and r['workload']==target and r['variant']==variant and int(r['round'])<plan['rounds']and r['warmup']=='0'];v=[int(r['elapsed_ns'])/int(r['units'])for r in pop]
     sums.append(dict(arm=arm,role=role,workload=target,variant=variant,windows=len(v),median_ns=statistics.median(v),min_ns=min(v),max_ns=max(v),scope='complete SQLite job or mmap+munmap pair mean; not isolated binding cost'))
    for variant in ['original','proposal']:
     ratios=[]
     for round in range(plan['rounds']):
      pop=[r for r in work if r['arm']==arm and r['role']==role and r['workload']==target and int(r['round'])==round and r['warmup']=='0'];native=[int(r['elapsed_ns'])for r in pop if r['variant']=='native'];chosen=[int(r['elapsed_ns'])for r in pop if r['variant']==variant]
      ratios.extend(c/min(native[i::plan['samples']])for i,c in enumerate(chosen))
     contrasts.append(dict(arm=arm,role=role,workload=target,variant=variant,windows=len(ratios),paired_ratio_median=statistics.median(ratios),scope='faster same-round native input; peer remains native at every label'))
 costs=[]
 for p in sorted(raw.glob('*-host.json.gz')):
  r=json.loads(gzip.decompress(p.read_bytes()));costs.append(dict(stage=p.name,elapsed_ns=r['elapsed_ns'],clock=r['clock'],scope='complete observed guest launch/export wall'))
 for p in sorted(raw.glob('*.log.gz')):
  try:r=json.loads(gzip.decompress(p.read_bytes()).split(b'\n',1)[0])
  except Exception:continue
  if 'elapsed_ns'in r:costs.append(dict(stage=p.name,elapsed_ns=r['elapsed_ns'],clock=r['clock'],scope='actual command wall,including initial header refusal'))
 for name,data in [('workloads',work),('checks',checks),('contexts',contexts),('per-subprogram',subprograms),('loads',loads),('task-journal',journals),('bindings',bindings),('root-code',roots),('application-summary',sums),('application-contrasts',contrasts),('call-counts',aggregate),('host-costs',costs)]:table(out,name,data)
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:table(out,'inputs',[dict(member=n,bytes=len(z.read(n)),sha256=hashlib.sha256(z.read(n)).hexdigest())for n in z.namelist()if n.startswith('build/')])
 future=[]
 for arm in sorted({r['arm']for r in work}):
  pop=[r for r in work if r['arm']==arm and r['role']=='selected'and int(r['round'])==plan['rounds']]
  future.append(dict(arm=arm,jobs=len(pop),selection=pop[0]['variant'],compiled_jobs=sum(int(r['linked'])for r in pop),scope='actual decision-controlled future work; no same-job counterfactual profit'))
 table(out,'future-execution',future)
 result.update(total_workload_jobs=len(work),SQLite_jobs=sum(r['workload']=='sqlite'for r in work),mmap_pair_windows=sum(r['workload']=='pairs'for r in work),mmap_munmap_pairs=sum(int(r['units'])for r in work if r['workload']=='pairs'),offset_controls=len(checks),counted_compiled_entries=total,selected_compiled_jobs=len(active),unselected_peer_compiled_entries=0,root_instances_loaded=len(roots),root_own_body_admissions=sum(r['function']==TARGET and r['own_body_admitted']for r in subprograms),new_witnessed_names=0)
 table(out,'summary',[dict(metric=k,value=v)for k,v in result.items()]);print(json.dumps(result));return result
if __name__=='__main__':report(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve()if len(sys.argv)>2 else H)

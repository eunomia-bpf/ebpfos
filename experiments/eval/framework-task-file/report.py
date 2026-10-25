"""Extract matched task-selected file jobs, exact engagement and real load logs."""
from pathlib import Path
import gzip, hashlib, json, re, statistics, sys, zipfile
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import report as common, rows, table, table_rows
HERE=Path(__file__).resolve().parent;TARGET='__x64_sys_dup3'

def report(raw,out):
 result=common(raw,out);assert result['boots']==4
 with zipfile.ZipFile(raw/'consumed-inputs.zip') as z:plan=json.loads(z.read('build/plan.json'))
 work=[];checks=[];contexts=[];programs=[];loads=[];journals=[];bindings=[]
 for boot in sorted((raw/'kvm').iterdir()):
  if not boot.is_dir():continue
  launch=json.loads(gzip.decompress((raw/'kvm'/(boot.name+'-command.json.gz')).read_bytes()));argv=launch['argv']
  contexts.append(dict(arm=boot.name,image_sha256=launch['image_sha256'],vcpus=argv[argv.index('-smp')+1],memory_MiB=argv[argv.index('-m')+1],clock='CLOCK_MONOTONIC_RAW',scope='same retained L1 image; inherited limits unchanged; task selection'))
  for job in rows(boot/'measurement-jobs.csv.gz'):
   for role in ['selected','native-peer']:
    prefix='job-'+job['job']+('-peer' if role=='native-peer' else '')
    data=rows(boot/(prefix+'-workload.csv.gz'));assert len(data)==1;data=data[0]
    assert data['workload']==job['workload'] and data['errors']=='0' and data['clock']=='CLOCK_MONOTONIC_RAW'
    assert int(data['end_ns'])-int(data['begin_ns'])==int(data['elapsed_ns'])>0
    pid=job['pid'] if role=='selected' else rows(boot/(prefix+'-receipt.csv.gz'))[0]['pid']
    assert data['pid']==pid
    assert int(data['units'])==(8192 if job['workload']=='pairs' else 1)
    assert int(data['files_checked'])==(16 if job['workload']=='tar' else 0)
    assert int(data['bytes_checked'])==int(data['files_checked'])*4096
    controls=rows(boot/(prefix+'-checks.csv.gz'))
    assert [r['case'] for r in controls]==['flags-zero','cloexec','invalid-flags','same-fd','bad-source','bad-destination']
    assert all(r['passed']=='1' for r in controls)
    tag=dict(arm=boot.name,job=job['job'],round=job['round'],phase=job['phase'],variant=job['variant'],linked=job['linked'] if role=='selected' else '0',warmup=job['warmup'],role=role)
    work.append(dict(**tag,**data));checks.extend(dict(**tag,**r) for r in controls)
  if boot.name not in ['counted','priced']:continue
  for path in sorted((boot/'server').glob('candidate*.verifier.gz')):
   text=gzip.decompress(path.read_bytes()).decode();assert 'limit 1000000' in text
   named={name:number for number,name in re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype",text)}
   exported=rows(path.with_name(path.name.replace('.verifier.gz','.exports.csv.gz')))
   assert any(r['function']==TARGET for r in exported)
   programs.extend(dict(arm=boot.name,file=path.name,function=r['function'],number=named.get(r['function'],''),whole_object_loaded=1,own_body_admitted=int(r['function'] in named),scope='positively named universal subprogram message; real helpers and checked native imports') for r in exported)
  for path in sorted((boot/'server').glob('*.load-attempts.csv.gz')):
   for row in rows(path):assert row['load_rc']=='0';loads.append(dict(arm=boot.name,file=path.name,**row))
  journals.extend(dict(arm=boot.name,**r) for r in rows(boot/'server/task-journal.csv.gz'))
  for index,line in enumerate(gzip.decompress((boot/'command-replies.jsonl.gz').read_bytes()).decode().splitlines()):
   reply=json.loads(line);bindings.extend(dict(arm=boot.name,command=index,operation=reply['op'],**r) for r in reply['bindings'])
 variants=list(dict.fromkeys(p['name'] for p in plan.get('phases',[dict(name='native'),dict(name='compiled')])))
 engagement=table_rows(out,'measurement-task-engagement');active=[r for r in engagement if r['arm']=='counted' and r['linked']=='1']
 assert len(active)==plan['rounds']*(plan['samples']+plan['warmups'])*len(plan['workloads'])*(len(variants)-1)
 for row in active:assert int(row['compiled_entries'])==(8 if row['workload']=='tar' else 8198)
 counted=[r for r in engagement if r['arm']=='counted'];assert all(r['compiled_entries']=='0' for r in counted if r['linked']=='0')
 assert all(r['peer_compiled_entries']=='0' for r in counted)
 aggregate=rows(raw/'kvm/counted/server/call-counts.csv.gz');total=sum(int(r['calls']) for r in aggregate)
 assert total==sum(int(r['compiled_entries']) for r in active)
 groups=[];contrasts=[]
 for arm in sorted({r['arm'] for r in work}):
  for role in ['selected','native-peer']:
   for workload in ['tar','pairs']:
    for variant in variants:
     population=[r for r in work if r['arm']==arm and r['role']==role and r['workload']==workload and r['variant']==variant and int(r['round'])<plan['rounds'] and r['warmup']=='0']
     values=[int(r['elapsed_ns'])/int(r['units']) for r in population]
     groups.append(dict(arm=arm,role=role,workload=workload,variant=variant,windows=len(values),median_ns=statistics.median(values),min_ns=min(values),max_ns=max(values),scope='tar pipe/fork/exec/wait application or steady syscall-window mean; not isolated binding cost'))
    for variant in [v for v in variants if v!='native']:
     ratios=[]
     for round in range(plan['rounds']):
      population=[r for r in work if r['arm']==arm and r['role']==role and r['workload']==workload and int(r['round'])==round and r['warmup']=='0']
      native=[int(r['elapsed_ns']) for r in population if r['variant']=='native'];chosen=[int(r['elapsed_ns']) for r in population if r['variant']==variant]
      ratios.extend(value/min(native[i::plan['samples']]) for i,value in enumerate(chosen))
     contrasts.append(dict(arm=arm,role=role,workload=workload,variant=variant,windows=len(ratios),paired_ratio_median=statistics.median(ratios),scope='same-round faster native neighbor; peer always native'))
 costs=[]
 for path in sorted(raw.glob('*-host.json.gz')):
  r=json.loads(gzip.decompress(path.read_bytes()));costs.append(dict(stage=path.name,elapsed_ns=r['elapsed_ns'],clock=r['clock'],scope='complete host guest-launch/export duration'))
 for path in sorted(raw.glob('*.log.gz')):
  try:r=json.loads(gzip.decompress(path.read_bytes()).split(b'\n',1)[0])
  except (ValueError,UnicodeDecodeError):continue
  if 'elapsed_ns' in r:costs.append(dict(stage=path.name,elapsed_ns=r['elapsed_ns'],clock=r['clock'],scope='actual current preparation command'))
 for name in ['setup','observed-round']:
  r=json.loads(gzip.decompress((raw/(name+'.json.gz')).read_bytes()))
  costs.append(dict(stage=name,elapsed_ns=r['elapsed_ns'],clock=r['clock'],scope=r['scope']+'; overlaps command/guest stages, do not sum again'))
 for name,data in [('workloads',work),('checks',checks),('contexts',contexts),('per-subprogram',programs),('loads',loads),('task-journal',journals),('bindings',bindings),('application-summary',groups),('application-contrasts',contrasts),('call-counts',aggregate),('host-costs',costs)]:table(out,name,data)
 with zipfile.ZipFile(raw/'consumed-inputs.zip') as z:
  table(out,'inputs',[dict(member=n,bytes=len(z.read(n)),sha256=hashlib.sha256(z.read(n)).hexdigest()) for n in z.namelist() if n.startswith('build/')])
 future=[]
 for arm in sorted({r['arm'] for r in work}) if plan.get('evolution') else []:
  population=[r for r in work if r['arm']==arm and r['role']=='selected' and int(r['round'])==plan['rounds']]
  future.append(dict(arm=arm,jobs=len(population),selection=population[0]['variant'],compiled_jobs=sum(int(r['linked']) for r in population),scope='actual future execution under recorded decision; no counterfactual profit'))
 table(out,'future-execution',future)
 result.update(total_workload_jobs=len(work),tar_jobs=sum(r['workload']=='tar' for r in work),steady_windows=sum(r['workload']=='pairs' for r in work),timed_dup3_calls=sum(int(r['units']) for r in work if r['workload']=='pairs'),files_checked=sum(int(r['files_checked']) for r in work),bytes_checked=sum(int(r['bytes_checked']) for r in work),functional_controls=len(checks),counted_compiled_entries=total,selected_compiled_jobs=len(active),native_peer_compiled_entries=0,root_instances_loaded=sum(r['function']==TARGET for r in programs),root_own_body_admissions=sum(r['function']==TARGET and r['own_body_admitted'] for r in programs),new_witnessed_names=0)
 table(out,'summary',[dict(metric=k,value=v) for k,v in result.items()]);print(json.dumps(result));return result

if __name__=='__main__':report(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve() if len(sys.argv)>2 else HERE)

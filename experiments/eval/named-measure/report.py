"""Add actual syscall/client checks to the shared measurement reader."""
from pathlib import Path
import csv,gzip,importlib.util,json,sys,statistics,re
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('measure',ROOT/'experiments/rt-live/function_measure_report.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def report(raw,out):
 result=m.report(raw,out);cases=[];access=[];cleanup=[];calls=[];entries=[];loads=[];subprograms=[];contexts=[]
 for b in sorted((raw/'kvm').iterdir()):
  if not b.is_dir():continue
  command=json.loads(gzip.decompress((raw/'kvm'/(b.name+'-command.json.gz')).read_bytes()));args=command['argv']
  contexts.append(dict(arm=b.name,image_sha256=command['image_sha256'],cpus=args[args.index('-smp')+1],memory_MiB=args[args.index('-m')+1],clock='CLOCK_MONOTONIC_RAW',scope='same retained L1 Linux image; native oracle has no target loaded'))
  for r in m.rows(b/'measurement-jobs.csv.gz'):
   tag=dict(arm=b.name,job=r['job'],round=r['round'],phase=r['phase'],linked=r['linked'],warmup=r['warmup']);prefix=b/('job-'+r['job'])
   if r['workload']=='syscall':
    c=m.rows(Path(str(prefix)+'-calls.csv.gz'))[0];assert c['calls']=='32768'and c['errors']=='0'and c['clock']=='CLOCK_MONOTONIC_RAW';assert int(c['end_ns'])-int(c['begin_ns'])==int(c['elapsed_ns'])>0
    calls.append(dict(**tag,**c,ns_per_syscall=int(c['elapsed_ns'])/32768));continue
   c=m.rows(Path(str(prefix)+'-crypto.csv.gz'))[0];a=m.rows(Path(str(prefix)+'-access.csv.gz'));f=m.rows(Path(str(prefix)+'-cleanup.csv.gz'))[0]
   assert c['mode']=='explicit-unlock'and c['data_ok']=='1'and c['updates']=='4096'and c['warm_updates']=='512'and c['cow_checks']=='2'and c['authentication_refusals']=='1'and c['counter']=='4608'and c['locked_kb']=='0'
   assert len(a)==3 and all(x['passed']=='1'for x in a)
   assert f['data_ok']=='1'and f['allocations_freed']=='1'and f['remaining_user_page_vmas']=='0'and f['final_locked_kb']=='0'and f['unlock_zeroed']=='1'
   cases.append(dict(**tag,**c));access.extend(dict(**tag,**x)for x in a);cleanup.append(dict(**tag,**f))
  if b.name not in ['counted','priced']:continue
  log=gzip.decompress((b/'server/candidate1.verifier.gz').read_bytes()).decode()
  for number,name in re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype",log):
   subprograms.append(dict(arm=b.name,number=number,function=name,own_body_admitted=True,log='server/candidate1.verifier.gz',scope='actual verifier prototype; checked native imports remain satisfied'))
  assert any(r['arm']==b.name and r['function']=='__x64_sys_munmap'for r in subprograms)
  assert 'limit 1000000'in log
  words=m.rows(b/'server/entry-bytes.csv.gz');entries.extend(dict(arm=b.name,**x)for x in words)
  for p in sorted((b/'server').glob('*.load-attempts.csv.gz')):
   for r in m.rows(p):assert r['load_rc']=='0';loads.append(dict(arm=b.name,file=p.name,**r))
 counted=raw/'kvm/counted';counts=m.rows(counted/'call-counts.csv.gz');total=sum(int(r['calls'])for r in counts);assert total>=4*5*32768
 assert all(r['rc']=='0'for r in m.rows(counted/'sample-attachments.csv.gz'))
 assert all(r['recursion_misses']=='0'for r in m.rows(counted/'sample-misses.csv.gz'))
 micro=[]
 for arm in sorted({r['arm']for r in calls}):
  for phase in range(3):
   pop=[r for r in calls if r['arm']==arm and int(r['phase'])==phase and r['warmup']=='0'];v=[r['ns_per_syscall']for r in pop]
   micro.append(dict(arm=arm,phase=phase,linked=int(pop[0]['linked']),windows=len(v),calls_per_window=32768,median_ns=statistics.median(v),min_ns=min(v),max_ns=max(v),scope='invalid-munmap syscall batch; not isolated ordinary helper-call or binding cost'))
 contrasts=[]
 for arm in sorted({r['arm']for r in calls}):
  pop=[[r['ns_per_syscall']for r in calls if r['arm']==arm and int(r['phase'])==phase and r['warmup']=='0']for phase in range(3)]
  ratios=[c/min(a,z)for a,c,z in zip(*pop)]
  contrasts.append(dict(arm=arm,paired_windows=len(ratios),paired_ratio_median=statistics.median(ratios),ratio_of_medians=statistics.median(pop[1])/statistics.median([min(a,z)for a,z in zip(pop[0],pop[2])]),scope='same-input invalid-munmap syscall windows; not ordinary inner-function binding cost'))
 for n,data in [('crypto-cases',cases),('crypto-access',access),('crypto-cleanup',cleanup),('syscall-windows',calls),('syscall-summary',micro),('syscall-contrasts',contrasts),('entry-bytes',entries),('loads',loads),('call-counts',counts),('per-subprogram',subprograms),('contexts',contexts)]:m.table(out,n,data)
 result.update(real_library_jobs=len(cases),syscall_batch_jobs=len(calls),counted_compiled_entries=total,entry_word_checks=len(entries));m.table(out,'summary',[dict(metric=k,value=v)for k,v in result.items()]);print(json.dumps(result));return result
if __name__=='__main__':report(Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else HERE)

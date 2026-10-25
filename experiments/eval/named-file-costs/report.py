"""Read common KVM receipts and matched syscall/application timing windows."""
from pathlib import Path
import gzip,json,re,statistics,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import report as common_report,rows,table
NAMES=['read_null','write_full','write_null']
PRIMARY_TABLES=['measurement-runs','measurement-phases','measurement-jobs',
 'measurement-commands','measurement-contrasts','measurement-command-costs',
 'windows','contexts','per-subprogram','loads','entry-bytes','call-counts',
 'window-summary','window-contrasts','engagement','summary']

def report(raw,out):
 out.mkdir(parents=True,exist_ok=True)
 result=common_report(raw,out)
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:plan=json.loads(z.read('build/plan.json'))
 windows=[];contexts=[];subprograms=[];loads=[];entries=[]
 for boot in sorted((raw/'kvm').iterdir()):
  if not boot.is_dir():continue
  launch=json.loads(gzip.decompress((raw/'kvm'/(boot.name+'-command.json.gz')).read_bytes()));argv=launch['argv']
  contexts.append(dict(arm=boot.name,image_sha256=launch['image_sha256'],CPUs=argv[argv.index('-smp')+1],memory_MiB=argv[argv.index('-m')+1],clock='CLOCK_MONOTONIC_RAW'))
  for job in rows(boot/'measurement-jobs.csv.gz'):
   samples=rows(boot/('job-'+job['job']+'-fileops.csv.gz'));assert len(samples)==1
   sample=samples[0];assert sample['workload']==job['workload']and sample['clock']==job['clock']=='CLOCK_MONOTONIC_RAW'
   assert int(sample['end_ns'])-int(sample['begin_ns'])==int(sample['elapsed_ns'])>0
   assert sample['controls']=='3'
   assert int(sample['calls'])==(2048 if job['workload']=='dd'else 8192)
   assert int(sample['bytes'])==(8388608 if job['workload']=='dd'else 0)
   windows.append(dict(arm=boot.name,job=job['job'],round=job['round'],phase=job['phase'],linked=job['linked'],warmup=job['warmup'],**sample,ns_per_unit=int(sample['elapsed_ns'])/int(sample['calls'])))
  if boot.name not in ['counted','priced']:continue
  for path in sorted((boot/'server').glob('candidate*.verifier.gz')):
   text=gzip.decompress(path.read_bytes()).decode()
   named=re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype",text)
   own=[name for _,name in named if name in NAMES];assert len(own)==1,(path,named)
   subprograms.extend(dict(arm=boot.name,file=path.name,subprogram=n,function=name,own_body_admitted=1,scope='positively named independent global body; actual complete object load checked separately')for n,name in named)
  for path in sorted((boot/'server').glob('candidate*.load-attempts.csv.gz')):
   for row in rows(path):
    assert row['load_rc']=='0';loads.append(dict(arm=boot.name,file=path.name,**row))
  words=rows(boot/'server/entry-bytes.csv.gz');assert words and all(row['matched']=='1'for row in words)
  for row in words:
   if int(row['target']):
    data=int(row['word0']).to_bytes(8,'little');assert data[0]==0xe9
    assert int(row['trace_address'])+5+int.from_bytes(data[1:5],'little',signed=True)==int(row['target'])
   entries.append(dict(arm=boot.name,**row))
  for name in NAMES:assert [r for r in words if r['function']==name][-1]['target']=='0'
 counts=rows(raw/'kvm/counted/server/call-counts.csv.gz')
 active=[r for r in windows if r['arm']=='counted'and r['linked']=='1']
 expected={name:len(active)for name in NAMES}
 for row in active:
  expected['write_null'if row['workload']=='dd'else row['workload']]+=int(row['calls'])
 actual={name:sum(int(r['calls'])for r in counts if r['function']==name)for name in NAMES}
 assert actual==expected,(actual,expected)
 assert all(r['rc']=='0'for r in rows(raw/'kvm/counted/server/sample-attachments.csv.gz'))
 assert all(r['recursion_misses']=='0'for r in rows(raw/'kvm/counted/server/sample-misses.csv.gz'))
 groups=[];contrasts=[]
 for arm in sorted({r['arm']for r in windows}):
  for workload in NAMES+['dd']:
   for phase in range(3):
    pop=[r for r in windows if r['arm']==arm and r['workload']==workload and int(r['phase'])==phase and r['warmup']=='0']
    values=[float(r['ns_per_unit'])for r in pop]
    groups.append(dict(arm=arm,workload=workload,phase=phase,linked=pop[0]['linked'],windows=len(pop),median_ns_per_unit=statistics.median(values),min_ns_per_unit=min(values),max_ns_per_unit=max(values),scope='complete syscall window mean'if workload!='dd'else'complete BusyBox dd fork/exec/wait per4096-byte output block'))
   ratios=[]
   for rnd in range(plan['rounds']):
    pop=[r for r in windows if r['arm']==arm and r['workload']==workload and int(r['round'])==rnd and r['warmup']=='0']
    native=[int(r['elapsed_ns'])for r in pop if r['phase']in['0','2']];middle=[int(r['elapsed_ns'])for r in pop if r['phase']=='1']
    ratios.extend(v/min(native[i::plan['samples']])for i,v in enumerate(middle))
   contrasts.append(dict(arm=arm,workload=workload,paired_windows=len(ratios),middle_vs_faster_native=statistics.median(ratios),min_ratio=min(ratios),max_ratio=max(ratios),scope='same round and repeat; native-only middle labels are sham controls'))
 for stem,data in [('windows',windows),('contexts',contexts),('per-subprogram',subprograms),('loads',loads),('entry-bytes',entries),('call-counts',counts),('window-summary',groups),('window-contrasts',contrasts)]:table(out,stem,data)
 table(out,'engagement',[dict(function=n,actual_compiled_entries=actual[n],expected_entries_in_active_jobs=expected[n],matches=1)for n in NAMES])
 result.update(functional_controls=3*len(windows),syscall_windows=sum(r['workload']!='dd'for r in windows),timed_syscalls=sum(int(r['calls'])for r in windows if r['workload']!='dd'),dd_jobs=sum(r['workload']=='dd'for r in windows),dd_bytes=sum(int(r['bytes'])for r in windows),compiled_entries=sum(actual.values()),own_body_admissions=sum(r['function']in NAMES for r in subprograms),new_linked_names=0,new_witnessed_names=0)
 table(out,'summary',[result]);return result

if __name__=='__main__':
 print(json.dumps(report(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve()if len(sys.argv)>2 else HERE)))

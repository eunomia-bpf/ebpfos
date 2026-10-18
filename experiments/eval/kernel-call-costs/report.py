"""Read actual helper calls, caller JITs and named-link KVM receipts."""
from pathlib import Path
import csv,gzip,importlib.util,json,re,statistics,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('measure',ROOT/'experiments/rt-live/function_measure_report.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
TARGET='bpf_get_current_pid_tgid'
def report(raw,out,execution='matched'):
 with tempfile.TemporaryDirectory()as d:
  view=Path(d);(view/'kvm').symlink_to(raw/execution);(view/'consumed-inputs.zip').symlink_to(raw/'consumed-inputs.zip')
  result=m.report(view,out)
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:site=json.loads(z.read('build/catalog.json'))[0]['site']
 address=int(site['entry_address'])%(1<<64)
 calls=[];targets=[];entries=[];loads=[];checks=[];subprograms=[];contexts=[]
 for b in sorted((raw/execution).iterdir()):
  if not b.is_dir():continue
  command=json.loads(gzip.decompress((raw/execution/(b.name+'-command.json.gz')).read_bytes()));argv=command['argv']
  contexts.append(dict(arm=b.name,image_sha256=command['image_sha256'],cpus=argv[argv.index('-smp')+1],memory_MiB=argv[argv.index('-m')+1],clock='CLOCK_MONOTONIC',scope='same retained L1 Linux image; unchanged verifier budgets'))
  for r in m.rows(b/'measurement-jobs.csv.gz'):
   prefix=b/('job-'+r['job']);tag=dict(arm=b.name,job=r['job'],round=r['round'],phase=r['phase'],linked=r['linked'],warmup=r['warmup'])
   c=m.rows(Path(str(prefix)+'-kernel-calls.csv.gz'))[0]
   assert c['calls']=='8192'and c['backwards']=='0'and c['clock']=='CLOCK_MONOTONIC'
   assert c['first_value']==c['last_value']==c['expected_first']==c['expected_last']
   assert int(c['end_ns'])-int(c['begin_ns'])==int(c['elapsed_ns'])>0
   calls.append(dict(**tag,**c,ns_per_call=int(c['elapsed_ns'])/8192))
   j=m.rows(Path(str(prefix)+'-jit.csv.gz'))[0];data=gzip.decompress(Path(str(prefix)+'-jit.bin.gz').read_bytes());assert len(data)==int(j['bytes'])
   with tempfile.TemporaryDirectory()as d:
    p=Path(d)/'caller.bin';p.write_bytes(data)
    dis=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','--adjust-vma='+j['address'],str(p)],text=True)
   actual=[int(a,16)for a in re.findall(r'\bcall\s+0x([0-9a-f]+)',dis)]
   assert actual.count(address)==2,(b,r,actual)
   targets.append(dict(**tag,jit_address=j['address'],jit_bytes=j['bytes'],direct_target=address,static_calls_to_target=actual.count(address),all_static_calls=len(actual),scope='first iteration plus loop; actual native entry,not an inlined getter'))
   log=gzip.decompress(Path(str(prefix)+'-verifier.log.gz').read_bytes()).decode();assert 'processed 163988 insns (limit 1000000)'in log
   checks.append(dict(**tag,processed=163988,instruction_limit=1000000,functional_pid_match=1))
  if b.name not in ['counted','priced']:continue
  log=gzip.decompress((b/'server/candidate1.verifier.gz').read_bytes()).decode()
  assert 'limit 1000000'in log
  named=re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype",log);assert any(n==TARGET for _,n in named)
  subprograms.extend(dict(arm=b.name,number=n,function=f,own_body_admitted=1,scope='real global body; current-image checked native imports retained')for n,f in named)
  words=m.rows(b/'server/entry-bytes.csv.gz');assert words[-1]['target']=='0'
  native={(r['word0'],r['word1'])for r in words if r['target']=='0'};assert len(native)==1
  for r in words:
   assert r['function']==TARGET and r['matched']=='1'
   if int(r['target']):
    data=int(r['word0']).to_bytes(8,'little');assert data[0]==0xe9
    assert int(r['trace_address'])+5+int.from_bytes(data[1:5],'little',signed=True)==int(r['target'])
   entries.append(dict(arm=b.name,**r))
  for p in sorted((b/'server').glob('*.load-attempts.csv.gz')):
   for r in m.rows(p):assert r['load_rc']=='0';loads.append(dict(arm=b.name,file=p.name,**r))
 counted=raw/execution/'counted';counts=m.rows(counted/'call-counts.csv.gz')
 assert all(r['function']==TARGET and r['version']=='1'for r in counts)
 total=sum(int(r['calls'])for r in counts);assert total==4*5*8192
 assert all(r['rc']=='0'for r in m.rows(counted/'sample-attachments.csv.gz'))
 assert all(r['recursion_misses']=='0'for r in m.rows(counted/'sample-misses.csv.gz'))
 micro=[];contrasts=[]
 for arm in sorted({r['arm']for r in calls}):
  pop=[]
  for phase in range(3):
   rows=[r for r in calls if r['arm']==arm and int(r['phase'])==phase and r['warmup']=='0'];v=[r['ns_per_call']for r in rows];pop.append(v)
   micro.append(dict(arm=arm,phase=phase,linked=int(rows[0]['linked']),windows=len(v),calls_per_window=8192,median_ns=statistics.median(v),min_ns=min(v),max_ns=max(v),scope='ordinary helper-call loop; includes loop and two bracketing clock helpers'))
  ratios=[c/min(a,z)for a,c,z in zip(*pop)]
  contrasts.append(dict(arm=arm,middle_is_compiled=int(arm in ['counted','priced']),paired_windows=len(ratios),paired_ratio_median=statistics.median(ratios),ratio_of_medians=statistics.median(pop[1])/statistics.median([min(a,z)for a,z in zip(pop[0],pop[2])]),scope='matched ordinary kernel-call loops; not isolated binding-only cost'))
 for n,data in [('kernel-windows',calls),('kernel-summary',micro),('kernel-contrasts',contrasts),('caller-targets',targets),('driver-verdicts',checks),('entry-bytes',entries),('loads',loads),('call-counts',counts),('per-subprogram',subprograms),('contexts',contexts)]:m.table(out,n,data)
 result.update(kernel_calls=len(calls)*8192,counted_compiled_entries=total,entry_word_checks=len(entries),caller_jits_checked=len(targets),new_linked_names=0)
 m.table(out,'summary',[dict(metric=k,value=v)for k,v in result.items()]);print(json.dumps(result));return result
if __name__=='__main__':report(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve()if len(sys.argv)>2 else HERE)

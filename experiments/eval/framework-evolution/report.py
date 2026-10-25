"""Check real libsodium outputs and named original/proposal entry receipts."""
from pathlib import Path
import csv,gzip,json,re,statistics,sys,zipfile
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import report as common,rows,table
HERE=Path(__file__).resolve().parent
TARGET='is_mergeable_anon_vma'
def report(raw,out):
 result=common(raw,out);assert result['boots']==4
 cases=[];access=[];cleanup=[];entries=[];loads=[];subprograms=[];contexts=[]
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:plan=json.loads(z.read('build/plan.json'))
 for b in sorted((raw/'kvm').iterdir()):
  if not b.is_dir():continue
  cmd=json.loads(gzip.decompress((raw/'kvm'/(b.name+'-command.json.gz')).read_bytes()));argv=cmd['argv']
  contexts.append(dict(arm=b.name,image_sha256=cmd['image_sha256'],vcpus=argv[argv.index('-smp')+1],memory_MiB=argv[argv.index('-m')+1],clock='CLOCK_MONOTONIC_RAW',scope='same retained L1 image; verifier budgets unchanged; global selection'))
  for r in rows(b/'measurement-jobs.csv.gz'):
   tag=dict(arm=b.name,job=r['job'],round=r['round'],phase=r['phase'],variant=r['variant'],linked=r['linked'],warmup=r['warmup'])
   prefix=b/('job-'+r['job']);c=rows(Path(str(prefix)+'-crypto.csv.gz'))[0];a=rows(Path(str(prefix)+'-access.csv.gz'));f=rows(Path(str(prefix)+'-cleanup.csv.gz'))[0]
   assert c['mode']=='explicit-unlock'and c['data_ok']=='1'and c['updates']=='4096'and c['warm_updates']=='512'and c['cow_checks']=='2'and c['authentication_refusals']=='1'and c['counter']=='4608'and c['locked_kb']=='0'
   assert int(c['end_ns'])-int(c['begin_ns'])==int(c['duration_ns'])>0
   assert len(a)==3 and all(x['passed']=='1'for x in a)
   assert f['data_ok']=='1'and f['allocations_freed']=='1'and f['remaining_user_page_vmas']=='0'and f['final_locked_kb']=='0'and f['unlock_zeroed']=='1'
   cases.append(dict(**tag,**c));access.extend(dict(**tag,**x)for x in a);cleanup.append(dict(**tag,**f))
  if b.name not in ['counted','priced']:continue
  for p in sorted((b/'server').glob('candidate*.verifier.gz')):
   log=gzip.decompress(p.read_bytes()).decode();assert 'limit 1000000'in log
   named=dict((f,n)for n,f in re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype",log))
   exported=rows(p.with_name(p.name.replace('.verifier.gz','.exports.csv.gz')));assert any(x['function']==TARGET for x in exported)
   subprograms.extend(dict(arm=b.name,file=p.name,number=named.get(x['function'],''),function=x['function'],whole_object_loaded=1,own_body_admitted=int(x['function']in named),scope='universal own-body verdict only for named safe prototype; other local bodies are load/entry evidence,not independent admission')for x in exported)
  words=rows(b/'server/entry-bytes.csv.gz');assert words[-1]['target']=='0'
  native={(r['word0'],r['word1'])for r in words if r['target']=='0'};assert len(native)==1
  for r in words:
   assert r['function']==TARGET and r['matched']=='1'
   if int(r['target']):
    data=int(r['word0']).to_bytes(8,'little');assert data[0]==0xe9
    assert int(r['trace_address'])+5+int.from_bytes(data[1:5],'little',signed=True)==int(r['target'])
    exports=rows(b/'server'/(Path(r['dump_prefix']).name+'.exports.csv.gz'));assert any(x['function']==TARGET and x['address']==r['target']for x in exports)
   entries.append(dict(arm=b.name,**r))
  for p in sorted((b/'server').glob('*.load-attempts.csv.gz')):
   for r in rows(p):assert r['load_rc']=='0';loads.append(dict(arm=b.name,file=p.name,**r))
 counted=raw/'kvm/counted/server';counts=rows(counted/'call-counts.csv.gz');total=sum(int(r['calls'])for r in counts);assert total>0
 attachments=rows(counted/'sample-attachments.csv.gz');assert len(attachments)==2+plan['rounds']*2 and all(r['rc']=='0'for r in attachments)
 assert all(r['recursion_misses']=='0'for r in rows(counted/'sample-misses.csv.gz'))
 # Inner real-library times accompany complete-subprocess decision windows.
 inner=[];comparisons=[]
 for arm in sorted({r['arm']for r in cases}):
  for variant in ['native','original','proposal']:
   pop=[r for r in cases if r['arm']==arm and r['variant']==variant and int(r['round'])<plan['rounds']and r['warmup']=='0'];v=[int(r['duration_ns'])for r in pop]
   inner.append(dict(arm=arm,variant=variant,jobs=len(v),median_ns=statistics.median(v),min_ns=min(v),max_ns=max(v),scope='4096 secretbox/open pairs plus source mprotect; explicitly unlocked page'))
  ratios=[];copy=[]
  for round in range(plan['rounds']):
   pop=[r for r in cases if r['arm']==arm and int(r['round'])==round and r['warmup']=='0'];data={v:[int(r['duration_ns'])for r in pop if r['variant']==v]for v in ['native','original','proposal']}
   for i,p in enumerate(data['proposal']):
    n=min(data['native'][i::plan['samples']]);ratios.append(p/n);copy.append(data['original'][i]/n)
  comparisons.append(dict(arm=arm,paired_windows=len(ratios),proposal_over_native=statistics.median(ratios),unchanged_over_native=statistics.median(copy),scope='inner application work; pricing arm has no observer; not an isolated function-call cost'))
 for n,data in [('crypto-cases',cases),('crypto-access',access),('crypto-cleanup',cleanup),('entry-bytes',entries),('loads',loads),('per-subprogram',subprograms),('contexts',contexts),('call-counts',counts),('application-summary',inner),('application-contrasts',comparisons)]:table(out,n,data)
 costs=[]
 for p in sorted(raw.glob('*-host.json.gz')):
  row=json.loads(gzip.decompress(p.read_bytes()));costs.append(dict(stage=p.name,elapsed_ns=row['elapsed_ns'],clock=row['clock'],scope='complete host guest launch/export wall; not part of guest price or patch pause'))
 setup=json.loads(gzip.decompress((raw/'setup.json.gz').read_bytes()));costs.append(dict(stage='current_host_preparation',elapsed_ns=setup['elapsed_ns'],clock=setup['clock'],scope=setup['scope']));table(out,'host-costs',costs)
 future=[]
 for p in sorted((raw/'kvm').iterdir()):
  if not p.is_dir():continue
  pop=[r for r in rows(p/'measurement-jobs.csv.gz')if int(r['round'])==plan['rounds']]
  future.append(dict(arm=p.name,jobs=len(pop),linked=sum(int(r['linked'])for r in pop),selection=pop[0]['variant'],total_wall_ns=sum(int(r['elapsed_ns'])for r in pop),scope='actual post-decision work; no same-job counterfactual net-profit claim'))
 table(out,'future-execution',future)
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:
  import hashlib
  table(out,'inputs',[dict(member=n,bytes=len(z.read(n)),sha256=hashlib.sha256(z.read(n)).hexdigest())for n in z.namelist()if n.startswith('build/')])
 result.update(application_jobs=len(cases),secretbox_open_pairs=len(cases)*4096,cow_checks=len(cases)*2,expected_access_faults=len(cases)*3,authentication_refusals=len(cases),allocations_freed=len(cases),root_instances_loaded=sum(r['function']==TARGET for r in subprograms),root_independent_own_body_admissions=sum(r['function']==TARGET and r['own_body_admitted']for r in subprograms),entry_word_checks=len(entries),counted_compiled_entries=total,new_witnessed_names=0)
 table(out,'summary',[dict(metric=k,value=v)for k,v in result.items()]);print(json.dumps(result));return result
if __name__=='__main__':report(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve()if len(sys.argv)>2 else HERE)

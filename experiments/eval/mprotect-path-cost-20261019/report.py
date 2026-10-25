"""Keep ordinary syscall loops, helper execution and application benefit distinct."""
from pathlib import Path
import argparse,gzip,json,statistics,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import report as common_report,rows,table,table_rows

def report(raw,out):
 out.mkdir(parents=True,exist_ok=True);result=common_report(raw,out)
 assert result['boots']==6 and result['jobs']==1800
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:plan=json.loads(z.read('build/plan.json'))
 samples=[];pairs=[];engagement=[];entry=[];loads=[];boots=[]
 labels=['counted','native-before','priced','native-after','priced-2','priced-3']
 for label in labels:
  b=raw/'kvm'/label; jobs=rows(b/'measurement-jobs.csv.gz');counts={};data={}
  command=json.loads(gzip.decompress((raw/'kvm'/(label+'-command.json.gz')).read_bytes()))
  boots.append(dict(boot=label,jobs=len(jobs),image_sha256=command['image_sha256'],cpus=4,memory_MiB=4096))
  if label=='counted':
   assert all(r['rc']=='0'for r in rows(b/'server/sample-attachments.csv.gz'))
   assert all(r['recursion_misses']=='0'for r in rows(b/'server/sample-misses.csv.gz'))
   for r in rows(b/'server/call-counts-pid.csv.gz'):counts[int(r['tgid'])]=counts.get(int(r['tgid']),0)+int(r['calls'])
  for job in jobs:
   c=rows(b/('job-'+job['job']+'-calls.csv.gz'))[0];data[job['job']]=c
   assert c['mode']==job['workload']and c['clock']==job['clock']=='CLOCK_MONOTONIC'
   assert c['pairs']=='4096'and c['syscalls']=='8192'and c['warm_pairs']=='32'
   assert int(job['begin_ns'])<=int(c['begin_ns'])<int(c['end_ns'])<=int(job['end_ns'])
   assert int(c['end_ns'])-int(c['begin_ns'])==int(c['elapsed_ns'])
   assert c['cpu_begin']==c['cpu_end']=='1'
   assert all(c[k]=='1'for k in ['COW_checks','expected_faults','data_ok'])
   assert c['errors']==c['remaining_vmas']==c['final_locked_kb']=='0'
   expected_lock=12 if c['mode']=='locked'else 0
   assert int(c['locked_kb_before'])==int(c['locked_kb_after'])==expected_lock
   expected_vmas=3 if not label.startswith('native')and job['variant']=='proposal'and c['mode']!='noop'else 1
   assert int(c['region_vmas_before'])==int(c['region_vmas_after'])==expected_vmas
   assert int(c['maps_before'])<64 and int(c['maps_after'])<64
   samples.append(dict(boot=label,job=job['job'],round=job['round'],variant=job['variant'],linked=job['linked'],warmup=job['warmup'],**c,ns_per_syscall=int(c['elapsed_ns'])/8192,scope='average oftwo mprotect directions;user-loop/syscall/full Linux path included;not isolated helper/binding'))
   if label=='counted':
    hits=counts.get(int(c['pid']),0)
    if job['linked']=='0':assert hits==0
    elif c['mode']=='noop':assert 0<hits<64
    else:assert hits>=8192
    engagement.append(dict(job=job['job'],variant=job['variant'],mode=c['mode'],linked=job['linked'],calls=hits,scope='actual primary TGID overwhole job;setup/warmup/fault/cleanup outside timed loop'))
  for mode in ['unlocked','locked','noop']:
   for round in range(plan['rounds']):
    pop=[r for r in jobs if r['workload']==mode and r['round']==str(round)and r['warmup']=='0']
    p={v:[r for r in pop if r['variant']==v]for v in ['native','original','proposal']}
    def cost(r):return int(data[r['job']]['elapsed_ns'])/8192
    for i,r in enumerate(p['proposal']):
     n=min(cost(v)for v in p['native'][i::plan['samples']]);o=cost(p['original'][i]);v=cost(r)
     pairs.append(dict(boot=label,mode=mode,round=round,sample=i,native_ns_per_syscall=n,original_ns_per_syscall=o,proposal_ns_per_syscall=v,original_over_native=o/n,original_minus_native_ns=o-n,proposal_over_native=v/n,proposal_over_original=v/o,clock='CLOCK_MONOTONIC',scope='matched same-input ordinary syscall loops;faster native phase;not per-helper price'))
  if label.startswith('native'):continue
  words=rows(b/'server/entry-bytes.csv.gz');assert words and words[-1]['target']=='0'
  assert len({(r['word0'],r['word1'])for r in words if r['target']=='0'})==1
  for r in words:
   assert r['matched']=='1'
   if int(r['target']):
    code=int(r['word0']).to_bytes(8,'little');assert code[0]==0xe9
    assert int(r['trace_address'])+5+int.from_bytes(code[1:5],'little',signed=True)==int(r['target'])
    ex=rows(b/'server'/(Path(r['dump_prefix']).name+'.exports.csv.gz'))
    assert any(v['function']=='is_mergeable_anon_vma'and v['address']==r['target']for v in ex)
   entry.append(dict(boot=label,**r))
  for p in (b/'server').glob('*.load-attempts.csv.gz'):
   for r in rows(p):assert r['load_rc']=='0';loads.append(dict(boot=label,file=p.name,**r))
  assert len(list((b/'server').glob('candidate*.load-attempts.csv.gz')))==2
 summary=[];replication=[]
 for label in labels:
  for mode in ['unlocked','locked','noop']:
   p=[r for r in pairs if r['boot']==label and r['mode']==mode];assert len(p)==16
   summary.append(dict(boot=label,mode=mode,pairs=16,**{key:statistics.median(r[key]for r in p)for key in ['native_ns_per_syscall','original_ns_per_syscall','proposal_ns_per_syscall','original_over_native','original_minus_native_ns','proposal_over_native','proposal_over_original']},scope='per-boot medians ofpaired inner syscall loops;native-only arms are shams'))
 for mode in ['unlocked','locked','noop']:
  p=[r for r in summary if r['boot'].startswith('priced')and r['mode']==mode]
  replication.append(dict(mode=mode,probe_free_boots=3,matched_pairs=48,min_original_over_native=min(r['original_over_native']for r in p),max_original_over_native=max(r['original_over_native']for r in p),min_original_minus_native_ns=min(r['original_minus_native_ns']for r in p),max_original_minus_native_ns=max(r['original_minus_native_ns']for r in p),min_proposal_over_native=min(r['proposal_over_native']for r in p),max_proposal_over_native=max(r['proposal_over_native']for r in p),scope='range ofthree independent per-boot medians;not isolated binding cost'))
 costs=[]
 for label in ['counted','priced','priced-2','priced-3']:
  cc=[r for r in table_rows(out,'measurement-commands')if r['arm']==label]
  warm=[r for r in cc if r['kind']=='resident_entry_select'];assert len(warm)==8
  costs.append(dict(boot=label,warm_requests=8,warm_api_median_ns=statistics.median(int(r['elapsed_ns'])for r in warm),full_client_round_ns=next(r['round_ns']for r in table_rows(out,'measurement-runs')if r['arm']==label),target_loads=2,scope='API includesIPC,journal,readback;not isolated switching pause'))
 for name,data in [('call-samples',samples),('call-pairs',pairs),('call-summary',summary),('replication',replication),('engagement',engagement),('entry-bytes',entry),('loads',loads),('boots',boots),('costs',costs)]:table(out,name,data)
 return dict(**result,timed_syscalls=1800*8192,COW_checks=1800,expected_faults=1800,new_policy_proposals=0)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(report(a.raw,a.out)))

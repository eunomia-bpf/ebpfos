"""Read actual transfer jobs, positive/negative controls and their costs."""
from pathlib import Path
import argparse,gzip,json,statistics,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import report as common_report,rows,table,table_rows

def report(raw,out):
 out.mkdir(parents=True,exist_ok=True)
 result=common_report(raw,out);assert result['boots']==6 and result['jobs']==3600
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:plan=json.loads(z.read('build/plan.json'))
 effects=[];pairs=[];engagement=[];entry=[];loads=[];boots=[]
 labels=['counted','native-before','priced','native-after','priced-2','priced-3']
 for label in labels:
  boot=raw/'kvm'/label;jobs=rows(boot/'measurement-jobs.csv.gz');counts={}
  launch=json.loads(gzip.decompress((raw/'kvm'/(label+'-command.json.gz')).read_bytes()))
  boots.append(dict(boot=label,jobs=len(jobs),image_sha256=launch['image_sha256'],cpus=4,memory_MiB=4096))
  if label=='counted':
   assert all(r['rc']=='0'for r in rows(boot/'server/sample-attachments.csv.gz'))
   assert all(r['recursion_misses']=='0'for r in rows(boot/'server/sample-misses.csv.gz'))
   for r in rows(boot/'server/call-counts-pid.csv.gz'):counts[int(r['tgid'])]=counts.get(int(r['tgid']),0)+int(r['calls'])
  data={}
  for job in jobs:
   c=rows(boot/('job-'+job['job']+'-crypto.csv.gz'))[0]
   a=rows(boot/('job-'+job['job']+'-access.csv.gz'));f=rows(boot/('job-'+job['job']+'-cleanup.csv.gz'))[0]
   algorithm,mode=job['workload'].split('-');updates=4096 if algorithm=='hash'else 256;warm=512 if algorithm=='hash'else 32
   assert c['mode']==('explicit-unlock'if mode=='unlocked'else'default-locked')
   assert int(job['begin_ns'])<=int(c['begin_ns'])<=int(c['end_ns'])<=int(job['end_ns'])
   assert int(c['end_ns'])-int(c['begin_ns'])==int(c['duration_ns'])>0
   assert int(c['updates'])==updates and int(c['warm_updates'])==warm and int(c['counter'])==updates+warm
   assert c['data_ok']=='1'and c['cow_checks']=='2'and c['authentication_refusals']=='1'
   assert int(c['locked_kb'])==(0 if mode=='unlocked'else 4)
   assert len(a)==3 and all(r['passed']=='1'and int(r['signal'])in {7,11}for r in a)
   assert f['data_ok']=='1'and f['allocations_freed']=='1'and f['remaining_user_page_vmas']=='0'and f['final_locked_kb']=='0'
   assert int(f['unlock_zeroed'])==(1 if mode=='unlocked'else -1)
   data[job['job']]=c
   effects.append(dict(boot=label,job=job['job'],workload=job['workload'],variant=job['variant'],linked=job['linked'],**c,access_checks=3,cleanup_pass=1))
   if label=='counted':
    n=counts.get(int(c['pid']),0);assert (n>0)==(job['linked']=='1')
    engagement.append(dict(boot=label,job=job['job'],workload=job['workload'],variant=job['variant'],linked=job['linked'],calls=n,scope='actual primary TGID over job lifetime;not inner timer-window calls'))
  for workload in plan['workloads']:
   for round in range(plan['rounds']):
    selected=[r for r in jobs if r['workload']==workload['name']and r['round']==str(round)and r['warmup']=='0']
    pop={v:[r for r in selected if r['variant']==v]for v in ['native','original','proposal']}
    for bracket,key in [('complete-job','elapsed_ns'),('inner-library','duration_ns')]:
     def duration(r):return int(r[key]if bracket=='complete-job'else data[r['job']][key])
     for i,p in enumerate(pop['proposal']):
      n=min(duration(r)for r in pop['native'][i::plan['samples']]);original=duration(pop['original'][i]);proposal=duration(p)
      pairs.append(dict(boot=label,workload=workload['name'],round=round,sample=i,bracket=bracket,native_ns=n,original_ns=original,proposal_ns=proposal,gain=1-proposal/min(n,original),clock='CLOCK_MONOTONIC'))
  if label.startswith('native'):continue
  words=rows(boot/'server/entry-bytes.csv.gz');assert words and words[-1]['target']=='0'
  assert len({(r['word0'],r['word1'])for r in words if r['target']=='0'})==1
  for word in words:
   assert word['matched']=='1'
   if int(word['target']):
    code=int(word['word0']).to_bytes(8,'little');assert code[0]==0xe9
    assert int(word['trace_address'])+5+int.from_bytes(code[1:5],'little',signed=True)==int(word['target'])
    exports=rows(boot/'server'/(Path(word['dump_prefix']).name+'.exports.csv.gz'))
    assert any(r['function']=='is_mergeable_anon_vma'and r['address']==word['target']for r in exports)
   entry.append(dict(boot=label,**word))
  for p in (boot/'server').glob('*.load-attempts.csv.gz'):
   for r in rows(p):assert r['load_rc']=='0';loads.append(dict(boot=label,file=p.name,**r))
  assert len(list((boot/'server').glob('candidate*.load-attempts.csv.gz')))==2
 summary=[]
 for label in labels:
  for w in plan['workloads']:
   for bracket in ['complete-job','inner-library']:
    pop=[r for r in pairs if r['boot']==label and r['workload']==w['name']and r['bracket']==bracket]
    assert len(pop)==16
    summary.append(dict(boot=label,workload=w['name'],bracket=bracket,samples=len(pop),median_gain=statistics.median(r['gain']for r in pop),wins_at_least_5pct=sum(r['gain']>=.05 for r in pop),reference='faster matched native phase andunchanged body;native arms are shams',new_policy_proposals=0,new_linked_names=0))
 costs=[]
 for label in ['counted','priced','priced-2','priced-3']:
  cc=[r for r in table_rows(out,'measurement-commands')if r['arm']==label]
  warm=[r for r in cc if r['kind']=='resident_entry_select']
  assert len(warm)==8
  costs.append(dict(boot=label,warm_requests=len(warm),warm_api_median_ns=statistics.median(int(r['elapsed_ns'])for r in warm),warm_api_total_ns=sum(int(r['elapsed_ns'])for r in warm),all_api_wall_ns=sum(int(r['elapsed_ns'])for r in cc),full_guest_round_ns=next(r['round_ns']for r in table_rows(out,'measurement-runs')if r['arm']==label),target_loads=2,scope='API includesIPC,journal,readback;round includesclient startup andall600 jobs;neither isbinding-only cost orisolated pause'))
 replication=[]
 for w in plan['workloads']:
  pop=[r for r in summary if r['boot'].startswith('priced')and r['workload']==w['name']and r['bracket']=='complete-job']
  assert len(pop)==3
  replication.append(dict(workload=w['name'],probe_free_boots=3,matched_samples=48,min_boot_median_gain=min(r['median_gain']for r in pop),max_boot_median_gain=max(r['median_gain']for r in pop),wins_at_least_5pct=sum(r['wins_at_least_5pct']for r in pop),scope='three actual loaded placements;per-boot medians,not pooled causal controller effect'))
 for name,data in [('application-effects',effects),('application-pairs',pairs),('application-summary',summary),('engagement',engagement),('entry-bytes',entry),('loads',loads),('boots',boots),('costs',costs),('replication',replication)]:table(out,name,data)
 return dict(**result,measured_operations=sum(int(r['updates'])for r in effects),COW_checks=2*len(effects),expected_faults=3*len(effects),authentication_refusals=len(effects),kept_policy_transfer=True,new_policy_proposals=0)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(report(a.raw,a.out)))

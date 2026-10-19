"""Read actual packaged-application jobs and keep counted pricing separate."""
from pathlib import Path
import argparse,gzip,json,statistics,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.measurement import report as common_report,rows,table,table_rows

def report(raw,out):
 out.mkdir(parents=True,exist_ok=True);result=common_report(raw,out)
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:plan=json.loads(z.read('build/plan.json'))
 deployment=bool(plan.get('evolution'))
 assert result['boots']==(2 if deployment else 6)and result['jobs']==(712 if deployment else 2400)
 effects=[];children=[];pairs=[];engagement=[];entry=[];loads=[];boots=[]
 labels=['counted','priced']if deployment else ['counted','native-before','priced','native-after','priced-2','priced-3']
 for label in labels:
  boot=raw/'kvm'/label;jobs=rows(boot/'measurement-jobs.csv.gz');counts={};data={}
  launch=json.loads(gzip.decompress((raw/'kvm'/(label+'-command.json.gz')).read_bytes()))
  boots.append(dict(boot=label,jobs=len(jobs),image_sha256=launch['image_sha256'],cpus=4,memory_MiB=4096))
  if label=='counted':
   assert all(r['rc']=='0'for r in rows(boot/'server/sample-attachments.csv.gz'))
   assert all(r['recursion_misses']=='0'for r in rows(boot/'server/sample-misses.csv.gz'))
   for r in rows(boot/'server/call-counts-pid.csv.gz'):counts[int(r['tgid'])]=counts.get(int(r['tgid']),0)+int(r['calls'])
  for job in jobs:
   c=rows(boot/('job-'+job['job']+'-application.csv.gz'))[0]
   cc=rows(boot/('job-'+job['job']+'-children.csv.gz'));data[job['job']]=c
   iterations=2 if job['workload'].endswith('large')else 8
   assert c['workload']==job['workload']and c['clock']==job['clock']=='CLOCK_MONOTONIC'
   assert int(c['iterations'])==iterations and int(c['payload_bytes'])==(1048576 if iterations==2 else 64)
   assert c['cpu_before']==c['cpu_after']=='1'
   assert int(job['begin_ns'])<=int(c['begin_ns'])<int(c['end_ns'])<=int(job['end_ns'])
   assert int(c['end_ns'])-int(c['begin_ns'])==int(c['duration_ns'])
   assert int(c['signatures_checked'])==iterations and c['tamper_refusals']==c['cleanup_ok']=='1'
   assert len(cc)==2*iterations+1
   assert [(r['phase'],int(r['iteration']),int(r['rc']))for r in cc]==[('timed',i,0)for i in range(iterations)]+[('readback',i,0)for i in range(iterations)]+[('tampered',0,1)]
   assert len({r['pid']for r in cc})==len(cc)
   effects.append(dict(boot=label,job=job['job'],variant=job['variant'],linked=job['linked'],warmup=job['warmup'],**c))
   for child in cc:children.append(dict(boot=label,job=job['job'],workload=job['workload'],variant=job['variant'],**child))
   if label=='counted':
    timed=[counts.get(int(r['pid']),0)for r in cc if r['phase']=='timed']
    readback=sum(counts.get(int(r['pid']),0)for r in cc if r['phase']=='readback')
    bad=sum(counts.get(int(r['pid']),0)for r in cc if r['phase']=='tampered')
    assert all((n>0)==(job['linked']=='1')for n in timed)
    engagement.append(dict(job=job['job'],workload=job['workload'],variant=job['variant'],linked=job['linked'],timed_children=iterations,timed_child_calls=sum(timed),min_timed_child_calls=min(timed),readback_child_calls=readback,tampered_child_calls=bad,wrapper_calls=counts.get(int(c['pid']),0),scope='TGID lifetime counts ofactual timed minisign children;includesloader/startup/exit,not isolated application-main orhelper timing'))
  for workload in plan['workloads']:
   for round in range(plan['rounds']):
    pop=[r for r in jobs if r['workload']==workload['name']and r['round']==str(round)and r['warmup']=='0']
    variants={v:[r for r in pop if r['variant']==v]for v in ['native','original','proposal']}
    for bracket in ['application-batch','complete-harness-job']:
     def duration(r):return int(data[r['job']]['duration_ns']if bracket=='application-batch'else r['elapsed_ns'])
     for i,p in enumerate(variants['proposal']):
      native=min(duration(r)for r in variants['native'][i::plan['samples']]);original=duration(variants['original'][i]);proposal=duration(p)
      pairs.append(dict(boot=label,workload=workload['name'],round=round,sample=i,bracket=bracket,native_ns=native,original_ns=original,proposal_ns=proposal,original_over_native=original/native,proposal_over_native=proposal/native,gain=1-proposal/min(native,original),clock='CLOCK_MONOTONIC'))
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
 summary=[];replication=[];costs=[]
 for label in labels:
  for w in plan['workloads']:
   for bracket in ['application-batch','complete-harness-job']:
    p=[r for r in pairs if r['boot']==label and r['workload']==w['name']and r['bracket']==bracket];assert len(p)==16
    summary.append(dict(boot=label,workload=w['name'],bracket=bracket,pairs=16,median_gain=statistics.median(r['gain']for r in p),wins_at_least_5pct=sum(r['gain']>=.05 for r in p),original_over_native=statistics.median(r['original_over_native']for r in p),proposal_over_native=statistics.median(r['proposal_over_native']for r in p),native_median_ns=statistics.median(r['native_ns']for r in p),scope='faster corresponding native phase andunchanged compiled body;native-only phase labels are shams'))
 for w in plan['workloads']:
  for bracket in ['application-batch','complete-harness-job']:
   p=[r for r in summary if r['boot'].startswith('priced')and r['workload']==w['name']and r['bracket']==bracket];assert len(p)==(1 if deployment else 3)
   replication.append(dict(workload=w['name'],bracket=bracket,probe_free_boots=len(p),matched_pairs=16*len(p),min_boot_median_gain=min(r['median_gain']for r in p),max_boot_median_gain=max(r['median_gain']for r in p),wins_at_least_5pct=sum(r['wins_at_least_5pct']for r in p),scope='deployment qualification copy'if deployment else'three independent actual loaded copies;no new proposal oragent keep decision'))
 for label in [l for l in labels if not l.startswith('native')]:
  cc=[r for r in table_rows(out,'measurement-commands')if r['arm']==label]
  warm=[r for r in cc if r['kind']=='resident_entry_select'];assert len(warm)==8
  costs.append(dict(boot=label,warm_requests=8,warm_api_median_ns=statistics.median(int(r['elapsed_ns'])for r in warm),all_API_wall_ns=sum(int(r['elapsed_ns'])for r in cc),full_client_round_ns=next(r['round_ns']for r in table_rows(out,'measurement-runs')if r['arm']==label),target_loads=2,scope='API includesIPC,journal,readback;round includesall400 jobs andfunctional readbacks;neither isbinding-only cost orisolated switching pause'))
 for name,data in [('application-effects',effects),('application-children',children),('application-pairs',pairs),('application-summary',summary),('replication',replication),('engagement',engagement),('entry-bytes',entry),('loads',loads),('boots',boots),('costs',costs)]:table(out,name,data)
 return dict(**result,timed_commands=sum(int(r['iterations'])for r in effects),readback_commands=sum(int(r['iterations'])for r in effects),tamper_refusals=len(effects),new_policy_proposals=0)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(report(a.raw,a.out)))

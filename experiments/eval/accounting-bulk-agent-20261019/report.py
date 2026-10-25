"""Read application decisions, version routing and ordinary syscall windows."""
from pathlib import Path
import argparse,gzip,hashlib,json,statistics,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import report as common_report,rows,table,table_rows

def report(raw,out):
 out.mkdir(parents=True,exist_ok=True);result=common_report(raw,out)
 assert result['boots']==6 and result['jobs']==33120
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:plan=json.loads(z.read('build/plan.json'))
 expected=(' '.join(map(str,range(4097)))+'\n').encode();digest=hashlib.sha256(expected).hexdigest()
 functional=[];calls=[];pairs=[];future=[];loads=[];bindings=[];boots=[]
 for label in ['counted','native-before','priced','native-after','priced-2','priced-3']:
  boot=raw/'kvm'/label;jobs=rows(boot/'measurement-jobs.csv.gz');data={}
  command=json.loads(gzip.decompress((raw/'kvm'/(label+'-command.json.gz')).read_bytes()))
  boots.append(dict(boot=label,jobs=len(jobs),image_sha256=command['image_sha256'],cpus=4,memory_MiB=4096))
  for j in jobs:
   if j['workload']=='busybox-id':
    for role,suffix in [('selected','.log.gz'),('native-peer','-peer.log.gz')]:
     value=gzip.decompress((boot/('job-'+j['job']+suffix)).read_bytes())
     assert value==expected,(label,j['job'],role)
     functional.append(dict(boot=label,job=j['job'],round=j['round'],variant=j['variant'],linked=j['linked']if role=='selected'else 0,role=role,groups=4097,bytes=len(value),stdout_sha256=digest,correct=1))
   else:
    assert j['workload']=='ordinary-getgroups'
    for role,suffix in [('selected','-calls.csv.gz'),('native-peer','-peer-calls.csv.gz')]:
     pop=rows(boot/('job-'+j['job']+suffix));assert len(pop)==1;c=pop[0]
     assert c['calls']=='512'and c['groups']=='4097'and c['buffer_alignment']=='64'and c['errors']=='0'and c['clock']=='CLOCK_MONOTONIC'
     assert int(c['end_ns'])-int(c['begin_ns'])==int(c['elapsed_ns'])>0
     if role=='selected':
      assert int(j['begin_ns'])<=int(c['begin_ns'])<int(c['end_ns'])<=int(j['end_ns'])
      data[j['job']]=c
     calls.append(dict(boot=label,job=j['job'],variant=j['variant'],role=role,linked=j['linked']if role=='selected'else 0,ns_per_call=int(c['elapsed_ns'])/512,**c))
  for round in range(plan['rounds']):
   pop={v:[j for j in jobs if j['workload']=='ordinary-getgroups'and j['round']==str(round)and j['variant']==v and j['warmup']=='0']for v in ['native','original','proposal']}
   duration=lambda j:int(data[j['job']]['elapsed_ns'])/512
   for i,p in enumerate(pop['proposal']):
    n=min(duration(j)for j in pop['native'][i::plan['samples']]);o=duration(pop['original'][i]);v=duration(p)
    pairs.append(dict(boot=label,round=round,sample=i,native_ns_per_call=n,original_ns_per_call=o,proposal_ns_per_call=v,original_over_native=o/n,proposal_over_native=v/n,proposal_over_original=v/o,scope='aligned4097-GID ordinary syscall loop;user loop/clock/full path included;not binding-only price'))
  d=next(r for r in table_rows(out,'measurement-decisions')if r['arm']==label)
  f=[j for j in jobs if j['round']==str(plan['rounds'])];assert len(f)==5000 and all(j['workload']=='busybox-id'for j in f)
  assert all(j['variant']==('proposal'if d['keep']=='1'else'native')for j in f)
  hits='not measured'
  if label=='counted':
   ids={j['job']for j in f};e=[r for r in table_rows(out,'measurement-task-engagement')if r['arm']==label and r['job']in ids]
   assert len(e)==5000 and all(r['compiled_entries']==r['peer_compiled_entries']=='0'for r in e);hits=0
  future.append(dict(boot=label,kept=d['keep'],future_jobs=5000,variant=f[0]['variant'],selected_compiled_calls=hits,native_peer_jobs=5000,outputs_checked=10000,scope='actual future applications aftershared controller decision;native/observed arms cannot keep'))
  if label.startswith('native'):continue
  for p in sorted((boot/'server').glob('*.load-attempts.csv.gz')):
   for r in rows(p):assert r['load_rc']=='0';loads.append(dict(boot=label,file=p.name,target_candidate=int(p.name.startswith('candidate')),**r))
  assert len(list((boot/'server').glob('candidate*.load-attempts.csv.gz')))==2
  journal=rows(boot/'server/task-journal.csv.gz');assert all(int(r['result'])>=0 and r['pending']=='0'for r in journal)
  selects=[r for r in journal if r['step']=='select'];assert selects[-1]['exports']=='0'
  replies=[json.loads(line)for line in gzip.decompress((boot/'command-replies.jsonl.gz').read_bytes()).decode().splitlines()]
  for number,reply in enumerate(replies):
   for b in reply['bindings']:bindings.append(dict(boot=label,command=number,**b))
 call_summary=[];application=[];costs=[]
 for label in ['counted','native-before','priced','native-after','priced-2','priced-3']:
  pop=[r for r in pairs if r['boot']==label];assert len(pop)==48
  call_summary.append(dict(boot=label,matched_pairs=48,original_over_native=statistics.median(r['original_over_native']for r in pop),proposal_over_native=statistics.median(r['proposal_over_native']for r in pop),proposal_over_original=statistics.median(r['proposal_over_original']for r in pop),native_ns_per_call=statistics.median(r['native_ns_per_call']for r in pop),scope='probe-free priced arms separated fromcounted/native shams'))
  d=next(r for r in table_rows(out,'measurement-decisions')if r['arm']==label)
  application.append(dict(boot=label,median_gain=d['median_gain'],wins=d['wins'],samples=d['samples'],kept=d['keep'],charged_cost_ns=d['charged_cost_ns'],projected_credit_ns=d['projected_credit_ns'],known_cost_ns=d['known_cost_ns'],qualification_ns=d['predecision_guest_ns'],scope='full BusyBox selected-process wall;faster matched native/unchanged reference;native-only arms are shams'))
  if label.startswith('native'):continue
  cc=[r for r in table_rows(out,'measurement-commands')if r['arm']==label];warm=[r for r in cc if r['kind']=='resident_compose_select'];assert len(warm)==8+int(d['keep'])
  costs.append(dict(boot=label,warm_requests=len(warm),warm_API_median_ns=statistics.median(int(r['elapsed_ns'])for r in warm),full_guest_round_ns=next(r['round_ns']for r in table_rows(out,'measurement-runs')if r['arm']==label),scope='actual task-view compose/select API plusIPC/journal;round includesqualification/future/native peers;not isolated pause/binding price'))
 for name,data in [('functional-outputs',functional),('call-samples',calls),('call-pairs',pairs),('call-summary',call_summary),('application-summary',application),('future',future),('loads',loads),('version-bindings',bindings),('boots',boots),('costs',costs)]:table(out,name,data)
 return dict(**result,BusyBox_outputs_checked=len(functional),ordinary_syscalls=512*len(calls),kernel_source_recompiles=0,new_source_variants=0)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(report(a.raw,a.out)))

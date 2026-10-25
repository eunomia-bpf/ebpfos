"""Extract the complete native control and the actual cold-link refusal."""
from pathlib import Path
import gzip,hashlib,json,re,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import rows,table
HERE=Path(__file__).resolve().parent;TARGET='is_mergeable_anon_vma'

def report(raw,out):
 out.mkdir(parents=True,exist_ok=True)
 assert {p.name for p in(raw/'kvm').iterdir()if p.is_dir()}=={'native-before','counted'}
 native=raw/'kvm/native-before';failed=raw/'kvm/counted'
 assert gzip.decompress((native/'controller.rc.gz').read_bytes()).strip()==b'0'
 assert gzip.decompress((failed/'controller.rc.gz').read_bytes()).strip()==b'4'
 assert not(failed/'measurement-summary.csv.gz').exists()
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:plan=json.loads(z.read('build/plan.json'))
 assert plan['scope']=='task'and plan['native_peer']and plan['evolution']['future_jobs']==5000
 jobs=rows(native/'measurement-jobs.csv.gz');summary=rows(native/'measurement-summary.csv.gz')[0]
 assert summary['errors']=='0'and int(summary['jobs'])==len(jobs)==5260
 cases=[];access=[];cleanup=[]
 for job in jobs:
  assert job['exit_status']=='0'and job['linked']=='0'and job['clock']=='CLOCK_MONOTONIC_RAW'
  assert int(job['end_ns'])-int(job['begin_ns'])==int(job['elapsed_ns'])>0
  for role in ['selected-client-path','native-peer']:
   prefix='job-'+job['job']+('-peer'if role=='native-peer'else'')
   c=rows(native/(prefix+'-crypto.csv.gz'))[0];a=rows(native/(prefix+'-access.csv.gz'));f=rows(native/(prefix+'-cleanup.csv.gz'))[0]
   pid=job['pid']if role=='selected-client-path'else rows(native/(prefix+'-receipt.csv.gz'))[0]['pid']
   assert c['pid']==f['pid']==pid
   assert c['mode']=='explicit-unlock'and c['data_ok']=='1'and c['updates']=='4096'and c['warm_updates']=='512'and c['cow_checks']=='2'and c['authentication_refusals']=='1'and c['counter']=='4608'and c['locked_kb']=='0'
   assert int(c['end_ns'])-int(c['begin_ns'])==int(c['duration_ns'])>0
   assert len(a)==3 and all(r['passed']=='1'for r in a)
   assert f['data_ok']=='1'and f['allocations_freed']=='1'and f['remaining_user_page_vmas']=='0'and f['final_locked_kb']=='0'and f['unlock_zeroed']=='1'
   tag=dict(arm='native-before',job=job['job'],round=job['round'],variant=job['variant'],role=role,warmup=job['warmup'])
   cases.append(dict(**tag,**c));access.extend(dict(**tag,**r)for r in a);cleanup.append(dict(**tag,**f))
 replies=[json.loads(line)for line in gzip.decompress((failed/'command-replies.jsonl.gz').read_bytes()).decode().splitlines()]
 assert len(replies)==1;r=replies[0];assert r['op']=='link'and r['errno']==0 and r['partial']and not r['active']and not r['bindings']and not r['recovery_pending']
 assert len(r['functions'])==1;failure=r['functions'][0]
 assert failure['function']==TARGET and failure['errno']==-2 and failure['stage']=='cold_link'and not failure['applied']and failure['reason']=='missing_native_entry'
 journal=rows(failed/'server/task-journal.csv.gz');assert len(journal)==1 and journal[0]['result']=='-2'and journal[0]['exports']=='0'and journal[0]['pending']=='0'
 loads=[];subprograms=[]
 for p in sorted((failed/'server').glob('candidate*.load-attempts.csv.gz')):
  for row in rows(p):assert row['load_rc']=='0';loads.append(dict(file=p.name,**row))
 assert len(loads)==1
 for p in sorted((failed/'server').glob('candidate*.verifier.gz')):
  text=gzip.decompress(p.read_bytes()).decode();assert 'limit 1000000'in text
  named={f:n for n,f in re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype",text)}
  for row in rows(p.with_name(p.name.replace('.verifier.gz','.exports.csv.gz'))):
   subprograms.append(dict(file=p.name,function=row['function'],subprogram=named.get(row['function'],''),whole_object_loaded=1,own_body_admitted=int(row['function']in named),scope='named universal messages only; object load is not independent root admission'))
 counters=rows(failed/'server/call-counts.csv.gz');assert sum(int(r['calls'])for r in counters)==0
 contexts=[];costs=[]
 for arm in ['native-before','counted']:
  command=json.loads(gzip.decompress((raw/'kvm'/(arm+'-command.json.gz')).read_bytes()));argv=command['argv']
  for clock in ['clock-before','clock-after']:assert gzip.decompress((raw/'kvm'/arm/(clock+'.gz')).read_bytes()).strip()==b'tsc'
  contexts.append(dict(arm=arm,image_sha256=command['image_sha256'],vcpus=argv[argv.index('-smp')+1],memory_MiB=argv[argv.index('-m')+1],clock='CLOCK_MONOTONIC_RAW',result='complete native control'if arm=='native-before'else'cold-link refusal before workload'))
  cost=json.loads(gzip.decompress((raw/(arm+'-host.json.gz')).read_bytes()));costs.append(dict(stage=arm,elapsed_ns=cost['elapsed_ns'],clock=cost['clock'],scope='complete launch/export wall; not a switch pause'))
 refusal=dict(function=TARGET,normalized_cause='task scope: native function is not a syscall-table entry',owner='RT',errno=failure['errno'],stage=failure['stage'],raw_reason=failure['reason'],object_loads=1,task_links=0,priced_jobs=0,closure='unmeasured')
 for name,data in [('measurement-jobs',[dict(arm='native-before',**r)for r in jobs]),('crypto-cases',cases),('crypto-access',access),('crypto-cleanup',cleanup),('refusals',[refusal]),('task-journal',journal),('loads',loads),('per-subprogram',subprograms),('call-counts',counters),('contexts',contexts),('host-costs',costs)]:table(out,name,data)
 with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:table(out,'inputs',[dict(member=n,bytes=len(z.read(n)),sha256=hashlib.sha256(z.read(n)).hexdigest())for n in z.namelist()if n.startswith('build/')])
 result=dict(KVM_starts=2,native_primary_jobs=len(jobs),native_peer_jobs=len(jobs),application_jobs=len(cases),secretbox_open_pairs=len(cases)*4096,cow_checks=len(cases)*2,expected_access_faults=len(cases)*3,authentication_refusals=len(cases),allocations_freed=len(cases),candidate_complete_object_loads=1,independently_named_root_admissions=sum(r['function']==TARGET and r['own_body_admitted']for r in subprograms),task_links=0,compiled_job_hits=0,priced_jobs=0,new_linked_names=0,new_witnessed_names=0,primary_PID_repetitions=len(jobs)-len({r['pid']for r in jobs}))
 table(out,'summary',[dict(metric=k,value=v)for k,v in result.items()]);print(json.dumps(result));return result

if __name__=='__main__':report(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve()if len(sys.argv)>2 else HERE)

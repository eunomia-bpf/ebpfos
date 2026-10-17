#!/usr/bin/env python3
"""Read complete real guests; retain pre-body/binding refusals and price only matched arms."""
from pathlib import Path
import argparse,csv,gzip,io,json,re,statistics
HERE=Path(__file__).resolve().parent
EXPECTED=['pipe-native','pipe-native-final','pipe-forward','memory-native-final','memory-forward','exec-native-final','exec-forward','memory-linked-forward','memory-linked-reverse','memory-linked-counted','pipe-probe','exec-probe','memory-joined-counted','memory-joined-helper-counted']
def text(p):return gzip.decompress(p.read_bytes()).decode()if p.exists()else''
def rows(p):return list(csv.DictReader(io.StringIO(text(p))))if p.exists()else[]
def write(out,name,data):
 assert data,name
 p=out/(name+'.csv')
 with p.open('w')as f:w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert p.stat().st_size<=1000000
def role(label):
 if label=='pipe-native':return 'initial native calibration; excluded'
 if label.endswith('probe'):return 'independent body and task binding diagnostic; excluded'
 if 'counted'in label:return 'instrumented; excluded'
 if label.endswith('native-final'):return 'native pricing'
 if '-linked-'in label:return 'matched treatment pricing'
 return 'failed initial treatment; excluded'
def actual_version(label,group,phase):
 if group or label.endswith('native-final')or label=='pipe-native'or not phase%2:return -1
 version=(phase-1)//2
 return 1-version if label.endswith('reverse')else version
def report(raw,out):
 out.mkdir(parents=True,exist_ok=True);root=raw/'kvm';arms=[];jobs=[];loads=[];probes=[];requests=[];costs=[];decisions=[];observed=[];releases=[];confirmations=[];policy=[]
 for label in EXPECTED:
  p=root/label;rc=int(text(p/'controller.rc.gz'));summary=rows(p/'summary.csv.gz');opened=rows(p/'open.csv.gz');kind=role(label)
  actual_jobs=[]
  for file in sorted(p.glob('jobs-g*.csv.gz')):
   for r in rows(file):
    assert r['result']=='0'and r['output_equal']=='1',(label,r)
    r=dict(arm=label,role=kind,**r);r['actual_version']=actual_version(label,int(r['group']),int(r['phase']));jobs.append(r);actual_jobs.append(r)
  if summary:
   assert rc==0 and summary[0]['errors']=='0'and len(actual_jobs)==90,(label,summary)
   assert text(p/'clock-before.gz').strip()==text(p/'clock-after.gz').strip()=='tsc'
  else:assert not actual_jobs
  arms.append(dict(arm=label,role=kind,controller_rc=rc,application_jobs=len(actual_jobs),complete_application_run=bool(summary),open_result=opened[0]['result']if opened else'',open_ns=opened[0]['elapsed_ns']if opened else'',guest_round_wall_ns=summary[0]['round_wall_ns']if summary else'',clock_before=text(p/'clock-before.gz').strip(),clock_after=text(p/'clock-after.gz').strip()))
  for r in rows(p/'admission.csv.gz'):
   admitted=r['load_rc']=='0';diagnostic=text(p/f"v{r['version']}-f0.verifier.gz")
   cause=''if admitted else'pre-body KOperation image binding'if 'not registered as a KOperation'in diagnostic else'unknown; triage required'
   loads.append(dict(arm=label,version=r['version'],function=r['function'],load_rc=r['load_rc'],root_verdict='admitted: complete global-export load'if admitted else'not checked: pre-body refusal',cause=cause,compiled_id=r['compiled_id'],native_id=r['native_id'],diagnostic=diagnostic.strip()[:500]))
  for r in rows(p/'probe.csv.gz'):
   probes.append(dict(arm=label,**r));admitted=r['load_rc']=='0';diagnostic=text(p/f"v{r['version']}.verifier.gz")
   loads.append(dict(arm=label,version=r['version'],function=r['function'],load_rc=r['load_rc'],root_verdict='admitted: complete global-export load'if admitted else'not checked or rejected; inspect saved stop',cause=''if admitted else'saved verifier stop',compiled_id=r['compiled_id'],native_id=r['native_id'],diagnostic=diagnostic.strip()[:500]))
  for file in sorted(p.glob('requests-g*.csv.gz')):
   for r in rows(file):
    r=dict(arm=label,role=kind,**r);r['actual_selection_api']=label.startswith('memory-linked')or label=='memory-joined-helper-counted';r['actual_selection_api']=r['actual_selection_api']and r['group']=='0';requests.append(r)
  for file in sorted(p.glob('cost-g*-p*-r*.log.gz')):
   group,phase,repeat=map(int,re.search(r'g(\d+)-p(\d+)-r(\d+)',file.name).groups());parts=text(file).strip().split(',');assert len(parts)==4 and parts[0]=='cost'
   units,elapsed=map(int,parts[2:]);assert units==10000 and elapsed>0
   costs.append(dict(arm=label,role=kind,group=group,phase=phase,version=actual_version(label,group,phase),repeat=repeat,target=parts[1],units=units,elapsed_ns=elapsed,ns_per_unit=elapsed/units,unit='mmap plus munmap syscall pair'if parts[1]=='memory'else'F_SETPIPE_SZ syscall'if parts[1]=='pipe'else'PR_SET_DUMPABLE syscall'))
  for r in rows(p/'decision.csv.gz'):decisions.append(dict(arm=label,role=kind,**r))
  for r in rows(p/'confirmation.csv.gz'):
   assert r['result']=='0'and r['output_equal']=='1';confirmations.append(dict(arm=label,**r))
  for r in rows(p/'released.csv.gz'):
   assert r['live']=='0';releases.append(dict(arm=label,**r))
  for r in rows(p/'observed.csv.gz'):observed.append(dict(arm=label,**r))
  for r in rows(p/'policy-inputs.csv.gz'):policy.append(dict(arm=label,**r))
 assert len(arms)==14 and sum(r['controller_rc']!=0 for r in arms)==4
 assert len(jobs)==720 and len(confirmations)==4 and len(releases)==8
 assert len(probes)==4 and all(r['load_rc']=='0'and r['task_publication_rc']=='-2'for r in probes)
 comparisons=[]
 for label in ['memory-linked-forward','memory-linked-reverse']:
  lookup={(int(r['phase']),r['kind'],int(r['repeat'])):r for r in jobs if r['arm']==label and r['group']=='0'}
  proposed=1 if label.endswith('reverse')else 3;original=4-proposed
  for kind in ['memory','pipe','exec']:
   for repeat in range(3):
    n0,n1,base,changed=[int(lookup[phase,kind,repeat]['elapsed_ns'])for phase in [proposed-1,proposed+1,original,proposed]]
    comparisons.append(dict(arm=label,function='__x64_sys_mmap',application=kind,repeat=repeat,native_before_ns=n0,native_after_ns=n1,unchanged_ns=base,revised_ns=changed,revised_over_nearer_native=changed/min(n0,n1),revised_over_unchanged=changed/base,passes_five_percent=changed*100<min(n0,n1,base)*95))
 summaries=[]
 for label in ['memory-native-final','memory-linked-forward','memory-linked-reverse']:
  for kind in ['memory','pipe','exec']:
   for version in [-1,0,1]:
    values=[int(r['elapsed_ns'])for r in jobs if r['arm']==label and r['group']=='0'and r['kind']==kind and r['actual_version']==version]
    if values:summaries.append(dict(arm=label,application=kind,actual_version=version,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
 cost_summary=[]
 for label in ['pipe-native-final','exec-native-final','memory-native-final','memory-linked-forward','memory-linked-reverse']:
  for version in [-1,0,1]:
   values=[r['ns_per_unit']for r in costs if r['arm']==label and r['group']==0 and r['version']==version]
   if values:cost_summary.append(dict(arm=label,actual_version=version,samples=len(values),median_ns_per_unit=statistics.median(values),minimum_ns_per_unit=min(values),maximum_ns_per_unit=max(values),unit=next(r['unit']for r in costs if r['arm']==label)))
 # Join the separate counted guest to the actual child PIDs, never infer a
 # specific application's execution from a cohort-wide count alone.
 p=root/'memory-joined-helper-counted';ledger=list(csv.reader(io.StringIO(text(p/'children.csv.gz'))));by_pid={}
 for file,pid in ledger:
  match=re.search(r'/g(\d+)-p(\d+)-k(\d+)-r(\d+)\.log$',file)
  if match:
   group,phase,kind,repeat=map(int,match.groups());by_pid[pid]=dict(group=group,phase=phase,application=['memory','pipe','exec'][kind],repeat=repeat)
  match=re.search(r'/cost-g(\d+)-p(\d+)-r(\d+)\.log$',file)
  if match:
   group,phase,repeat=map(int,match.groups());by_pid[pid]=dict(group=group,phase=phase,application='cost',repeat=repeat)
 hits={r['pid']:(int(r['slot']),int(r['calls']))for r in observed if r['arm']=='memory-joined-helper-counted'}
 joined=[]
 for pid,info in by_pid.items():
  version=actual_version('memory-joined-helper-counted',info['group'],info['phase']);slot,calls=hits.get(pid,(-1,0))
  if calls:assert version>=0 and slot==version*16,(pid,info,slot)
  joined.append(dict(pid=pid,**info,actual_version=version,observed_slot=slot,compiled_mmap_calls=calls))
 assert len(joined)==120
 for version in [0,1]:
  assert sum(r['compiled_mmap_calls']for r in joined if r['application']=='memory'and r['actual_version']==version)>0
 assert not any(r['compiled_mmap_calls']for r in joined if r['group']==1 or r['actual_version']<0)
 assert policy and sum(int(r['read_errors'])for r in policy)==0
 assert sum(int(r['calls'])for r in policy)==sum(int(r['calls'])for r in observed if r['arm']=='memory-joined-helper-counted')
 tables={'arms':arms,'applications':jobs,'loads':loads,'task-binding-refusals':probes,'requests':requests,'ordinary-call-windows':costs,'decisions':decisions,'confirmations':confirmations,'releases':releases,'execution-counts':observed,'application-entry-counts':joined,'policy-inputs':policy,'comparisons':comparisons,'application-summary':summaries,'ordinary-call-summary':cost_summary}
 for name,data in tables.items():write(out,name,data)
 result=dict(actual_KVM_boots=len(arms),failed_initial_guests=3,failed_input_observer_guests=1,correct_primary_application_jobs=len(jobs),correct_confirmation_jobs=len(confirmations),complete_global_export_loads=sum(r['load_rc']=='0'for r in loads),prebody_image_refusals=sum(r['load_rc']!='0'for r in loads),non_syscall_task_publication_refusals=len(probes),priced_evolution_rounds=2,priced_kept=sum(int(r['keep'])for r in decisions if r['role']=='matched treatment pricing'),counted_mmap_calls=sum(int(r['calls'])for r in policy),eligible_hints=sum(int(r['eligible_hints'])for r in policy),changed_hints=sum(int(r['changed_hints'])for r in policy),whole_image_new_names=0)
 write(out,'result-summary',[dict(metric=k,value=v)for k,v in result.items()]);return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();print(json.dumps(report(a.raw,a.out)))

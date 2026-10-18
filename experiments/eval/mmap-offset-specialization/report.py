#!/usr/bin/env python3
"""Saved-output projection; never run a guest or change a verdict."""
from pathlib import Path
import argparse,csv,gzip,io,json,statistics
HERE=Path(__file__).resolve().parent
def rows(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def table(name,data):
 if not data:return
 with(HERE/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000
def report(raw):
 allrows={n:[]for n in ['runs','requests','calls','checks','jobs','admission','released','observed','open']};joined=[];prices=[];rounds=[];subprograms=[]
 for arm in ['native','forward','reverse','counted']:
  base=raw/'kvm'/arm
  if not(base/'controller.rc.gz').exists():continue
  rc=int(gzip.decompress((base/'controller.rc.gz').read_bytes()));summaries=rows(base/'summary.csv.gz')if(base/'summary.csv.gz').exists()else[]
  allrows['runs'].append(dict(arm=arm,controller_rc=rc,**(summaries[0]if summaries else dict(errors='',compiled='',counted='',reverse='',graphs='',round_wall_ns=''))))
  attempt=raw/(arm+'-attempt.json.gz')
  if attempt.exists():rounds.append(json.loads(gzip.decompress(attempt.read_bytes())))
  assert rc==0,(arm,rc)
  local={n:[]for n in allrows if n!='runs'}
  for name in local:
   paths=sorted(base.glob(name+'-g*.csv.gz'))if name in ['requests','calls','checks','jobs']else[base/(name+'.csv.gz')]
   for p in paths:
    if p.exists():local[name].extend(rows(p))
   allrows[name].extend(dict(arm=arm,**r)for r in local[name])
  assert summaries[0]['errors']=='0'
  for name in ['clock-before','clock-after']:assert gzip.decompress((base/(name+'.gz')).read_bytes()).strip()==b'tsc'
  assert all(r['result']=='0'for r in local['requests'])
  assert all(r['pass']=='1'for r in local['checks'])
  assert all(r['errors']=='0'and r['units']=='5'for r in local['jobs'])
  assert all(r['checksum']=='10000'and r['units']=='10000'for r in local['calls'])
  assert all(r['load_rc']=='0'for r in local['admission'])
  assert all(r['live']=='0'for r in local['released'])
  for r in local['admission']:
   log=gzip.decompress((base/('v'+r['version']+'-f0.verifier.gz')).read_bytes()).decode()
   assert "('"+r['function']+"') is safe for any args that match its prototype"in log
   subprograms.append(dict(arm=arm,version=r['version'],function=r['function'],compiled=1,own_body_admitted=1,complete_load_admitted=1,all_eBPF_closure='not measured',attribution='named global prototype-safe marker and complete load',raw=str((base/('v'+r['version']+'-f0.verifier.gz')).relative_to(raw))))
  if arm!='counted':assert not local['observed']
  if local['observed']:
   assert arm=='counted';pids={r['pid']for r in local['calls']if r['group']=='0'}
   # The child ledger deliberately has no header in the controller.
   ledger={}
   for line in gzip.decompress((base/'children.csv.gz').read_bytes()).decode().splitlines():
    path,pid=line.rsplit(',',1);ledger[pid]=path
   for r in local['observed']:
    path=ledger.get(r['pid'],'');scope='worker'if r['pid']in pids else path
    assert scope and ('-g1'not in scope)and ('-p1-'in scope or '-p3-'in scope or scope=='worker'),(r,scope)
    if scope!='worker':assert r['slot']==('0'if '-p1-'in scope else'16'),(r,scope)
    joined.append(dict(arm=arm,pid=r['pid'],slot=r['slot'],calls=r['calls'],scope=scope))
   for slot in ['0','16']:
    entries=[r for r in joined if r['slot']==slot];workers=[r for r in entries if r['scope']=='worker'];apps=[r for r in entries if r['scope']!='worker']
    assert len(workers)==1 and int(workers[0]['calls'])==50006
    assert len(apps)==15 and all(r['calls']=='21'for r in apps)
  if arm in ['native','forward','reverse']:
   for metric,name in [('mapping pair','calls'),('application','jobs')]:
    for group in ['0','1']:
     selected=[r for r in local[name]if r['group']==group]
     for phase in range(5):
      values=[int(r['elapsed_ns'])/int(r['units'])for r in selected if int(r['phase'])==phase]
      assert values
      row=next(r for r in selected if int(r['phase'])==phase)
      prices.append(dict(arm=arm,metric=metric,group=group,phase=phase,version=row['version'],windows=len(values),median_ns_per_unit=statistics.median(values),min_ns_per_unit=min(values),max_ns_per_unit=max(values)))
 for name,data in allrows.items():
  table(name,data)
 table('round-costs',rounds);table('pricing',prices);table('execution-join',joined);table('per-subprogram',subprograms)
 if joined:table('execution-summary',[dict(function='__x64_sys_mmap',original_worker_hits=50006,specialized_worker_hits=50006,original_application_hits=315,specialized_application_hits=315,application_children=30,peer_hits=0,native_phase_child_hits=0,total_hits=sum(int(r['calls'])for r in joined),new_unique_names=0)])
 comparisons=[]
 for arm in ['forward','reverse']:
  for metric in ['mapping pair','application']:
   selected=[r for r in prices if r['arm']==arm and r['metric']==metric and r['group']=='0']
   if not selected:continue
   proposed=next(r for r in selected if r['version']=='1');original=next(r for r in selected if r['version']=='0');p=proposed['phase']
   before=next(r for r in selected if r['phase']==p-1);after=next(r for r in selected if r['phase']==p+1)
   q=proposed['median_ns_per_unit'];comparisons.append(dict(arm=arm,metric=metric,original_ns=original['median_ns_per_unit'],specialized_ns=q,native_before_ns=before['median_ns_per_unit'],native_after_ns=after['median_ns_per_unit'],specialized_over_original=q/original['median_ns_per_unit'],specialized_over_native_before=q/before['median_ns_per_unit'],specialized_over_native_after=q/after['median_ns_per_unit']))
 table('comparisons',comparisons)
 overhead=[]
 for arm in ['forward','reverse']:
  selected=[r for r in prices if r['arm']==arm and r['metric']=='mapping pair'and r['group']=='0']
  if not selected:continue
  original=next(r for r in selected if r['version']=='0');p=original['phase']
  for direction,phase in [('before',p-1),('after',p+1)]:
   native=next(r for r in selected if r['phase']==phase);a=original['median_ns_per_unit'];b=native['median_ns_per_unit'];overhead.append(dict(arm=arm,baseline=direction,original_ns=a,native_ns=b,ratio=a/b,delta_ns=a-b,scope='whole mmap+munmap pair; binding and task dispatch not isolated'))
 table('unchanged-overhead',overhead)
 final_tables(raw,allrows,prices)
 print(json.dumps(dict(runs=len(allrows['runs']),successful_runs=sum(r['controller_rc']==0 for r in allrows['runs']),checks=len(allrows['checks']),application_invocations=sum(int(r['units'])for r in allrows['jobs']),mapping_pairs=sum(int(r['units'])for r in allrows['calls']),admissions=len(allrows['admission']),execution_witnesses=sum(int(r['calls'])for r in joined))),flush=True)
def final_tables(raw,data,prices):
 if len(data['runs'])!=4:return
 shams=[]
 for metric in ['mapping pair','application']:
  x=[r for r in prices if r['arm']=='native'and r['group']=='0'and r['metric']==metric];q=next(r for r in x if r['phase']==3);o=next(r for r in x if r['phase']==1);before=next(r for r in x if r['phase']==2);after=next(r for r in x if r['phase']==4)
  shams.append(dict(metric=metric,all_actual_native=True,labeled_proposal_ns=q['median_ns_per_unit'],labeled_original_ns=o['median_ns_per_unit'],native_before_ns=before['median_ns_per_unit'],native_after_ns=after['median_ns_per_unit'],sham_over_labeled_original=q['median_ns_per_unit']/o['median_ns_per_unit'],sham_over_faster_neighbor=q['median_ns_per_unit']/min(before['median_ns_per_unit'],after['median_ns_per_unit'])))
 table('native-shams',shams)
 selection=[]
 for kind,phases in [('actual self selection',['1','3']),('actual self restoration',['2','4']),('initial native sham',['0'])]:
  values=[int(r['elapsed_ns'])for r in data['requests']if r['arm']in ['forward','reverse']and r['group']=='0'and r['phase']in phases];selection.append(dict(kind=kind,requests=len(values),median_ns=statistics.median(values),min_ns=min(values),max_ns=max(values),scope='calling-task view API wall; not global pause'))
 table('selection-costs',selection)
 code=[]
 for v in [0,1]:
  text=gzip.decompress((raw/f'code-shape-v{v}.json.gz').read_bytes()).decode();assert json.loads(text.splitlines()[0])['rc']==0
  for line in text.splitlines()[1:]:
   fields=line.split()
   if len(fields)==4 and fields[-1]=='__x64_sys_mmap':code.append(dict(version=v,function=fields[-1],object_symbol_bytes=int(fields[1]),encoded_BPF_slots=int(fields[1])//8,scope='emitted ELF root; not measured JIT path cost'))
 assert len(code)==2;table('source-code',code)
 jobs=sum(int(r['units'])for r in data['jobs']);pairs=sum(int(r['units'])for r in data['calls']);admitted=len(data['admission']);retired=sum(r['live']=='0'for r in data['released'])
 result=dict(real_KVM_boots=len(data['runs']),successful_KVM_boots=sum(r['controller_rc']==0 for r in data['runs']),offset_controls=len(data['checks']),priced_SQLite_jobs=sum(int(r['units'])for r in data['jobs']if r['arm']!='counted'),counted_SQLite_jobs=sum(int(r['units'])for r in data['jobs']if r['arm']=='counted'),startup_baseline_jobs=2*len(data['runs']),complete_SQLite_jobs=jobs+2*len(data['runs']),mapping_pairs=pairs,syscall_operations_in_pairs=pairs*2,root_instances_admitted=admitted,root_instances_retired=retired,actual_compiled_entry_calls=sum(int(r['calls'])for r in data['observed']),selected_SQLite_children=30,peer_compiled_calls=0,native_phase_compiled_calls=0,new_linked_names=0,agent_deployment_decisions=0)
 table('result-summary',[dict(metric=k,value=v)for k,v in result.items()])
 contexts=[]
 for r in data['runs']:
  label=r['arm'];q=json.loads(gzip.decompress((raw/'kvm'/(label+'-command.json.gz')).read_bytes()));argv=q['argv'];assert '-enable-kvm'in argv and argv[argv.index('-smp')+1]=='4'and argv[argv.index('-m')+1]=='2048'
  assert q['image_sha256']=='e927876bb64a685f7b684c922f89fd8d961f6200a964e8a1b18d7b36836f996f'
  contexts.append(dict(arm=label,image_sha256=q['image_sha256'],cpus=4,memory_MiB=2048,guest_clock='CLOCK_MONOTONIC_RAW',actual_clock_before='tsc',actual_clock_after='tsc',scope='task entry route; inherited2048 subprogram cap versus upstream256; unchanged1M instruction limit'))
 table('contexts',contexts)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);report(p.parse_args().raw)

#!/usr/bin/env python3
"""Check incoming-operation ownership against concurrent object removal."""
import argparse,gzip,hashlib,json,re,statistics,struct
from pathlib import Path
from extract_registered_input import raw,rows,write
from run_minmax import ROOT,HERE,retained_work_members

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--attempt',type=Path,required=True);p.add_argument('--counterexample',type=Path,required=True);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 baseline=ROOT/'results/rt-runtime-parking-20261013-02'
 base=('verdict.csv','cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv','registered.csv','registered-verdict.csv','registered-inputs.csv','registered-input-verdict.csv','held-state.csv','ordinary-registered.csv','ordinary-registered-verdict.csv','storage.csv','storage-verdict.csv','registered-storage.csv','registered-storage-verdict.csv','storage-rotation.csv','storage-rotation-verdict.csv','runtime.csv','runtime-verdict.csv','reference-handover.csv','reference-handover-verdict.csv','runtime-parking.csv','runtime-parking-verdict.csv')
 checks=[];results=[];contexts=[];admission=[];metadata=[];times=[];providers=[];contracts=[];traces=[]
 for run,streams in ((a.run,base+('removal-race.csv','removal-race-verdict.csv')),(a.regression,base)):
  context=json.loads(raw(run,'context.json'));contexts.append(dict(run=run.name,**context))
  for stream in streams:
   assert raw(run/'native',stream) and raw(run/'native',stream)==raw(run/'compiled',stream),(run,stream)
   checks.append(dict(run=run.name,stream=stream,rows=len(rows(run/'compiled',stream)),comparison='fresh complete native/eBPF stream',verdict='pass'))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   for stream in streams:
    if stream=='verdict.csv' or stream.endswith('-verdict.csv'):
     verdict=rows(guest,stream);assert len(verdict)==1 and verdict[0]['failures']=='0';results.append(dict(run=run.name,mode=mode,stream=stream,**verdict[0]))
   for stream in ('programs.csv','runtime-programs.csv','runtime-parking-meta.csv','storage-meta.csv'):metadata.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
   for stream in ('timings.csv','runtime-timings.csv','runtime-parking-timings.csv','removal-race-timings.csv','ordinary.csv'):times.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
   for log in sorted(guest.glob('*.log.gz')):
    if 'verifier' not in log.name and not re.match(r'runtime-\d+-\d+.log.gz$',log.name):continue
    text=gzip.decompress(log.read_bytes()).decode();count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text)
    if count:assert count[2]=='1000000';admission.append(dict(run=run.name,mode=mode,program=log.name,processed=count[1],limit=count[2],kernel=raw(guest,'version').strip()))
   target=raw(guest,'trace-target').strip();counts={}
   for line in raw(guest,'workload.trace').splitlines():
    if (' '+target+' <-') not in line:continue
    match=re.match(r'\s*(.+)-[0-9]+\s+\[',line)
    if match:counts[match[1]]=counts.get(match[1],0)+1
   traces.extend(dict(run=run.name,mode=mode,function=target,task=task,calls=count) for task,count in sorted(counts.items()))
  assert context['compiler']==json.loads(raw(baseline,'context.json'))['compiler'] and context['image_sha256']==json.loads(raw(baseline,'context.json'))['image_sha256']
  selected=retained_work_members(run,('v1.o','v2.o'));old=retained_work_members(baseline,('v1.o','v2.o'))
  for v in (1,2):
   name=f'v{v}.o';assert selected[name]==old[name];providers.append(dict(run=run.name,version=v,sha256=hashlib.sha256(selected[name]).hexdigest(),comparison='unchanged original provider'))
   contracts.append(dict(run=run.name,entry='runtime',version=v,**json.loads(raw(run,f'runtime-contract{v}.json'))))
  parking=json.loads(raw(run,'parking-contract.json'));contracts.append(dict(run=run.name,entry='stable parking',version=1,**parking))
  for name in ('rt_reference_data','rt_storage_hold') if context['parking_removal'] else ('rt_reference_data',):
   version=json.loads(parking['type_versions'])[name]
   for v in (1,2):assert version==json.loads(json.loads(raw(run,f'runtime-contract{v}.json'))['type_versions'])[name]
 for stream in base:
  assert raw(a.regression/'compiled',stream)==raw(baseline/'compiled',stream),(stream,'parking regression changed')
  checks.append(dict(run=a.regression.name,stream=stream,rows=len(rows(a.regression/'compiled',stream)),comparison='unchanged preceding parking stream',verdict='pass'))
 def executable(blob):
  offset=struct.unpack_from('<Q',blob,40)[0];size,count,names=struct.unpack_from('<HHH',blob,58);headers=[struct.unpack_from('<IIQQQQIIQQ',blob,offset+i*size) for i in range(count)];strings=blob[headers[names][4]:headers[names][4]+headers[names][5]]
  return {strings[h[0]:].split(b'\0')[0].decode():blob[h[4]:h[4]+h[5]] for h in headers if h[2]&4}
 names=('manager1.o','manager2.o','parking.o');new=retained_work_members(a.regression,names);old=retained_work_members(baseline,names)
 for name in names:
  assert executable(new[name])==executable(old[name]) and b'ebpfos_test_storage_writer_hold' not in new[name]
  checks.append(dict(run=a.regression.name,stream=name,rows=len(executable(new[name])),comparison='unchanged executable ELF sections; test pause absent',verdict='pass'))
 fields={}
 for name in ('total_vm','exec_vm','stack_vm','data_vm'):
  offsets={int(v)//8 for v in re.findall(r'!DIDerivedType\(tag: DW_TAG_member, name: "'+name+r'",[^\n]+size: 64, offset: ([0-9]+)',raw(a.run,'entry1.ll'))};assert len(offsets)==1;fields[name]=offsets.pop()
 def accounting(r):
  mm=bytes.fromhex(r['complete_mm_storage']);assert len(mm)==1216
  return tuple(int.from_bytes(mm[o:o+8],'little') for o in fields.values())
 stages=rows(a.run/'compiled','removal-race.csv');assert len(stages)==11;e={r['event']:r for r in stages};assert len(e)==11
 before=e['complete_zero_before_acceptance'];held=e['held_acceptance_refuses_concurrent_removal'];accepted=e['acceptance_commits_before_removal'];stale=e['pre_acceptance_zero_scan_is_stale'];blocked=e['accepted_operation_blocks_destruction'];done=e['accepted_source_completed_once'];duplicate=e['duplicate_completion_preserves_completed_effect'];zero=e['complete_zero_after_racing_source_removal'];removing=e['held_removal_refuses_concurrent_acceptance'];removed=e['removal_commits_before_acceptance'];ended=e['retry_refuses_ended_object_without_input_change']
 assert before['binding']=='0' and before['pending']==before['frames']=='0' and accounting(before)==(226,13,17,144)
 assert held['result']=='-11' and int(held['generation'])==int(before['generation'])+1
 assert all(before[k]==held[k] for k in ('input','execution','storage_handle','source_calls','complete_mm_storage'))
 waiting=struct.unpack('<QQQQQI4x',bytes.fromhex(accepted['input']));assert waiting==(2,5,62000,int(accepted['result']),0,1)
 assert int(accepted['generation'])==int(held['generation'])+1 and accepted['execution']==before['execution'] and accepted['complete_mm_storage']==before['complete_mm_storage']
 assert stale['result']=='-116' and blocked['result']=='-16' and blocked['pending']=='1' and blocked['frames']=='0'
 assert accepted['input']==stale['input']==blocked['input'] and accepted['complete_mm_storage']==blocked['complete_mm_storage']
 finished=struct.unpack('<QQQQQI4x',bytes.fromhex(done['input']));assert finished[:4]==waiting[:4] and finished[4]>0 and finished[5]==3
 assert accounting(done)==(231,13,17,149) and int(done['source_calls'])==int(before['source_calls'])+2==356
 assert duplicate['result']=='-114' and all(done[k]==duplicate[k] for k in ('input','execution','source_calls','complete_mm_storage'))
 assert zero['binding']=='0' and zero['pending']==zero['frames']=='0' and zero['input']==done['input'] and zero['complete_mm_storage']==done['complete_mm_storage']
 assert removing['result']=='-11' and int(removing['generation'])==int(zero['generation'])+1 and all(zero[k]==removing[k] for k in ('input','execution','source_calls','complete_mm_storage'))
 assert removed['result']=='0' and removed['storage_handle']=='0' and removed['complete_mm_storage']=='' and int(removed['generation'])==int(removing['generation'])+1
 assert ended['result']=='-19' and all(ended[k]==removed[k] for k in ('input','execution','storage_handle','source_calls','complete_mm_storage'))
 for mode in ('native','compiled'):
  verdict=rows(a.run/mode,'removal-race-verdict.csv')[0];assert {k:int(v) for k,v in verdict.items()}==dict(writer_orders=2,writer_refusals=2,accepted=1,completed=1,stale_scans=1,pending_destruction_refusals=1,ended_acceptance_refusals=1,source_calls=356,failures=0)
  inputs=rows(a.run/mode,'registered-input-verdict.csv')[0];assert inputs['accepted']==inputs['completed']=='154' and inputs['source_calls']=='356'
  cases=rows(a.run/mode,'cases.csv');assert sum(int(r['before'])!=0 for r in cases)+sum(int(r['after'])!=0 for r in cases)==356
  assert len(rows(a.run/mode,'ordinary-registered.csv'))==128
 assert not (a.attempt/'native/control.rc.gz').exists() and 'must use' in raw(a.attempt,'build-control.log')
 assert raw(a.counterexample/'native','control.rc').strip()=='0' and raw(a.counterexample/'compiled','control.rc').strip()=='3' and 'map read fd 29 error -9 errno 9' in raw(a.counterexample/'compiled','control.log')
 for stream in base+('removal-race.csv','removal-race-verdict.csv'):
  assert raw(a.counterexample/'native',stream)==raw(a.run/'native',stream),(stream,'completed native history changed with reader repair')
  checks.append(dict(run=a.counterexample.name,stream=stream,rows=len(rows(a.counterexample/'native',stream)),comparison='unchanged completed native history after reader repair',verdict='pass'))
 prefix=rows(a.counterexample/'compiled','removal-race.csv');assert len(prefix)==3 and prefix==stages[:3]
 checks.append(dict(run=a.counterexample.name,stream='removal-race.csv',rows=3,comparison='unchanged compiled prefix before closed-descriptor read',verdict='pass'))
 collections=dict(context=contexts,differential=checks,results=results,verifier=admission,metadata=metadata,timings=times,providers=providers,contracts=contracts,trace=traces,stages=stages,layout=[dict(field=n,offset=o,extent=1216,bits=64) for n,o in fields.items()],attempts=[dict(run=a.attempt.name,stage='host controller build',native_rc='',compiled_rc='',guest_execution='none',error='C++ struct tag hidden by variable; use explicit struct tag'),dict(run=a.counterexample.name,stage='compiled test-reader snapshot',native_rc=0,compiled_rc=3,guest_execution='native complete; compiled three race states',error='Reader used closed source-map FD 29; use retained data-owner FD')])
 if raw(a.run,'report-private-request-error.log'):
  assert "KeyError: 'rt_parking_request'" in raw(a.run,'report-private-request-error.log')
  collections['attempts'].append(dict(run=a.run.name,stage='report shared-type comparison',native_rc=0,compiled_rc=0,guest_execution='both complete, no rerun',error='Private parking request is not manager storage; compare actual shared types'))
 for name,stream in (('cases','cases.csv'),('inputs','registered-inputs.csv'),('workload','ordinary-registered.csv'),('runtime','runtime.csv'),('parking','runtime-parking.csv'),('lifetime','registered-storage.csv')):collections[name]=rows(a.run/'compiled',stream)
 for name,data in collections.items():write(a.to/('parking-removal-'+name+'.csv'),data)
 summary=dict(stream_checks=len(checks),stages=len(stages),accepted=154,source_calls=356,timings={})
 for run in (a.run,a.regression):
  for mode in ('native','compiled'):
   summary['timings'][run.name+'/'+mode]={}
   for stream in ('timings.csv','runtime-timings.csv','runtime-parking-timings.csv','ordinary.csv'):
    values=rows(run/mode,stream)
    if values:summary['timings'][run.name+'/'+mode][stream]={k:statistics.median(int(r[k]) for r in values) for k in values[0] if k not in ('trial','iteration')}
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()

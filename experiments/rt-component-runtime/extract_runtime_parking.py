#!/usr/bin/env python3
"""Extract work accepted while the accounting runtime's admission is closed."""
import argparse,gzip,hashlib,json,re,statistics,struct
from pathlib import Path
from extract_registered_input import raw,rows,write
from run_minmax import ROOT,HERE,retained_work_members

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--attempt',type=Path,required=True);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 base=('verdict.csv','cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv','registered.csv','registered-verdict.csv','registered-inputs.csv','registered-input-verdict.csv','held-state.csv','ordinary-registered.csv','ordinary-registered-verdict.csv','storage.csv','storage-verdict.csv','registered-storage.csv','registered-storage-verdict.csv','storage-rotation.csv','storage-rotation-verdict.csv','runtime.csv','runtime-verdict.csv','reference-handover.csv','reference-handover-verdict.csv')
 allocator_streams=('cases.csv','sets.csv','state.csv','verdict.csv','effects.csv','effect-verdict.csv','migrations.csv','migration-verdict.csv','arrivals.csv','arrival-verdict.csv','operations.csv','runtime.csv','runtime-verdict.csv','cpu-calls.csv','percpu-verdict.csv','concurrent.csv','concurrent-verdict.csv','handover.csv','completion-verdict.csv','defer-verdict.csv','defer-closed.csv','pending-handoff.csv','pending-handoff-verdict.csv','abort-commands.csv','abort-verdict.csv','copy-commands.csv','copy-verdict.csv','retention-commands.csv','retention-verdict.csv')
 baseline=ROOT/'results/rt-reference-handover-20261013-02';allocator=ROOT/'results/rt-reference-runtime-layout-20261013-01'
 checks=[];results=[];contexts=[];admission=[];metadata=[];times=[];ordinary=[];providers=[];contracts=[];traces=[]
 for run,streams in ((a.run,base+('runtime-parking.csv','runtime-parking-verdict.csv')),(a.regression,base),(allocator,allocator_streams)):
  context=json.loads(raw(run,'context.json'));contexts.append(dict(run=run.name,kind='retained allocator evidence' if run==allocator else 'fresh KVM',**context))
  for stream in streams:
   assert raw(run/'native',stream) and raw(run/'native',stream)==raw(run/'compiled',stream),(run,stream)
   checks.append(dict(run=run.name,stream=stream,rows=len(rows(run/'compiled',stream)),comparison='retained native/eBPF stream' if run==allocator else 'fresh complete native/eBPF stream',verdict='pass'))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   for stream in streams:
    if stream=='verdict.csv' or stream.endswith('-verdict.csv'):
     verdict=rows(guest,stream);assert len(verdict)==1
     if 'failures' in verdict[0]:assert verdict[0]['failures']=='0'
     else:assert stream=='effect-verdict.csv' and verdict[0]['residual_targets']=='0'
     results.append(dict(run=run.name,mode=mode,stream=stream,**verdict[0]))
   for stream in ('programs.csv','runtime-programs.csv','runtime-parking-meta.csv','storage-meta.csv'):metadata.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
   for stream in ('timings.csv','runtime-timings.csv','runtime-parking-timings.csv','storage-timings.csv','storage-rotation-timings.csv'):times.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
   ordinary.extend(dict(run=run.name,mode=mode,**r) for r in rows(guest,'ordinary.csv'))
   for log in sorted(guest.glob('*.log.gz')):
    if 'verifier' not in log.name and not re.match(r'runtime-\d+-\d+.log.gz$',log.name):continue
    text=gzip.decompress(log.read_bytes()).decode();count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text)
    if count:
     assert count[2]=='1000000';admission.append(dict(run=run.name,mode=mode,program=log.name,processed=count[1],limit=count[2],kernel=raw(guest,'version').strip()))
   target=raw(guest,'trace-target').strip();counts={}
   for line in raw(guest,'workload.trace').splitlines():
    if (' '+target+' <-') not in line:continue
    match=re.match(r'\s*(.+)-[0-9]+\s+\[',line)
    if match:counts[match[1]]=counts.get(match[1],0)+1
   traces.extend(dict(run=run.name,mode=mode,function=target,task=task,calls=count) for task,count in sorted(counts.items()))
  original=ROOT/('results/rt-pcpu-registered-direct-20261013-01' if run==allocator else 'results/rt-vm-registered-direct-20261013-02')
  assert context['compiler']==json.loads(raw(original,'context.json'))['compiler']
  selected=retained_work_members(run,('v1.o','v2.o'));old=retained_work_members(original,('v1.o','v2.o'))
  for v in (1,2):
   name=f'v{v}.o';assert selected[name]==old[name];providers.append(dict(run=run.name,version=v,sha256=hashlib.sha256(selected[name]).hexdigest(),comparison='unchanged original provider'))
  for v in (1,2):contracts.append(dict(run=run.name,entry='runtime',version=v,**json.loads(raw(run,f'runtime-contract{v}.json'))))
 for stream in base:
  assert raw(a.regression/'compiled',stream)==raw(baseline/'compiled',stream),(stream,'preceding runtime handover changed')
  checks.append(dict(run=a.regression.name,stream=stream,rows=len(rows(a.regression/'compiled',stream)),comparison='unchanged preceding accounting/runtime stream',verdict='pass'))
 parked_contract=json.loads(raw(a.run,'parking-contract.json'));shared=json.loads(parked_contract['type_versions'])['rt_reference_data']
 for v in (1,2):assert shared==json.loads(json.loads(raw(a.run,f'runtime-contract{v}.json'))['type_versions'])['rt_reference_data']
 contracts.append(dict(run=a.run.name,entry='stable parking',version=1,**parked_contract))
 fields={}
 for name in ('total_vm','exec_vm','stack_vm','data_vm'):
  offsets={int(v)//8 for v in re.findall(r'!DIDerivedType\(tag: DW_TAG_member, name: "'+name+r'",[^\n]+size: 64, offset: ([0-9]+)',raw(a.run,'entry1.ll'))};assert len(offsets)==1;fields[name]=offsets.pop()
 def input_at(r,n=1):return struct.unpack('<QQQQQI4x',bytes.fromhex(r[f'input{n}']))
 def execution(r,n=1):return struct.unpack('<QIIQ',bytes.fromhex(r[f'execution{n}']))
 def accounting(r):
  mm=bytes.fromhex(r['complete_mm_storage']);assert len(mm)==1216
  return tuple(int.from_bytes(mm[o:o+8],'little') for o in fields.values())
 stages=rows(a.run/'compiled','runtime-parking.csv');assert len(stages)==105
 for trial in range(8):
  e={r['event']:r for r in stages if r['trial']==str(trial)};closed=e['incoming_operation_cannot_enter_closed_runtime'];accepted=e['stable_entry_accepts_while_old_runtime_is_held'];before=accounting(closed)
  extra=trial*(trial+1)//2;assert before==(102+trial*trial+4*trial+extra,13,17,20+trial*trial+4*trial+extra)
  assert closed['result']=='-11' and closed['runtime_closed']=='1' and closed['runtime_holder']=='1' and closed['source_binding']=='0'
  waiting=input_at(accepted);assert waiting==(2,trial+1,60000+trial,int(accepted['result']),0,1)
  assert accepted['runtime_closed']=='1' and accepted['runtime_holder']=='1' and int(accepted['runtime_binding'])==trial+1
  assert all(accepted[k]==closed[k] for k in ('input0','execution0','execution1','source_calls','complete_mm_storage'))
  for event in ('duplicate_offer_preserves_parked_input','new_runtime_preserves_parked_input','complete_absent_scan_counts_both_inputs','waiting_input_survives_fresh_code_loading','waiting_input_survives_activation_rollback','waiting_input_survives_compatible_activation'):
   r=e[event];assert r['input1']==accepted['input1'] and r['execution1']==accepted['execution1'] and r['complete_mm_storage']==accepted['complete_mm_storage'] and r['source_calls']==accepted['source_calls']
  after_runtime=e['new_runtime_preserves_parked_input'];assert int(after_runtime['runtime_variant'])==1+((trial+1)%2) and int(after_runtime['runtime_binding'])==trial+2 and after_runtime['runtime_closed']=='0' and after_runtime['source_binding']=='0'
  pending=e['new_runtime_selects_current_source_for_parked_input'];ticket=int(pending['result']);target=int(pending['source_binding']);assert target>0 and input_at(pending)==waiting[:4]+(ticket,2) and execution(pending)==(target,4,2,ticket)
  assert accounting(pending)==(before[0]+trial+3,13,17,before[3]+trial+3)
  returned=e['parked_source_returned_once'];done=e['parked_input_completed_once'];duplicate=e['duplicate_parked_completion_refuses'];assert int(returned['source_calls'])==int(pending['source_calls'])+2 and execution(returned)==(target,1,2,ticket)
  assert input_at(done)==waiting[:4]+(ticket,3) and execution(done)==(0,0,2,ticket)
  assert done['complete_mm_storage']==returned['complete_mm_storage']==duplicate['complete_mm_storage'] and done['source_calls']==returned['source_calls']==duplicate['source_calls'] and duplicate['result']=='-114'
  assert accounting(done)==(before[0]+2*trial+4,13,17,before[3]+2*trial+4)
 ended=stages[-1];assert ended['event']=='ended_object_refuses_stable_entry_input' and ended['result']=='-19' and ended['storage_handle']=='0' and ended['complete_mm_storage']=='' and ended['source_calls']=='354'
 for mode in ('native','compiled'):
  meta=rows(a.run/mode,'runtime-parking-meta.csv');assert len({r['parking_program_id'] for r in meta})==1
  assert all(r['parking_state_map_id']==r['runtime_state_map_id'] for r in meta) and len({r['parking_state_map_id'] for r in meta})==1
  assert mode=='native' or int(meta[0]['parking_program_id'])>0
  assert {k:int(v) for k,v in rows(a.run/mode,'runtime-parking-verdict.csv')[0].items()}==dict(accepted=8,completed=8,closed_runtime_refusals=8,occupied_record_refusals=8,data_destruction_refusals=16,ended_object_refusals=1,source_calls=354,failures=0)
  assert {k:int(v) for k,v in rows(a.run/mode,'registered-input-verdict.csv')[0].items()}==dict(accepted=153,completed=153,deferred=8,input_refusals=47,registered_calls=8,source_calls=354,failures=0)
  cases=rows(a.run/mode,'cases.csv');assert sum(int(r['before'])!=0 for r in cases)+sum(int(r['after'])!=0 for r in cases)==354
 lifetime=rows(a.run/'compiled','registered-storage.csv');final=next(r for r in lifetime if r['event']=='final_client_completed_once');assert accounting(final)==(226,13,17,144)
 assert raw(a.attempt/'native','control.rc').strip()=='13' and not (a.attempt/'compiled/control.rc.gz').exists()
 failed=rows(a.attempt/'native','runtime-parking-verdict.csv')[0];assert failed['failures']=='8' and failed['accepted']==failed['completed']=='8' and failed['source_calls']=='354'
 for stream in base+('runtime-parking.csv',):
  if stream=='verdict.csv' or stream.endswith('-verdict.csv'):continue
  assert raw(a.attempt/'native',stream)==raw(a.run/'native',stream),(stream,'native source state changed with waiter-count correction')
  checks.append(dict(run=a.attempt.name,stream=stream,rows=len(rows(a.attempt/'native',stream)),comparison='unchanged completed native history after waiter-count correction',verdict='pass'))
 collections=dict(context=contexts,differential=checks,results=results,verifier=admission,metadata=metadata,timings=times,ordinary=ordinary,providers=providers,contracts=contracts,trace=traces,stages=stages,lifetime=lifetime,layout=[dict(field=n,offset=o,extent=1216,bits=64) for n,o in fields.items()],attempts=[dict(run=a.attempt.name,mode='native only',control_rc=13,completed=153,source_calls=354,failures=8,diagnostic='rotation fixture expected one waiter; complete scan correctly sees two')])
 for name,stream in (('cases','cases.csv'),('policy','policy.csv'),('effects','effects.csv'),('inflight','inflight.csv'),('owned','storage.csv'),('inputs','registered-inputs.csv'),('entries','registered.csv'),('workload','ordinary-registered.csv'),('runtime','runtime.csv'),('rotations','storage-rotation.csv')):collections[name]=rows(a.run/'compiled',stream)
 for name,stream in (('allocator-migrations','migrations.csv'),('allocator-handoff','handover.csv'),('allocator-retention','retention-commands.csv')):collections[name]=rows(allocator/'compiled',stream)
 for name,data in collections.items():write(a.to/('runtime-parking-'+name+'.csv'),data)
 summary=dict(stream_checks=len(checks),stages=len(stages),accepted=153,source_calls=354,timings={})
 for run in (a.run,a.regression):
  for mode in ('native','compiled'):
   summary['timings'][run.name+'/'+mode]={}
   for stream in ('timings.csv','runtime-timings.csv','runtime-parking-timings.csv','ordinary.csv'):
    values=rows(run/mode,stream)
    if values:summary['timings'][run.name+'/'+mode][stream]={k:statistics.median(int(r[k]) for r in values) for k in values[0] if k not in ('trial','iteration')}
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()

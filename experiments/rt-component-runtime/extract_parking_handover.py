#!/usr/bin/env python3
"""Extract independently owned parking-program replacement in KVM."""
import argparse,gzip,hashlib,json,re,statistics,struct
from pathlib import Path
from extract_registered_input import raw,rows,write
from run_minmax import ROOT,HERE,retained_work_members

def executable(blob):
 offset=struct.unpack_from('<Q',blob,40)[0];size,count,names=struct.unpack_from('<HHH',blob,58);headers=[struct.unpack_from('<IIQQQQIIQQ',blob,offset+i*size) for i in range(count)];strings=blob[headers[names][4]:headers[names][4]+headers[names][5]]
 return {strings[h[0]:].split(b'\0')[0].decode():blob[h[4]:h[4]+h[5]] for h in headers if h[2]&4}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--attempts',type=Path,nargs='*',default=[]);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 baseline=ROOT/'results/rt-parking-removal-20261013-03';parking_baseline=ROOT/'results/rt-runtime-parking-20261013-02'
 base=('verdict.csv','cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv','registered.csv','registered-verdict.csv','registered-inputs.csv','registered-input-verdict.csv','held-state.csv','ordinary-registered.csv','ordinary-registered-verdict.csv','storage.csv','storage-verdict.csv','registered-storage.csv','registered-storage-verdict.csv','storage-rotation.csv','storage-rotation-verdict.csv','runtime.csv','runtime-verdict.csv','reference-handover.csv','reference-handover-verdict.csv','runtime-parking.csv','runtime-parking-verdict.csv')
 owner_streams=('parking-owner.csv','parking-owner-verdict.csv','parking-owner-frames.csv');regression_streams=base+('removal-race.csv','removal-race-verdict.csv')
 checks=[];results=[];contexts=[];admission=[];metadata=[];times=[];providers=[];contracts=[];traces=[];attempts=[]
 for run,streams in ((a.run,base+owner_streams),(a.regression,regression_streams)):
  context=json.loads(raw(run,'context.json'));contexts.append(dict(run=run.name,**context))
  for stream in streams:
   assert raw(run/'native',stream) and raw(run/'native',stream)==raw(run/'compiled',stream),(run,stream)
   checks.append(dict(run=run.name,stream=stream,rows=len(rows(run/'compiled',stream)),comparison='fresh complete native/eBPF stream',verdict='pass'))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   for stream in streams:
    if stream=='verdict.csv' or stream.endswith('-verdict.csv'):
     verdict=rows(guest,stream);assert len(verdict)==1 and verdict[0]['failures']=='0';results.append(dict(run=run.name,mode=mode,stream=stream,**verdict[0]))
   for stream in ('programs.csv','runtime-programs.csv','runtime-parking-meta.csv','parking-owner-programs.csv','storage-meta.csv'):metadata.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
   for stream in ('timings.csv','runtime-timings.csv','runtime-parking-timings.csv','parking-owner-timings.csv','removal-race-timings.csv','ordinary.csv'):times.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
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
   name=f'v{v}.o';assert selected[name]==old[name];providers.append(dict(run=run.name,version=v,sha256=hashlib.sha256(selected[name]).hexdigest(),comparison='unchanged original Linux provider'))
   contracts.append(dict(run=run.name,entry='management runtime',version=v,**json.loads(raw(run,f'runtime-contract{v}.json'))))
 for stream in regression_streams:
  assert raw(a.regression/'compiled',stream)==raw(baseline/'compiled',stream),(stream,'preceding removal protocol changed')
  checks.append(dict(run=a.regression.name,stream=stream,rows=len(rows(a.regression/'compiled',stream)),comparison='unchanged preceding removal stream',verdict='pass'))
 names=('manager1.o','manager2.o','parking.o');new=retained_work_members(a.regression,names);old=retained_work_members(baseline,names)
 for name in names:
  assert executable(new[name])==executable(old[name]);checks.append(dict(run=a.regression.name,stream=name,rows=len(executable(new[name])),comparison='unchanged executable ELF sections',verdict='pass'))
 parking_contracts=[json.loads(raw(a.run,f'parking-contract{v}.json')) for v in (1,2)]
 for v,contract in enumerate(parking_contracts,1):
  contracts.append(dict(run=a.run.name,entry='parking',version=v,**contract))
  for name in ('rt_reference_data','rt_storage_hold'):
   version=json.loads(contract['type_versions'])[name]
   for runtime_version in (1,2):assert version==json.loads(json.loads(raw(a.run,f'runtime-contract{runtime_version}.json'))['type_versions'])[name]
 assert parking_contracts[0]['symbol']==parking_contracts[1]['symbol'] and parking_contracts[0]['prototype_hash']==parking_contracts[1]['prototype_hash'] and parking_contracts[0]['layouts_hash']==parking_contracts[1]['layouts_hash']
 controls=rows(a.run/'compiled','parking-owner.csv');frames=rows(a.run/'compiled','parking-owner-frames.csv');assert len(frames)==17
 for trial in range(8):
  e={r['event']:r for r in controls if r['trial']==str(trial)};old_variant=1+trial%2;new_variant=1+(trial+1)%2
  assert e['parking_prepared']['current']==str(old_variant) and e['bad_parking_layout_refused']['result']=='-71'
  held=e['old_parking_call_held'];closed=e['closed_parking_preserves_old_call'];returned=e['old_parking_returned'];pending=e['new_parking_entry_pending'];retired=e['old_parking_closed_new_live']
  assert held['holders0']==closed['holders0']=='1' and held['closed']=='0' and closed['closed']=='1' and closed['result']=='-11'
  assert held['binding']==closed['binding']==str(trial+1) and returned['holders0']=='0'
  assert pending['current']==retired['current']==str(new_variant) and pending['binding']==retired['binding']==str(trial+2) and pending['holders1']=='4' and retired['holders1']=='0'
  marker=[r for r in frames if r['trial']==str(trial) and r['event']=='held_acceptance'];assert len(marker)==1 and marker[0]['variant']==str(old_variant) and marker[0]['before']==marker[0]['after']==str(old_variant) and marker[0]['operation']==str(60000+trial) and int(marker[0]['result'])>0
 assert all(r['before']==r['after']==r['variant'] for r in frames)
 assert controls[-1]['event']=='all_parking_descriptors_closed' and controls[-1]['binding']=='0' and controls[-1]['holders0']==controls[-1]['holders1']=='0'
 stages=rows(a.run/'compiled','runtime-parking.csv');assert len(stages)==105
 for trial in range(8):
  e={r['event']:r for r in stages if r['trial']==str(trial)};accepted=e['stable_entry_accepts_while_old_runtime_is_held'];waiting=struct.unpack('<QQQQQI4x',bytes.fromhex(accepted['input1']));assert waiting==(2,trial+1,60000+trial,int(accepted['result']),0,1)
  for event in ('duplicate_offer_preserves_parked_input','new_runtime_preserves_parked_input','waiting_input_survives_activation_rollback','waiting_input_survives_compatible_activation'):
   r=e[event];assert all(r[k]==accepted[k] for k in ('input0','input1','execution0','execution1','complete_mm_storage','source_calls'))
  assert accepted['runtime_closed']=='1' and accepted['runtime_holder']=='1'
 fields={}
 for name in ('total_vm','exec_vm','stack_vm','data_vm'):
  offsets={int(v)//8 for v in re.findall(r'!DIDerivedType\(tag: DW_TAG_member, name: "'+name+r'",[^\n]+size: 64, offset: ([0-9]+)',raw(a.run,'entry1.ll'))};assert len(offsets)==1;fields[name]=offsets.pop()
 final=next(r for r in rows(a.run/'compiled','registered-storage.csv') if r['event']=='final_client_completed_once');mm=bytes.fromhex(final['complete_mm_storage']);assert len(mm)==1216 and tuple(int.from_bytes(mm[o:o+8],'little') for o in fields.values())==(226,13,17,144)
 for mode in ('native','compiled'):
  verdict=rows(a.run/mode,'parking-owner-verdict.csv')[0];assert {k:int(v) for k,v in verdict.items()}==dict(loads=9,closes=9,publications=9,held_calls=8,refusals=80,frames=17,failures=0)
  inp=rows(a.run/mode,'registered-input-verdict.csv')[0];assert inp['accepted']==inp['completed']=='153' and inp['source_calls']=='354'
  cases=rows(a.run/mode,'cases.csv');assert sum(int(r['before'])!=0 for r in cases)+sum(int(r['after'])!=0 for r in cases)==354
  programs=rows(a.run/mode,'parking-owner-programs.csv');assert len(programs)==9 and len({r['program_id'] for r in programs})==9
  meta=rows(a.run/mode,'runtime-parking-meta.csv');assert all(r['parking_state_map_id']==r['runtime_state_map_id'] for r in meta) and len({r['parking_state_map_id'] for r in meta})==1
  if mode=='compiled':assert len({r['parking_program_id'] for r in meta})==9 and {r['parking_program_id'] for r in meta}=={r['program_id'] for r in programs}
 for run in a.attempts:
  contexts.append(dict(run=run.name,kind='failed attempt',**json.loads(raw(run,'context.json')))) if raw(run,'context.json') else None
  attempts.append(dict(run=run.name,native_rc=raw(run/'native','control.rc').strip(),compiled_rc=raw(run/'compiled','control.rc').strip(),error=raw(run,'failure.log')))
 collections=dict(layout=[dict(field=n,offset=o,extent=1216,bits=64) for n,o in fields.items()],context=contexts,differential=checks,results=results,verifier=admission,metadata=metadata,timings=times,providers=providers,contracts=contracts,trace=traces,controls=controls,frames=frames,parking=stages,attempts=attempts or [dict(run=a.run.name,verdict='first build and KVM pair pass')])
 for name,stream in (('cases','cases.csv'),('inputs','registered-inputs.csv'),('workload','ordinary-registered.csv'),('runtime','runtime.csv'),('lifetime','registered-storage.csv')):collections[name]=rows(a.run/'compiled',stream)
 for name,data in collections.items():write(a.to/('parking-handover-'+name+'.csv'),data)
 summary=dict(stream_checks=len(checks),controls=len(controls),frames=len(frames),accepted=153,source_calls=354,timings={})
 for run in (a.run,a.regression):
  for mode in ('native','compiled'):
   summary['timings'][run.name+'/'+mode]={}
   for stream in ('timings.csv','runtime-timings.csv','runtime-parking-timings.csv','parking-owner-timings.csv','ordinary.csv'):
    values=rows(run/mode,stream)
    if values:summary['timings'][run.name+'/'+mode][stream]={k:statistics.median(int(r[k]) for r in values) for k in values[0] if k not in ('trial','iteration')}
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()

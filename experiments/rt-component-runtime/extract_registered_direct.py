#!/usr/bin/env python3
"""Extract production registered accounting boundaries and layout regression."""
import argparse,gzip,hashlib,json,re,statistics,struct,subprocess,tempfile
from pathlib import Path
from extract_registered_input import raw,rows,write
from run_minmax import ROOT,HERE,retained_blob,retained_work_members

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--prior',type=Path,required=True);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 base=('cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv','registered.csv','registered-verdict.csv','registered-inputs.csv','registered-input-verdict.csv')
 layout=('migrations.csv','migration-verdict.csv','registered-handoff.csv','registered-handoff-verdict.csv','retention.csv','retention-verdict.csv')
 old_layout=ROOT/'results/rt-registered-layout-handoff-retention-20261013-02'
 cohorts=[(a.run,'registered BusyBox accounting',base+('held-state.csv','ordinary-registered.csv','ordinary-registered-verdict.csv')),(a.regression,'registered allocator layout',base+layout),(a.prior,'earlier accounting boundary',base+('held-state.csv',)),(old_layout,'earlier held registered allocator',base+layout)]
 checks=[];verdicts=[];contexts=[];admission=[];metadata=[];times=[];ordinary=[];traces=[];providers=[];hooks=[]
 for run,kind,streams in cohorts:
  context=json.loads(raw(run,'context.json'));contexts.append(dict(run=run.name,kind=kind,registered_direct=context.get('registered_direct',False),**{key:context.get(key) for key in ('image','image_sha256','compiler','libbpf','libbpf_sha256','kernel_headers_build','vm','registered_arrivals','program_retention','scope')}))
  for stream in streams:
   assert raw(run/'native',stream) and raw(run/'native',stream)==raw(run/'compiled',stream),(run,stream)
   checks.append(dict(run=run.name,stream=stream,rows=len(rows(run/'compiled',stream)),comparison='complete unprojected native/eBPF stream',verdict='pass'))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   for stream in ('verdict.csv',)+tuple(s for s in streams if s.endswith('-verdict.csv')):
    verdict=rows(guest,stream);assert len(verdict)==1 and verdict[0]['failures']=='0';verdicts.append(dict(run=run.name,mode=mode,stream=stream,**verdict[0]))
   cases=rows(guest,'cases.csv');actual=sum(int(r['before'])!=0 for r in cases)+sum(int(r['after'])!=0 for r in cases);assert actual==(288 if context['vm'] else 292)
   metadata.extend(dict(run=run.name,mode=mode,**r) for r in rows(guest,'programs.csv'))
   for stream in ('timings.csv','registered-timings.csv','registered-handoff-timings.csv','retention-timings.csv'):times.extend(dict(run=run.name,mode=mode,stream=stream,**r) for r in rows(guest,stream))
   ordinary.extend(dict(run=run.name,mode=mode,**r) for r in rows(guest,'ordinary.csv'))
   for log in sorted(guest.glob('*verifier.log.gz')):
    text=gzip.decompress(log.read_bytes()).decode();count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);depth=re.search(r'stack depth ([0-9+]+)',text)
    if count:
     assert count[2]=='1000000';admission.append(dict(run=run.name,mode=mode,program=log.name,processed=count[1],limit=count[2],stack=depth[1] if depth else '',kernel=raw(guest,'version').strip()))
   target=raw(guest,'trace-target').strip();text=raw(guest,'workload.trace');buffer=re.search(r'entries-in-buffer/entries-written:\s*(\d+)/(\d+)',text);counts={}
   for line in text.splitlines():
    if (' '+target+' <-') not in line:continue
    match=re.match(r'\s*(.+)-[0-9]+\s+\[',line)
    if match:counts[match[1]]=counts.get(match[1],0)+1
   traces.extend(dict(run=run.name,mode=mode,function=target,task=task,calls=count,retained=buffer[1] if buffer else '',written=buffer[2] if buffer else '') for task,count in sorted(counts.items()))
  selected=retained_work_members(run,('v1.o','v2.o'));baseline=ROOT/'results'/('rt-busybox-vm-20261012-06' if context['vm'] else 'rt-busybox-pcpu-20261012-03')
  for version in (1,2):
   name=f'v{version}.o';assert selected[name]==gzip.decompress(retained_blob(baseline,name+'.gz'))
   providers.append(dict(run=run.name,version=version,sha256=hashlib.sha256(selected[name]).hexdigest(),comparison='byte-identical original selected provider'))
  with tempfile.TemporaryDirectory(prefix='rt-direct-manager-') as d:
   obj=Path(d)/'manager.o';obj.write_bytes(gzip.decompress((run/'manager.o.gz').read_bytes()));symbols=subprocess.check_output(['llvm-nm-18',str(obj)],text=True);sections=subprocess.check_output(['llvm-readelf-18','-S',str(obj)],text=True)
  hook=any(n in symbols for n in ('ebpfos_test_registered_entry_hold','rt_registered_hold','registered_wait'));hold_map='.data.registered.hold' in sections
  assert hook==hold_map==(not context.get('registered_direct',False))
  assert 'ebpfos_arrival_begin_registered' in symbols and 'ebpfos_execution_begin_registered' in symbols
  hooks.append(dict(run=run.name,registered_entry_hook_present=hook,registered_hold_map_present=hold_map,compound_boundary_present=True,source_hold_remains=True,journal_hold=context['program_retention']))
 # Retain each complete state stream separately to keep every CSV below 1 MB.
 for run,prefix in ((a.run,'vm'),(a.regression,'allocator')):
  data=rows(run/'compiled','registered-inputs.csv');assert len(data)==(127 if prefix=='vm' else 143)
  for trial in range(8):
   cohort=[r for r in data if r['trial']==str(trial)];e={r['event']:r for r in cohort};accepted=e['accepted_before_switch'];pending=e['registered_input_pending'];fresh=e['same_input_reclaimed_with_fresh_selection'];done=e['registered_input_completed']
   events=('input_waiting_outside_target','closed_input_preserved','input_survives_registration_rollback',('input_survives_code_publication' if prefix=='vm' else 'input_survives_layout_publication'))
   for event in events:assert e[event]['input_storage']==accepted['input_storage'] and e[event]['state']=='1' and e[event]['claimant']=='0'
   assert pending['state']=='2' and pending['holder']=='4' and pending['claimant']==pending['ticket']==pending['result']
   deferred=e['registered_input_returned_to_waiting'];assert deferred['state']=='1' and deferred['claimant']=='0' and deferred['holder']=='0' and int(deferred['target'])==0
   old=struct.unpack('<QQQQQI4x',bytes.fromhex(accepted['input_storage']));assert struct.unpack('<QQQQQI4x',bytes.fromhex(deferred['input_storage']))==old
   assert int(fresh['ticket'])>int(pending['ticket']) and fresh['claimant']==fresh['ticket'] and fresh['state']=='2' and fresh['holder']=='4'
   assert e['relinquished_finish_refused']['input_storage']==fresh['input_storage'] and e['relinquished_finish_refused']['execution_storage']==fresh['execution_storage']
   assert e['executing_input_cannot_defer']['result']=='-16' and e['actual_source_returned_before_finish']['state']=='2' and e['actual_source_returned_before_finish']['holder']=='1'
   assert int(done['source_calls'])==int(fresh['source_calls'])+2 and done['state']=='3' and done['holder']=='0'
   duplicate=e['duplicate_input_finish_refused'];assert duplicate['input_storage']==done['input_storage'] and duplicate['execution_storage']==done['execution_storage'] and duplicate['source_calls']==done['source_calls']
  write(a.to/('registered-direct-'+prefix+'-inputs.csv'),[dict(run=run.name,**r) for r in data])
  write(a.to/('registered-direct-'+prefix+'-entries.csv'),[dict(run=run.name,**r) for r in rows(run/'compiled','registered.csv')])
 fields={}
 for name in ('total_vm','exec_vm','stack_vm','data_vm'):
  offsets={int(value)//8 for value in re.findall(r'!DIDerivedType\(tag: DW_TAG_member, name: "'+name+r'",[^\n]+size: 64, offset: ([0-9]+)',raw(a.run,'entry1.ll'))};assert len(offsets)==1;fields[name]=offsets.pop()
 held=[]
 for r in rows(a.run/'compiled','held-state.csv'):
  data=bytes.fromhex(r['complete_mm_storage']);assert len(data)==1216
  held.append(dict(**r,extent=len(data),**{name:int.from_bytes(data[offset:offset+8],'little') for name,offset in fields.items()}))
 for trial in range(8):
  group=[r for r in held if r['trial']==str(trial)];assert len(group)==4
  assert all(r['complete_mm_storage']==group[0]['complete_mm_storage'] for r in group[:3]) and tuple(group[-1][n] for n in fields)==(101,13,17,19)
  assert int(group[0]['total_vm'])==102+trial
 workloads=rows(a.run/'compiled','ordinary-registered.csv');assert len(workloads)==128
 previous_ticket=0;cases={r['event']:r for r in rows(a.run/'compiled','cases.csv') if r['event'].isdigit()}
 for r in workloads:
  iteration=int(r['iteration']);flags=int(r['flags']);pages=int(r['pages']);acceptance=int(r['acceptance']);ticket=int(r['ticket']);target=int(r['target']);registration=int(r['registration'])
  assert 1<=iteration<=128 and pages==iteration%7+1 and flags==(4,256,2,0)[iteration%4] and ticket>acceptance>previous_ticket;previous_ticket=ticket
  accepted=struct.unpack('<QQQQQI4x',bytes.fromhex(r['input_accepted']));claimed=struct.unpack('<QQQQQI4x',bytes.fromhex(r['input_claimed']));completed=struct.unpack('<QQQQQI4x',bytes.fromhex(r['input_completed']))
  assert accepted==(flags,pages,20000+iteration,acceptance,0,1) and claimed==accepted[:4]+(ticket,2) and completed==accepted[:4]+(ticket,3)
  assert struct.unpack('<QIIQ',bytes.fromhex(r['execution_claimed']))==(target,4,2,ticket) and struct.unpack('<QIIQ',bytes.fromhex(r['execution_completed']))==(0,0,2,ticket)
  assert struct.unpack('<QQIIQ',bytes.fromhex(r['dispatch']))==(target,registration,iteration%2,2,acceptance)
  assert r['before']==r['after']==cases[str(iteration)]['variant'] and r['flags']==cases[str(iteration)]['flags'] and r['pages']==cases[str(iteration)]['pages']
  mm=bytes.fromhex(r['complete_mm_storage']);assert len(mm)==1216 and tuple(int.from_bytes(mm[fields[n]:fields[n]+8],'little') for n in fields)==(101,13,17,19)
 verdict=rows(a.run/'compiled','registered-input-verdict.csv')[0];assert {k:int(v) for k,v in verdict.items()}==dict(accepted=136,completed=136,deferred=8,input_refusals=47,registered_calls=8,source_calls=288,failures=0)
 for stream in ('cases.csv','policy.csv','inflight.csv','effects.csv','migrations.csv','retention.csv'):
  assert raw(a.regression/'compiled',stream)==raw(old_layout/'compiled',stream),(stream,'allocator control changed')
  checks.append(dict(run=a.regression.name,stream=stream,rows=len(rows(a.regression/'compiled',stream)),comparison='unchanged earlier allocator lifecycle',verdict='pass'))
 assert gzip.decompress((a.run/'manager.o.gz').read_bytes())==gzip.decompress((a.prior/'manager.o.gz').read_bytes())
 assert raw(a.run/'compiled','cases.csv')==raw(a.prior/'compiled','cases.csv')
 checks.append(dict(run=a.run.name,stream='cases.csv',rows=len(rows(a.run/'compiled','cases.csv')),comparison='unchanged original source sequence after enrolling ordinary inputs',verdict='pass'))
 collections=dict(context=contexts,differential=checks,results=verdicts,verifier=admission,programs=metadata,timings=times,ordinary=ordinary,trace=traces,providers=providers,hooks=hooks,workload=workloads,held=held,layout=[dict(field=n,offset=o,bits=64,extent=1216) for n,o in fields.items()])
 for name,stream in (('cases','cases.csv'),('policy','policy.csv'),('effects','effects.csv'),('migrations','migrations.csv'),('inflight','inflight.csv'),('retention','retention.csv'),('handoff','registered-handoff.csv')):
  collections[name]=[dict(run=run.name,**r) for run in (a.run,a.regression) for r in rows(run/'compiled',stream)]
 for name,data in collections.items():write(a.to/('registered-direct-'+name+'.csv'),data)
 summary=dict(stream_checks=len(checks),workload_inputs=len(workloads),vm_inputs=len(rows(a.run/'compiled','registered-inputs.csv')),allocator_inputs=len(rows(a.regression/'compiled','registered-inputs.csv')),timings={})
 for run in (a.run,a.regression):
  for mode in ('native','compiled'):
   timing=rows(run/mode,'timings.csv');summary['timings'][run.name+'/'+mode]={k:statistics.median(int(r[k]) for r in timing) for k in timing[0] if k!='trial'}
   summary['timings'][run.name+'/'+mode]['ordinary_ns']=statistics.median(int(r['entry_and_call_ns']) for r in rows(run/mode,'ordinary.csv'))
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()

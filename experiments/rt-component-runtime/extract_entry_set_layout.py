#!/usr/bin/env python3
"""Extract complete-entry layout migration, actual journals and native/KVM comparison."""
import argparse,csv,gzip,json,re,statistics,struct
from pathlib import Path
from extract_loaded_arrivals import raw,rows
from run_minmax import HERE,ROOT,retained_blob,retained_work_members

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 def write(suffix,data):
  fields=list(dict.fromkeys(k for row in data for k in row));path=a.to/('entry-set-layout-'+suffix+'.csv')
  with path.open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(data)
  assert path.stat().st_size<=1000000,path
 results=[];context=[];programs=[];verifier=[];timings=[];measurements=[];trace=[]
 for run in (a.run,a.regression):
  layout=run==a.run;c=json.loads(raw(run,'context.json'));context.extend(dict(run=run.name,field=k,value=json.dumps(v,sort_keys=True)) for k,v in c.items())
  streams=('cases.csv','sets.csv','state.csv','verdict.csv','effects.csv','effect-verdict.csv')+(('migrations.csv','migration-verdict.csv') if layout else ())
  for name in streams:assert raw(run/'native',name)==raw(run/'compiled',name),(run,name)
  for mode in ('native','compiled'):
   d=run/mode;v=rows(d,'verdict.csv')[0];e=rows(d,'effect-verdict.csv')[0];m=rows(d,'migration-verdict.csv')[0] if layout else {}
   assert raw(d,'control.rc').strip()==raw(d,'workload.rc').strip()=='0' and v['failures']=='0'
   assert [int(v[k]) for k in ('loaded_entries','closed_entries','rejected_second_entries','publications','source_calls','outer_calls','refusals','reused_failed_entry_fds')]==[26,26,8,9,288,144,88,8]
   assert [int(e[k]) for k in ('partial_rollbacks','inverse_refusals','removed_journals','repeated_removals','target_checks','residual_targets')]==[8,1,9,9,137,0]
   if layout:assert [int(m[k]) for k in ('cancelled_copies','reverse_refusals','stale_commands','publications','failures')]==[8,4,32,9,0]
   results.append(dict(run=run.name,mode=mode,control_rc=0,workload_rc=0,**{**v,**e,**m}))
   programs.extend(dict(run=run.name,mode=mode,**r) for r in rows(d,'programs.csv'))
   symbol='pcpu_block_update' if layout else 'vm_stat_account'
   for path in sorted(d.glob('entry-*.log.gz')):
    text=gzip.decompress(path.read_bytes()).decode();count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);rejected='-rejected.' in path.name
    if rejected:assert 'unknown opcode ff' in text
    else:assert count and symbol+"') is safe for any args" in text
    verifier.append(dict(run=run.name,mode=mode,object=path.name,verdict='rejected' if rejected else 'admitted',processed=count[1] if count else '',limit=count[2] if count else '',raw_log=str(path),reason='unknown opcode ff' if rejected else 'original source body checked'))
   assert len(list(d.glob('entry-*-loaded-*.log.gz')))==26 and len(list(d.glob('entry-*-rejected.log.gz')))==8
   if mode=='compiled':
    count=re.search(r'processed (\d+) insns \(limit (\d+)\)',raw(d,'manager-verifier.log'));assert count and rows(d,'manager-admission.csv')[0]['error']=='0'
    verifier.append(dict(run=run.name,mode=mode,object='manager',verdict='admitted',processed=count[1],limit=count[2],raw_log=f'{d}/manager-verifier.log.gz',reason='unchanged stock limits'))
   if layout:
    for name in ('timings.csv','copy-timings.csv'):
     records=rows(d,name)
     for field in records[0]:
      if field=='trial':continue
      values=[int(r[field]) for r in records if int(r[field])]
      timings.extend(dict(run=run.name,mode=mode,stream=name,measure=field,ordinal=i,nanoseconds=x) for i,x in enumerate(values))
      measurements.append(dict(run=run.name,mode=mode,stream=name,measure=field,samples=len(values),minimum=min(values),median=statistics.median(values),maximum=max(values),unit='ns'))
   text=raw(d,'workload.trace');target=raw(d,'trace-target').strip();assert target in (('pcpu_block_update','pcpu_alloc_noprof') if layout else ('vm_stat_account',))
   trace.append(dict(run=run.name,mode=mode,target=target,calls=len(re.findall(r': '+target+r'\b',text)),busybox_calls=len(re.findall(r'^\s*[^\n]*busybox[^\n]*: '+target+r'\b',text,re.M)),lost='LOST' in text))
 state=rows(a.run/'compiled','state.csv');assert len(state)==58
 for r in state:assert len(bytes.fromhex(r['complete_owned_storage'])) in (32,40)
 for trial in range(8):
  data={r['event']:r['complete_owned_storage'] for r in state if int(r['trial'])==trial}
  assert data['held_before_preparation']==data['failed_candidate_preserves_state']
  assert data['drained_state']==data['cancel_preserves_post_drain_state']==data['partial_publication_preserves_state']
 migrations=rows(a.run/'compiled','migrations.csv');assert len(migrations)==44
 for r in migrations:assert len(bytes.fromhex(r['old_storage']))==32 and len(bytes.fromhex(r['new_storage']))==40
 for trial in range(8):
  data={r['event']:r for r in migrations if int(r['trial'])==trial}
  for event in ('copied_before_cancel','copied_for_publication'):
   r=data[event];assert r['state']=='5' and r['loaded']=='2' and r['phase']=='1' and r['generation']==r['token'] and r['binding']==r['retiring'] and r['completed']=='1'
   old=bytes.fromhex(r['old_storage']);new=bytes.fromhex(r['new_storage']);assert new[:8]==bytes(8) and new[8:]==old
  for event,error in (('cancelled_complete_set',-5),('partial_layout_publication_reversed',-116)):
   r=data[event];assert r['state']=='2' and r['loaded']=='2' and r['phase']=='2' and int(r['generation'])==int(r['token'])+1 and int(r['error'])==error and r['binding']==r['retiring'] and r['closed']=='1'
  r=data['published_complete_layout_set'];assert r['state']=='3' and r['loaded']=='2' and r['phase']=='3' and r['binding']==r['selected']==r['candidate'] and r['closed']=='0'
  if trial%2:
   r=data['inverse_refused_complete_set'];c=data['cancelled_complete_set'];assert r['phase']=='2' and r['state']=='2' and r['completed']=='0' and r['error']=='-34'
   assert r['old_storage']==c['old_storage'] and bytes.fromhex(r['new_storage'])[:8]==struct.pack('<Q',1) and bytes.fromhex(r['new_storage'])[8:]==bytes.fromhex(c['new_storage'])[8:]
 effects=rows(a.run/'compiled','effects.csv');assert len(effects)==36
 for r in effects:assert len(bytes.fromhex(r['complete_registration_storage']))==1216
 for trial in range(8):
  data={r['event']:r for r in effects if int(r['trial'])==trial};p=data['prepared_targets'];b=data['partial_publication_reversed'];s=data['superseded_removed_new_targets_live'];n=data['replacement_retained']
  assert b['state0']=='3' and b['applied0']=='0' and b['closed']=='1'
  assert all(p[k]==b[k] for k in ('owner0','target0','inc0','owner1','target1','inc1'))
  assert s['state1']=='4' and s['applied1']=='0' and all(s[k]==n[k] for k in ('owner0','target0','inc0','owner1','target1','inc1'))
  assert n['target0']==n['member0'] and n['target1']==n['member1'] and n['target0']!=n['target1'] and n['binding']==n['owner0']==n['owner1']
 assert all(effects[-1][k]=='0' for k in ('binding','target0','target1','member0','member1','state0','state1'))
 old=ROOT/'results/rt-entry-set-effects-20261013-01';regression=[]
 for name in ('cases.csv','sets.csv','state.csv','verdict.csv','effects.csv','effect-verdict.csv'):
  assert raw(a.regression/'compiled',name)==raw(old/'compiled',name),name
  regression.append(dict(run=a.regression.name,stream=name,rows=len(rows(a.regression/'compiled',name)),native_compiled_equal=True,previous_run=old.name,complete_stream_equal=True))
 provider=ROOT/'results/rt-busybox-pcpu-20261012-03';restored=retained_work_members(a.run,('v1.o','v2.o'));metadata=[]
 for name in ('v1.o','v2.o'):
  assert restored[name]==gzip.decompress(retained_blob(provider,name+'.gz'))
  metadata.append(dict(object=name,run=a.run.name,source_run=provider.name,byte_identical=True,scope='original/admitted layout-specific provider'))
 schema=json.loads(raw(a.run,'migration.json'));write('schema',[dict(field=k,value=json.dumps(v,sort_keys=True)) for k,v in schema.items()])
 for suffix,name in (('cases','cases.csv'),('sets','sets.csv'),('state','state.csv'),('effects','effects.csv'),('migrations','migrations.csv')):write(suffix,rows(a.run/'compiled',name))
 for suffix,data in (('results',results),('context',context),('programs',programs),('verifier',verifier),('timings',timings),('measurements',measurements),('trace',trace),('metadata',metadata),('regression',regression)):write(suffix,data)
 print(json.dumps(dict(source_calls=288,full_objects=len(state),full_registrations=len(effects),migration_observations=len(migrations),verifier_records=len(verifier),measurements=measurements),indent=2))
if __name__=='__main__':main()

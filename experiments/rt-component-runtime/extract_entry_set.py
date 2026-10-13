#!/usr/bin/env python3
"""Extract multi-entry preparation, whole-call retirement and native/KVM data."""
import argparse,csv,gzip,json,re,statistics
from pathlib import Path
from extract_loaded_arrivals import raw,rows
from run_minmax import HERE

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 def write(name,data):
  fields=list(dict.fromkeys(k for row in data for k in row));path=a.to/('entry-set-'+name+'.csv')
  with path.open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(data)
  if path.stat().st_size>1000000:raise RuntimeError('extract exceeds 1 MB: '+str(path))
 results=[];contexts=[];programs=[];verifier=[];timings=[];trace=[];measurements=[]
 for run in (a.run,a.regression):
  c=json.loads(raw(run,'context.json'));contexts.extend(dict(run=run.name,field=k,value=json.dumps(v,sort_keys=True)) for k,v in c.items())
  for mode in ('native','compiled'):
   d=run/mode;v=rows(d,'verdict.csv')[0];assert v['failures']=='0'
   assert raw(d,'control.rc').strip()==raw(d,'workload.rc').strip()=='0'
   results.append(dict(run=run.name,mode=mode,control_rc=0,workload_rc=0,**v))
   programs.extend(dict(run=run.name,mode=mode,**r) for r in rows(d,'programs.csv'))
   if run==a.run:
    assert [int(v[k]) for k in ('loaded_entries','closed_entries','rejected_second_entries','publications','source_calls','outer_calls','refusals','reused_failed_entry_fds')]==[26,26,8,9,288,144,88,8]
    for trial in range(8):
     text=raw(d,f'entry-{trial}-1-rejected.log');assert 'unknown opcode ff' in text
     verifier.append(dict(run=run.name,mode=mode,object=f'second entry trial {trial}',verdict='rejected',processed='',limit='',raw_log=f'{d}/entry-{trial}-1-rejected.log.gz',reason='unknown opcode ff'))
    for path in sorted(d.glob('entry-*-loaded-*.log.gz')):
     text=gzip.decompress(path.read_bytes()).decode();match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);assert match
     assert "vm_stat_account') is safe for any args" in text
     verifier.append(dict(run=run.name,mode=mode,object=path.name,verdict='admitted',processed=match[1],limit=match[2],raw_log=str(path),reason='original source body checked'))
    assert len(list(d.glob('entry-*-loaded-*.log.gz')))==26
    for field in ('failed_preparation_ns','complete_preparation_ns','publication_ns','closed_to_publication_ns','retirement_ns','ordinary_entry_ns'):
     values=[int(r[field]) for r in rows(d,'timings.csv') if int(r[field])]
     measurements.append(dict(run=run.name,mode=mode,measure=field,samples=len(values),minimum=min(values),median=statistics.median(values),maximum=max(values),unit='ns'))
     timings.extend(dict(run=run.name,mode=mode,measure=field,ordinal=i,nanoseconds=x) for i,x in enumerate(values))
   if mode=='compiled':
    log=raw(d,'manager-verifier.log');m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert m
    assert rows(d,'manager-admission.csv')[0]['error']=='0'
    verifier.append(dict(run=run.name,mode=mode,object='manager',verdict='admitted',processed=m[1],limit=m[2],raw_log=f'{d}/manager-verifier.log.gz',reason='unchanged stock limits'))
   text=raw(d,'workload.trace');target=raw(d,'trace-target').strip();assert target=='vm_stat_account'
   trace.append(dict(run=run.name,mode=mode,target=target,calls=len(re.findall(r': '+re.escape(target)+r'\b',text)),busybox_calls=len(re.findall(r'^\s*[^\n]*busybox[^\n]*: '+re.escape(target)+r'\b',text,re.M)),lost='LOST' in text))
 for name in ('cases.csv','sets.csv','state.csv','verdict.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name)
 for name,suffix in (('cases.csv','cases'),('sets.csv','sets'),('state.csv','state')):write(suffix,rows(a.run/'compiled',name))
 cases=rows(a.run/'compiled','cases.csv');assert len(cases)==128
 expected=dict(total=101,exec=13,stack=17,data=19)
 for r in cases:
  iteration=int(r['iteration']);trial=int(r['trial']);seed=iteration%7+1
  if iteration%16==1:expected['total']+=trial+2;expected['data']+=trial+2
  expected['total']+=seed;expected['exec' if int(r['entry']) else 'data']+=seed
  assert all(int(r[k])==x for k,x in expected.items())
 state=rows(a.run/'compiled','state.csv');assert all(len(bytes.fromhex(r['complete_mm_storage']))==1216 for r in state)
 for trial in range(8):
  data={r['event']:r['complete_mm_storage'] for r in state if int(r['trial'])==trial}
  assert data['held_before_preparation']==data['failed_candidate_preserves_state']==data['drained_state']
 sets=rows(a.run/'compiled','sets.csv')
 for trial in range(8):
  data={r['event']:r for r in sets if int(r['trial'])==trial};bad=data['second_entry_rejected'];pending=data['new_entry_pending'];done=data['retired_and_reentered']
  assert int(bad['binding'])==int(bad['active']) and int(bad['loaded'])==1 and int(bad['error'])==-22 and int(bad['holder0'])==1
  assert int(pending['binding'])==int(pending['candidate']) and int(pending['loaded'])==2 and int(pending['holder1'])==4
  assert int(done['binding'])==int(done['active']) and int(done['active_loaded'])==2 and int(done['holder0'])==int(done['holder1'])==0
 final=sets[-1];assert all(int(final[k])==0 for k in ('binding','active','active0','active1','candidate','member0','member1','holder0','holder1'))
 previous=HERE.parents[1]/'results/rt-data-arrivals-20261013-03'
 streams=('cases.csv','policy.csv','inflight.csv','effects.csv','effect-verdict.csv','held-state.csv','arrivals.csv','arrival-verdict.csv','storage.csv','storage-verdict.csv','data-scan.csv','data-verdict.csv')
 regression=[]
 for name in streams:
  assert raw(a.regression/'native',name)==raw(a.regression/'compiled',name)==raw(previous/'compiled',name)
  regression.append(dict(run=a.regression.name,stream=name,rows=len(rows(a.regression/'compiled',name)),native_compiled_equal=True,previous_run=previous.name,complete_stream_equal=True))
 diagnostics=[]
 for ordinal,reason in ((1,'C++ hidden struct names; host build, no KVM'),(2,'empty bootstrap binding was open; native setup failed, no compiled guest'),(3,'submitted and kernel program sizes incorrectly required equal; native schedule completed, no compiled guest'),(4,'one diagnostic held source syscall expired during host contention; native failure, no compiled guest'),(5,'64 KiB diagnostic log buffer returned ENOSPC on bounded hold callback; native setup failed, no compiled guest')):
  run=a.run.parent/f'rt-entry-set-20261013-{ordinal:02}';d=run/'native'
  diagnostics.append(dict(run=run.name,reason=reason,control_rc=raw(d,'control.rc').strip() if (d/'control.rc.gz').exists() else 'not run',workload_rc=raw(d,'workload.rc').strip() if (d/'workload.rc.gz').exists() else 'not run',compiled_guest='not run',failures=rows(d,'verdict.csv')[0]['failures'] if (d/'verdict.csv.gz').exists() else 'setup/build'))
 write('results',results);write('context',contexts);write('programs',programs);write('verifier',verifier);write('timings',timings);write('measurements',measurements);write('trace',trace);write('regression',regression);write('diagnostics',diagnostics)
 print(json.dumps(dict(final_state=expected,verifier_records=len(verifier),state_rows=len(state),set_rows=len(sets),measurements=measurements),indent=2))
if __name__=='__main__':main()

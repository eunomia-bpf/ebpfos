#!/usr/bin/env python3
"""Extract full timer-queue state and publication histories from paired KVM."""
import argparse,csv,gzip,io,json,re,statistics,struct
from pathlib import Path
from run_minmax import HERE
from extract_parking_handover import executable

def raw(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
def rows(root,name):return list(csv.DictReader(io.StringIO(raw(root,name))))
def write(name,data):
 data=list(data);assert data
 path=HERE/('hrtimer-group-'+name+'.csv');fields=list(dict.fromkeys(k for r in data for k in r))
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(data)
 assert path.stat().st_size<=1000000,path

def view(text):
 b=bytes.fromhex(text);assert len(b)==360
 a=struct.unpack('<2Q4q30I24q',b)
 return dict(calls=a[0],batches=a[1],update=a[2],query=a[3],expires=a[4],soft_expires=a[5],active=a[6],softirq=a[7],next=a[8],soft_next=a[9],mask=a[10],null_functions=a[11],first=a[12:20],timer_base=a[20:28],queued=a[28:36],clock_expires=a[36:44],offsets=a[44:52],timer_expires=a[52:60])
def valid(v):
 assert 0<=v['active']<=255 and v['softirq'] in (0,1) and v['mask'] in (15,240,255)
 assert 0<=v['next']<=8 and 0<=v['soft_next']<=8 and v['null_functions']==8 and v['expires']==0x111111
 assert v['update']>=0 and v['query']>=0
 assert v['timer_base']==tuple(range(1,9)) and v['clock_expires']==v['timer_expires']
 assert v['first']==tuple(i+1 if (v['active']>>i)&1 else 0 for i in range(8))
 assert v['queued']==tuple((v['active']>>i)&1 for i in range(8))
 if v['softirq']:assert v['soft_expires']==0x222222 and v['soft_next']==8

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);a=p.parse_args()
 checks=[];results=[];timing=[];programs=[];verifier=[];traces=[];decoded=[]
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name),name
  checks.append(dict(check=name,rows=len(rows(a.run/'compiled',name)),result='equal complete native/eBPF history'))
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  verdict=rows(guest,'verdict.csv')[0]
  assert verdict==dict(loads='9',closes='9',publications='9',requests='144',source_update='144',entry_query='144',held_calls='8',refusals='49',rollbacks='8',failures='0'),verdict
  results.append(dict(mode=mode,**verdict))
  cases=rows(guest,'cases.csv');assert len(cases)==144
  prior=0;patterns=set();masks=set();zero=empty=scope_diff=pending=0
  for r in cases:
   v=view(r['owned']);valid(v)
   assert r['result']==r['owned'] and r['before']==r['after']==r['variant']
   assert int(r['calls_before'])==prior and int(r['calls_after'])==prior+2==v['calls'];prior+=2
   patterns.add(int(r['pattern']));masks.add(v['mask']);zero+=v['update']==0;empty+=v['active']==0;pending+=v['softirq'];scope_diff+=v['update']!=v['query']
   if mode=='compiled':decoded.append(dict(iteration=r['iteration'],trial=r['trial'],variant=r['variant'],**{k:json.dumps(x) if isinstance(x,tuple) else x for k,x in v.items()}))
  assert prior==288 and v['batches']==40 and patterns==set(range(8)) and masks=={15,240,255} and min(zero,empty,pending,scope_diff)>0
  states=rows(guest,'ownership.csv');assert len(states)==34 and states[-1]['event']=='removed' and states[-1]['counter']=='288'
  held=rows(guest,'held.csv');assert len(held)==8
  for trial in range(8):
   h=held[trial];assert h['trial']==str(trial) and h['holders']==h['closed']=='1'
   events=[r for r in states if r['trial']==str(trial)]
   assert [r['event'] for r in events]==['held_refuses','partial_rollback','published','retired']
   for r in events:valid(view(r['state']))
   assert events[0]['counter']==h['counter'] and int(events[1]['counter'])==int(h['counter'])+1
   assert events[1]['state']==events[2]['state'] and events[1]['current']!=events[2]['current']
   assert int(events[3]['counter'])==int(events[2]['counter'])+2
  checks.append(dict(check=mode+' queue state and version progression',rows=len(cases),result=f'288 direct entry calls, plus original nested calls; 40 reset batches; {zero} zero-clamped results; {empty} empty queues; {pending} pending-softirq states; {scope_diff} update/query scope differences; all queue first/next/base selectors and expiry fields compared'))
  ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==1
  programs.extend(dict(mode=mode,**r) for r in ps)
  for name,columns in [('timings.csv',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary.csv',('call_ns',))]:
   rr=rows(guest,name);assert len(rr)==(8 if name=='timings.csv' else 128)
   for column in columns:
    values=[int(r[column]) for r in rr];timing.append(dict(mode=mode,operation=column,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
  for path in sorted(guest.glob('*-verifier.log.gz')):
   text=gzip.decompress(path.read_bytes()).decode();matches=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert matches,path
   processed,limit=matches[-1];assert limit=='1000000'
   reader_checks=len(re.findall(r"Func#\d+ \('__ebpfos_read_[^']+'\) is safe for any args",text))
   # Level-one success logging retains the last global verdict only.
   computations=len(re.findall(r"Func#\d+ \('__ebpfos_scalar_computation[^']+'\) is safe for any args",text))
   if path.name.startswith('component-'):assert computations==1,(path,computations)
   verifier.append(dict(mode=mode,program=path.name,processed=processed,limit=limit,named_reader_successes=reader_checks,named_scalar_successes=computations,log_level=1))
  target=raw(guest,'trace-target').strip();trace=raw(guest,'workload.trace')
  events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',s)) for s in trace.splitlines() if not s.startswith('#'))
  assert target in ('hrtimer_update_next_event','__hrtimer_get_next_event') and events>0
  traces.append(dict(mode=mode,target=target,native_kernel_trace_events=events,replaceable_source_members=2,private_busybox_originals_total=13,live_linux_routes_replaced=0))
  for name in ('timings','ordinary'):write(mode+'-'+name,rows(guest,name+'.csv'))
 for name in ('cases','ownership','held'):write(name,rows(a.run/'compiled',name+'.csv'))
 write('states',decoded);write('results',results);write('timings',timing);write('programs',programs);write('verifier',verifier);write('trace',traces)
 context=json.loads(raw(a.run,'context.json'));write('context',[dict(key=k,value=json.dumps(v) if isinstance(v,(dict,list)) else v) for k,v in context.items()])
 baseline=a.run.parent/'rt-fair-group-20261014-03'
 assert executable(gzip.decompress((a.run/'manager.o.gz').read_bytes()))==executable(gzip.decompress((baseline/'manager.o.gz').read_bytes()))
 checks.append(dict(check='existing compiled runtime',rows=len(executable(gzip.decompress((a.run/'manager.o.gz').read_bytes()))),result='all executable sections unchanged from passing fair-scheduler runtime'))
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)];assert contracts[0]==contracts[1]
 write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)])
 for v in (1,2):
  full=raw(a.run,f'component{v}.ll');source=raw(a.run,f'v{v}.ll')
  for member in ('hrtimer_update_next_event','__hrtimer_get_next_event'):
   definitions=[s for s in full.splitlines() if s.startswith('define ') and '@v'+str(v)+'_'+member+'(' in s]
   assert len(definitions)==1 and 'internal ' in definitions[0]
   assert sum(' call ' in s and '@v'+str(v)+'_'+member+'(' in s for s in full.splitlines())==1
   assert any(s.startswith('define ') and '@v'+str(v)+'_'+member+'(' in s for s in source.splitlines())
  assert ' asm ' not in source and 'hrtimer_bases_first' in full
  assert 'rt_runtime' not in source and 'ebpfos_execution_' not in source
  readers=[line for line in full.splitlines() if line.startswith('define ') and '@__ebpfos_read_' in line]
  assert readers and all('internal ' not in line for line in readers) and 'arg:untrusted' in full
  checks.append(dict(check=f'component{v} direct calls',rows=2,result='both original root bodies and complete helper retained as static subprograms; one direct entry call each plus source nested calls; checked readers stay global; existing assembly lowering; no switching calls in source providers'))
 for name in ('manager.o','v1.o','v2.o','component1.o','component2.o'):
  previous=a.run.parent/'rt-hrtimer-group-20261014-05'
  assert executable(gzip.decompress((previous/(name+'.gz')).read_bytes()))==executable(gzip.decompress((a.run/(name+'.gz')).read_bytes()))
  checks.append(dict(check='diagnostic-only log change '+name,rows=1,result='all executable sections unchanged from ENOSPC full-log attempt; successful load uses compact level-one diagnostics'))
 for v in (1,2):
  full=raw(a.run,f'component{v}.ll')
  computations=[line for line in full.splitlines() if line.startswith('define ') and '@__ebpfos_scalar_computation' in line]
  assert len(computations)==2 and all('internal ' not in line for line in computations)
  assert 'bitmap.word.iteration' in full and 'bitmap_word_bound' in raw(a.run,f'v{v}-optimize.log')
  assert 'context_pointer_selections ' in raw(a.run,f'context-linkage{v}.log')
  checks.append(dict(check=f'component{v} source progress and pointers',rows=2,result='source-proven bitmap width bound; independent memory-free scalar helpers; typed pointer choices use CFG/PHI without pointer masking'))
 assert 'BITMAP_WORD_CONTROLS 22' in raw(a.run,'bitmap_word_progress-test.log') and 'BITMAP_BOUND_HOST 21' in raw(a.run,'bitmap_scan_bounds-test.log')
 assert 'BPF emits no register mask' in raw(a.run,'context-test.log')
 checks.append(dict(check='host bitmap and context controls',rows=44,result='43 existing bitmap controls plus reader/scalar/memory/pointer linkage, pointer PHI and actual BPF instruction selection checks; host diagnostics only'))
 old=json.loads(raw(a.run,'fair-packaging-regression.json'));assert len(old)==2 and all(r['executable_sections_unchanged'] for r in old)
 checks.append(dict(check='preceding fair source packaging',rows=2,result='both preceding component executable sections unchanged under repaired default packager; prior KVM result retained'))
 earlier=a.run.parent/'rt-hrtimer-group-20261014-05'/'native';full_log=raw(earlier,'component-0-verifier.log')
 full_readers=len(re.findall(r"Func#\d+ \('__ebpfos_read_[^']+'\) is safe for any args",full_log));full_scalar=len(re.findall(r"Func#\d+ \('__ebpfos_scalar_computation[^']+'\) is safe for any args",full_log))
 assert full_readers==1 and full_scalar==2 and len(full_log.encode())==16777215
 write('full-log-verifier',[dict(run='rt-hrtimer-group-20261014-05',mode='native',variant=1,processed=648726,limit=1000000,log_level=2,log_bytes=16777215,named_reader_successes=full_readers,named_scalar_successes=full_scalar,load_result='ENOSPC; no program handle or source execution')])
 checks.append(dict(check='verbose first-version global checks',rows=3,result='one reader and two scalar success names retained in rotating full-level log; ENOSPC creates no handle; final compact logs preserve the last scalar name only'))
 write('differential',checks)
 write('selection',[dict(function='hrtimer_update_next_event',wk_id=6327,trace_events=2,own_body='admitted in completed 221458Z',closure='complete in completed WK worklist',native_callees=0,choice='updates hard/soft earliest-event pointer and soft expiry'),dict(function='__hrtimer_get_next_event',wk_id=6328,trace_events=4,own_body='admitted in completed 221458Z',closure='complete in completed WK worklist',native_callees=0,choice='queries hard/soft/all bases on the same live queue state'),dict(function='hrtimer_bases_first',wk_id=6329,trace_events=0,own_body='admitted in completed 221458Z',closure='complete support body',native_callees=0,choice='real source dependency; no extra BusyBox original credited')])
 write('attempts',[dict(run='rt-hrtimer-selection-20261014-01',stage='focused selection and declaration preparation',guests=0,result='two roots plus complete Linux helper; early BPF closure audit refuses original BSF assembly; original-ABI declaration audit preserves it for actual later compiler lowering'),dict(run='rt-hrtimer-group-20261014-01',stage='host controller build',guests=0,result='exact Linux declarations expose C++ bool macro and const whole-record assignment; controller preserves macros and reads observation subobject'),dict(run='rt-hrtimer-group-20261014-02',stage='first KVM source load',guests=1,result='8193-jump rejection at 137712 processed; zero timer entries execute'),dict(run='rt-hrtimer-group-20261014-03',stage='independent scalar context',guests=1,result='outlining only still reaches 8193 jumps at 179925 processed; zero timer entries execute'),dict(run='rt-hrtimer-group-20261014-04',stage='source bitmap progress',guests=1,result='width-bound clears jump stop; pointer/NULL select becomes pointer mask and rejects at 214827 processed; zero timer entries execute'),dict(run='rt-hrtimer-group-20261014-05',stage='late pointer CFG',guests=1,result='source verification finishes at 648726 processed; rotating 16MiB level-two log fills and load returns ENOSPC, no timer entries execute'),dict(run=a.run.name,stage='paired differential',guests=2,result='native/eBPF zero failures')])
 print(json.dumps(dict(comparisons=len(checks),results=results,timing=timing),indent=2))
if __name__=='__main__':main()

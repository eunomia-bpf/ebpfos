#!/usr/bin/env python3
"""Extract full segmented-list state and publication histories from paired KVM."""
import argparse,csv,gzip,io,json,re,statistics,struct
from pathlib import Path
from run_minmax import HERE
from extract_parking_handover import executable

def raw(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
def rows(root,name):return list(csv.DictReader(io.StringIO(raw(root,name))))
def write(name,data):
 data=list(data);assert data
 path=HERE/('segcblist-group-'+name+'.csv');fields=list(dict.fromkeys(k for r in data for k in r))
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(data)
 assert path.stat().st_size<=1000000,path

def view(text):
 b=bytes.fromhex(text);assert len(b)==160
 a=struct.unpack('<6Q5q17I4x',b)
 return dict(calls=a[0],batches=a[1],seq=a[2:6],lengths=a[6:10],total=a[10],tails=a[11:15],head=a[15],next=a[16:24],null_functions=a[24],flags=a[25],accelerated=a[26],ready=a[27])
def valid(v):
 assert v['total'] in (0,8) and sum(v['lengths'])==v['total']
 assert min(v['lengths'])>=0
 assert tuple(sum(v['lengths'][:i+1]) for i in range(4))==v['tails']
 assert v['head']==(1 if v['total'] else 0)
 assert v['next']==(2,3,4,5,6,7,8,0) and v['null_functions']==8 and v['flags']==v['ready']==1

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);a=p.parse_args()
 checks=[];results=[];timing=[];programs=[];verifier=[];traces=[];decoded=[]
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name),name
  checks.append(dict(check=name,rows=len(rows(a.run/'compiled',name)),result='equal complete native/eBPF history'))
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  verdict=rows(guest,'verdict.csv')[0]
  assert verdict==dict(loads='9',closes='9',publications='9',requests='144',source_advance='144',source_accelerate='144',held_calls='8',refusals='49',rollbacks='8',failures='0'),verdict
  results.append(dict(mode=mode,**verdict))
  cases=rows(guest,'cases.csv');assert len(cases)==144
  prior=0;returns=set();patterns=set();wrapped=0;empty=0
  for r in cases:
   v=view(r['owned']);valid(v)
   assert r['result']==r['owned'] and r['before']==r['after']==r['variant']
   assert int(r['calls_before'])==prior and int(r['calls_after'])==prior+2==v['calls'];prior+=2
   returns.add(v['accelerated']);patterns.add(int(r['pattern']));empty+=not v['total']
   wrapped+=int(r['advance'])<int(r['base']) or int(r['accelerate'])<int(r['base'])
   if mode=='compiled':decoded.append(dict(iteration=r['iteration'],trial=r['trial'],variant=r['variant'],**{k:json.dumps(x) if isinstance(x,tuple) else x for k,x in v.items()}))
  assert prior==288 and v['batches']==40 and patterns=={0,1,2,3} and returns=={0,1} and wrapped>0 and empty>0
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
  checks.append(dict(check=mode+' list and version progression',rows=len(cases),result=f'288 calls; 40 reset batches; all segment lengths/tails/order and sequence values compared; {empty} empty results; {wrapped} wrapped-sequence requests; eight half-complete calls and rollbacks'))
  ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==1
  programs.extend(dict(mode=mode,**r) for r in ps)
  for name,columns in [('timings.csv',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary.csv',('call_ns',))]:
   rr=rows(guest,name);assert len(rr)==(8 if name=='timings.csv' else 128)
   for column in columns:
    values=[int(r[column]) for r in rr];timing.append(dict(mode=mode,operation=column,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
  for path in sorted(guest.glob('*-verifier.log.gz')):
   text=gzip.decompress(path.read_bytes()).decode();matches=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert matches,path
   processed,limit=matches[-1];assert limit=='1000000'
   reader_checks=len(re.findall(r"Func#\d+ \('__ebpfos_read_64_a8_volatile'\) is safe for any args",text))
   if path.name.startswith('component-'):assert reader_checks==1,(path,reader_checks)
   verifier.append(dict(mode=mode,program=path.name,processed=processed,limit=limit,independent_reader_checks=reader_checks))
  target=raw(guest,'trace-target').strip();trace=raw(guest,'workload.trace')
  events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',s)) for s in trace.splitlines() if not s.startswith('#'))
  assert target in ('rcu_segcblist_advance','rcu_segcblist_accelerate') and events>0
  traces.append(dict(mode=mode,target=target,native_kernel_trace_events=events,replaceable_source_members=2,private_busybox_originals_total=9,live_linux_routes_replaced=0))
  for name in ('timings','ordinary'):write(mode+'-'+name,rows(guest,name+'.csv'))
 for name in ('cases','ownership','held'):write(name,rows(a.run/'compiled',name+'.csv'))
 write('states',decoded);write('results',results);write('timings',timing);write('programs',programs);write('verifier',verifier);write('trace',traces)
 context=json.loads(raw(a.run,'context.json'));write('context',[dict(key=k,value=json.dumps(v) if isinstance(v,(dict,list)) else v) for k,v in context.items()])
 baseline=a.run.parent/'rt-chacha-group-20261014-05'
 assert executable(gzip.decompress((a.run/'manager.o.gz').read_bytes()))==executable(gzip.decompress((baseline/'manager.o.gz').read_bytes()))
 checks.append(dict(check='existing compiled runtime',rows=len(executable(gzip.decompress((a.run/'manager.o.gz').read_bytes()))),result='all executable sections unchanged from passing ChaCha group runtime'))
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)];assert contracts[0]==contracts[1]
 write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)])
 for name in ('manager.o','v1.o','v2.o'):
  left=gzip.decompress((a.run.parent/'rt-segcblist-group-20261014-02'/(name+'.gz')).read_bytes());right=gzip.decompress((a.run/(name+'.gz')).read_bytes())
  assert executable(left)==executable(right),name
  checks.append(dict(check='rejected baseline '+name,rows=len(executable(right)),result='unchanged complete source provider/runtime executable sections; only context packaging repaired'))
 for v in (1,2):
  full=raw(a.run,f'component{v}.ll');source=raw(a.run,f'v{v}.ll')
  for member in ('rcu_segcblist_advance','rcu_segcblist_accelerate'):
   definitions=[s for s in full.splitlines() if s.startswith('define ') and '@v'+str(v)+'_'+member+'(' in s]
   assert len(definitions)==1 and 'internal ' in definitions[0]
   assert sum(' call ' in s and '@v'+str(v)+'_'+member+'(' in s for s in full.splitlines())==1
   assert any(s.startswith('define ') and '@v'+str(v)+'_'+member+'(' in s for s in source.splitlines())
  assert 'rt_runtime' not in source and 'ebpfos_execution_' not in source
  readers=[line for line in full.splitlines() if line.startswith('define ') and '@__ebpfos_read_' in line]
  assert readers and all('internal ' not in line for line in readers) and 'arg:untrusted' in full
  checks.append(dict(check=f'component{v} direct calls',rows=2,result='both original Linux bodies retained as static subprograms; one direct call each; checked readers remain global with untrusted BTF tags; no runtime switching calls in source providers'))
 assert 'PASS: source member internal; checked reader global;' in raw(a.run,'context-test.log')
 checks.append(dict(check='context packager regression',rows=1,result='host check preserves independent reader, source member, untrusted debug tag, volatile read and exported data'))
 write('differential',checks)
 write('selection',[dict(function='rcu_segcblist_advance',wk_id=5931,trace_events=6,own_body='admitted in completed 184705Z',closure='complete in completed WK worklist',native_callees=0,choice='exported RCU segment advancement and live tail pointers'),dict(function='rcu_segcblist_accelerate',wk_id=5932,trace_events=16,own_body='admitted in completed 184705Z',closure='complete in completed WK worklist',native_callees=0,choice='exported RCU pending segment scheduling on the same owned list')])
 write('attempts',[dict(run='rt-segcblist-selection-20261014-01',stage='focused source selection',guests=0,result='two original prepared units; length-moving helper already inlined; no whole-image compilation'),dict(run='rt-segcblist-group-20261014-01',stage='host entry build',guests=0,result='generated BTF header caught assumed atomic len; matching kernel uses plain long; corrected two fixture accesses'),dict(run='rt-segcblist-group-20261014-02',stage='first KVM static reader load',guests=1,result='EACCES at 180 processed instructions: reloaded tail is scalar; zero source executions'),dict(run='rt-segcblist-group-20261014-03',stage='current type-pass diagnostic',guests=1,result='same EACCES at 180; newer type pass does not repair lost static reader argument contract'),dict(run='rt-segcblist-group-20261014-04',stage='host runner build',guests=0,result='build tuple gained an unintended third item while adding context tool; corrected before KVM'),dict(run=a.run.name,stage='paired differential',guests=2,result='native/eBPF zero failures')])
 print(json.dumps(dict(comparisons=len(checks),results=results,timing=timing),indent=2))
if __name__=='__main__':main()

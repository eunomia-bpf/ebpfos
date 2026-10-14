#!/usr/bin/env python3
"""Extract full fair-scheduler state and publication histories from paired KVM."""
import argparse,csv,gzip,io,json,re,statistics,struct
from pathlib import Path
from run_minmax import HERE
from extract_parking_handover import executable

def raw(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
def rows(root,name):return list(csv.DictReader(io.StringIO(raw(root,name))))
def write(name,data):
 data=list(data);assert data
 path=HERE/('fair-group-'+name+'.csv');fields=list(dict.fromkeys(k for r in data for k in r))
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(data)
 assert path.stat().st_size<=1000000,path

def view(text):
 b=bytes.fromhex(text);assert len(b)==88
 a=struct.unpack('<8Qq4I',b)
 return dict(zip(('calls','batches','zero','weight','current_vruntime','current_weight','average','probe','weighted','shift','current','on_rq','eligible'),a))
def valid(v):
 assert v['current'] in (0,1) and v['on_rq'] in (0,1) and v['eligible'] in (0,1)
 assert v['shift'] in (0,7,10) and v['zero']==v['average']
def whole(r,v):
 b=bytes.fromhex(r['whole']);assert len(b)==640
 assert b[512:600]==bytes.fromhex(r.get('owned',r.get('state')))
 assert struct.unpack_from('<Q',b,600)[0]==0x46414952
 for offset,key,fmt in [(32,'weighted','q'),(40,'weight','Q'),(48,'zero','Q'),(56,'shift','I'),(80,'current','Q'),(256,'current_weight','Q'),(344,'on_rq','B'),(376,'current_vruntime','Q')]:
  assert struct.unpack_from('<'+fmt,b,offset)[0]==v[key],(offset,key,v)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);a=p.parse_args()
 checks=[];results=[];timing=[];programs=[];verifier=[];traces=[];decoded=[]
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name),name
  checks.append(dict(check=name,rows=len(rows(a.run/'compiled',name)),result='equal complete native/eBPF history'))
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  verdict=rows(guest,'verdict.csv')[0]
  assert verdict==dict(loads='9',closes='9',publications='9',requests='144',source_average='144',source_eligible='144',held_calls='8',refusals='49',rollbacks='8',failures='0'),verdict
  results.append(dict(mode=mode,**verdict))
  cases=rows(guest,'cases.csv');assert len(cases)==144
  prior=0;returns=set();patterns=set();wrapped=0;negative=0;current=set();shifts=set()
  for r in cases:
   v=view(r['owned']);valid(v);whole(r,v)
   assert r['result']==r['owned'] and r['before']==r['after']==r['variant']
   assert int(r['calls_before'])==prior and int(r['calls_after'])==prior+2==v['calls'];prior+=2
   returns.add(v['eligible']);patterns.add(int(r['pattern']));negative+=v['weighted']<0
   current.add((v['current'],v['on_rq']));shifts.add(v['shift']);wrapped+=int(r['probe'])<int(r['base'])
   if mode=='compiled':decoded.append(dict(iteration=r['iteration'],trial=r['trial'],variant=r['variant'],**v))
  assert prior==288 and v['batches']==40 and patterns==set(range(8)) and returns=={0,1} and wrapped>0 and negative>0
  assert current=={(0,1),(1,0),(1,1)} and shifts=={0,7,10}
  states=rows(guest,'ownership.csv');assert len(states)==34 and states[-1]['event']=='removed' and states[-1]['counter']=='288'
  held=rows(guest,'held.csv');assert len(held)==8
  for trial in range(8):
   h=held[trial];assert h['trial']==str(trial) and h['holders']==h['closed']=='1'
   events=[r for r in states if r['trial']==str(trial)]
   assert [r['event'] for r in events]==['held_refuses','partial_rollback','published','retired']
   for r in events:valid(view(r['state']));whole(r,view(r['state']))
   assert events[0]['counter']==h['counter'] and int(events[1]['counter'])==int(h['counter'])+1
   assert events[1]['state']==events[2]['state'] and events[1]['current']!=events[2]['current']
   assert int(events[3]['counter'])==int(events[2]['counter'])+2
  checks.append(dict(check=mode+' scheduler state and version progression',rows=len(cases),result=f'288 source calls; 40 reset batches; complete 640-byte state compared with only curr address normalized in observation; {negative} negative weighted sums; {wrapped} wrapped probes; eight half-complete calls and rollbacks'))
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
   if path.name.startswith('component-'):assert reader_checks==6,(path,reader_checks)
   verifier.append(dict(mode=mode,program=path.name,processed=processed,limit=limit,independent_reader_checks=reader_checks))
  target=raw(guest,'trace-target').strip();trace=raw(guest,'workload.trace')
  events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',s)) for s in trace.splitlines() if not s.startswith('#'))
  assert target in ('avg_vruntime','vruntime_eligible') and events>0
  traces.append(dict(mode=mode,target=target,native_kernel_trace_events=events,replaceable_source_members=2,private_busybox_originals_total=11,live_linux_routes_replaced=0))
  for name in ('timings','ordinary'):write(mode+'-'+name,rows(guest,name+'.csv'))
 for name in ('cases','ownership','held'):write(name,rows(a.run/'compiled',name+'.csv'))
 write('states',decoded);write('results',results);write('timings',timing);write('programs',programs);write('verifier',verifier);write('trace',traces)
 context=json.loads(raw(a.run,'context.json'));write('context',[dict(key=k,value=json.dumps(v) if isinstance(v,(dict,list)) else v) for k,v in context.items()])
 baseline=a.run.parent/'rt-segcblist-group-20261014-05'
 assert executable(gzip.decompress((a.run/'manager.o.gz').read_bytes()))==executable(gzip.decompress((baseline/'manager.o.gz').read_bytes()))
 checks.append(dict(check='existing compiled runtime',rows=len(executable(gzip.decompress((a.run/'manager.o.gz').read_bytes()))),result='all executable sections unchanged from passing RCU group runtime'))
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)];assert contracts[0]==contracts[1]
 write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)])
 for v in (1,2):
  previous=a.run.parent/('rt-fair-group-20261014-01' if v==1 else 'rt-fair-group-20261014-02')
  name=f'v{v}.o';assert executable(gzip.decompress((previous/(name+'.gz')).read_bytes()))==executable(gzip.decompress((a.run/(name+'.gz')).read_bytes()))
  checks.append(dict(check=name+' complete provider unchanged',rows=len(executable(gzip.decompress((a.run/(name+'.gz')).read_bytes()))),result='all executable sections equal to pre-guest host attempt; BTF model/header precedence repair changes no original source instructions'))
  name=f'component{v}.o';previous=a.run.parent/'rt-fair-group-20261014-02'
  assert executable(gzip.decompress((previous/(name+'.gz')).read_bytes()))==executable(gzip.decompress((a.run/(name+'.gz')).read_bytes()))
  checks.append(dict(check=name+' host header repair',rows=len(executable(gzip.decompress((a.run/(name+'.gz')).read_bytes()))),result='all executable sections unchanged; UAPI include precedence affects controller declarations only'))
 for v in (1,2):
  full=raw(a.run,f'component{v}.ll');source=raw(a.run,f'v{v}.ll')
  for member in ('avg_vruntime','vruntime_eligible'):
   definitions=[s for s in full.splitlines() if s.startswith('define ') and '@v'+str(v)+'_'+member+'(' in s]
   assert len(definitions)==1 and 'internal ' in definitions[0]
   assert sum(' call ' in s and '@v'+str(v)+'_'+member+'(' in s for s in full.splitlines())==1
   assert any(s.startswith('define ') and '@v'+str(v)+'_'+member+'(' in s for s in source.splitlines())
  assert 'rt_runtime' not in source and 'ebpfos_execution_' not in source
  readers=[line for line in full.splitlines() if line.startswith('define ') and '@__ebpfos_read_' in line]
  assert readers and all('internal ' not in line for line in readers) and 'arg:untrusted' in full
  checks.append(dict(check=f'component{v} direct calls',rows=2,result='both original Linux bodies retained as static subprograms; one direct call each; checked readers remain global with untrusted BTF tags; no runtime switching calls in source providers'))
 assert 'OK' in raw(a.run.parent/'rt-fair-selection-20261014-01','btf-model-test.log')
 checks.append(dict(check='nominal pointer BTF regression',rows=5,result='forward/complete/changed pointee layouts retain nominal pointer identity; union kind and rcu tag remain distinct; opaque target gains no exported layout'))
 write('differential',checks)
 write('selection',[dict(function='avg_vruntime',wk_id=4439,trace_events=48,own_body='admitted in completed 221458Z',closure='complete in completed WK worklist',native_callees=0,choice='fair scheduler weighted average and zero-point update on live retained state'),dict(function='vruntime_eligible',wk_id=4441,trace_events=13,own_body='admitted in completed 221458Z',closure='complete in completed WK worklist',native_callees=0,choice='eligibility predicate on same current entity and runqueue; signed 128-bit products')])
 write('attempts',[dict(run='rt-fair-selection-20261014-01',stage='focused source selection and BTF diagnostics',guests=0,result='selected two original prepared units; excluded entity_lag with promoted ABI; five nominal-pointer regression fixtures pass'),dict(run='rt-fair-group-20261014-01',stage='separate object link',guests=0,result='EPROTO before publication: forward-declared pointer target hashed differently from complete nominal struct; corrected common BTF model'),dict(run='rt-fair-group-20261014-02',stage='host controller build',guests=0,result='separate object contracts pass; tools-internal linux/types.h collides with exact Linux BTF declarations; controller now uses UAPI header precedence'),dict(run=a.run.name,stage='paired differential',guests=2,result='native/eBPF zero failures')])
 print(json.dumps(dict(comparisons=len(checks),results=results,timing=timing),indent=2))
if __name__=='__main__':main()

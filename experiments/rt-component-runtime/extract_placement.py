#!/usr/bin/env python3
"""Extract complete placement states, shared settings and in-flight publication."""
import argparse,csv,gzip,io,json,re,statistics,struct
from pathlib import Path
from run_minmax import HERE
from extract_hrtimer import raw,rows
from extract_parking_handover import executable

def write(name,data):
 data=list(data);assert data
 path=HERE/('placement-group-'+name+'.csv');fields=list(dict.fromkeys(k for r in data for k in r))
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(data)
 assert path.stat().st_size<=1000000,path

def view(text):
 b=bytes.fromhex(text);assert len(b)==160
 a=struct.unpack('<8Qq5Qq9I4x',b)
 names=('calls','batches','zero','weight','current_vruntime','current_weight','average','probe','weighted','placed_vruntime','deadline','slice','inv_weight','config','lag','shift','current','on_rq','eligible','flags','relative','custom','features','queued')
 return dict(zip(names,a))

def whole(text,v,context):
 b=bytes.fromhex(text);assert len(b)==1216;e=bytearray(1216)
 def put(at,fmt,value):struct.pack_into('<'+fmt,e,at,value)
 put(1184,'Q',0x504c4143)
 if v['calls']:
  base,pattern=context
  put(16,'I',v['queued']+bool(v['current'] and v['on_rq']));put(32,'q',v['weighted']);put(40,'Q',v['weight']);put(48,'Q',v['zero']);put(56,'I',v['shift'])
  put(64,'Q',v['queued']);put(72,'Q',v['queued']);put(80,'Q',v['current'])
  put(256,'Q',1<<18 if pattern==5 else 1<<22 if pattern>=4 else 1<<20);put(264,'I',v['inv_weight']);put(296,'Q',v['deadline']);put(346,'B',v['relative']);put(347,'B',v['custom']);put(376,'Q',v['placed_vruntime']);put(384,'q',v['lag']);put(400,'Q',v['slice'])
  put(512,'Q',v['current_weight']);put(600,'B',v['on_rq']);put(632,'Q',v['current_vruntime']);put(656,'Q',7000)
  put(768,'Q',1<<19);put(784,'Q',1);put(888,'Q',(base+13)&((1<<64)-1))
  packed=struct.pack('<8Qq5Qq9I4x',*[v[n] for n in ('calls','batches','zero','weight','current_vruntime','current_weight','average','probe','weighted','placed_vruntime','deadline','slice','inv_weight','config','lag','shift','current','on_rq','eligible','flags','relative','custom','features','queued')]);e[1024:1184]=packed
 assert b==e,[(i,x,y) for i,(x,y) in enumerate(zip(b,e)) if x!=y][:12]

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);a=p.parse_args();checks=[];results=[];timings=[];programs=[];verifier=[];traces=[];allmaps=[];decoded=[]
 def check(name,n,result):checks.append(dict(check=name,rows=n,result=result))
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name),name
  check(name,len(rows(a.run/'compiled',name)),'equal complete native/eBPF history')
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  verdict=rows(guest,'verdict.csv')[0];assert verdict==dict(loads='9',closes='9',publications='9',requests='144',source_average='144',source_placement='144',source_eligible='144',held_calls='8',refusals='49',rollbacks='8',failures='0'),verdict
  results.append(dict(mode=mode,**verdict));cases=rows(guest,'cases.csv');assert len(cases)==144
  prior=0;config=700000;features=467782623;context=None;contexts={0:None};branches=dict(zero_moves=0,weighted_targets=0,relative_retained=0,custom_slice=0,initial_flag=0);eligible=set();patterns=set()
  for r in cases:
   v=view(r['owned']);assert r['result']==r['owned'] and r['before']==r['after']==r['variant'];assert int(r['calls_before'])==prior and int(r['calls_after'])==v['calls']==prior+3
   if r['reset']=='1':
    context=(int(r['base']),int(r['pattern']));features=(features&~7)|[7,6,5,3,1,7,0,7][context[1]];patterns.add(context[1])
   config+=int(r['feed']);assert v['config']==config and v['features']==features and v['lag']==int(r['feed'])*1000
   assert max(v[k] for k in ('current','on_rq','eligible','relative','custom','queued'))<=1 and v['shift'] in (0,7,10)
   whole(r['whole'],v,context)
   for counter in range(prior+1,prior+4):contexts[counter]=context
   prior+=3;branches['zero_moves']+=v['zero']!=v['average'];branches['weighted_targets']+=context[1]>=4;assert v['inv_weight']==0;branches['relative_retained']+=v['relative'];branches['custom_slice']+=v['custom'];branches['initial_flag']+=v['flags']!=0;eligible.add(v['eligible'])
   if mode=='compiled':decoded.append(dict(iteration=r['iteration'],trial=r['trial'],variant=r['variant'],**v))
  assert prior==432 and v['batches']==40 and patterns==set(range(8)) and eligible=={0,1} and all(branches.values())
  check(mode+' complete source states',len(cases),'432 direct entry calls plus original nested average calls; every normalized state byte reconstructed; continuous settings from all accepted feeds; '+json.dumps(branches))
  states=rows(guest,'ownership.csv');assert len(states)==34 and states[-1]['event']=='removed' and states[-1]['counter']=='432'
  for s in states:
   v=view(s['state']);assert int(s['counter'])==v['calls'];whole(s['whole'],v,contexts[v['calls']])
  held=rows(guest,'held.csv');assert len(held)==8
  for trial in range(8):
   h=held[trial];assert h['holders']==h['closed']=='1';e=[r for r in states if r['trial']==str(trial)];assert [r['event'] for r in e]==['held_refuses','partial_rollback','published','retired'];assert e[0]['counter']==h['counter'] and int(e[1]['counter'])==int(h['counter'])+2 and e[1]['state']==e[2]['state'] and e[1]['current']!=e[2]['current'] and int(e[3]['counter'])==int(e[2]['counter'])+3
  check(mode+' in-flight replacement',8,'old average/placement/eligibility stay in one version; partial registration reverses before retry; completed state survives')
  maps=rows(guest,'shared-maps.csv');assert len(maps)==36
  sections={r['section'] for r in maps};assert sections=={'.data','.data..read_mostly','.data.placement','.data.placement.hold'}
  for section in sections:
   mm=[r for r in maps if r['section']==section];assert len(mm)==9 and len({r['map_id'] for r in mm})==1
   assert {int(r['bytes']) for r in mm}=={1216 if section=='.data.placement' else 24 if section=='.data.placement.hold' else 4}
  allmaps.extend(dict(mode=mode,**r) for r in maps);check(mode+' retained global allocations',len(maps),'same four actual writable map IDs across all nine loads; immutable data stays private')
  ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==1;programs.extend(dict(mode=mode,**r) for r in ps)
  for path in sorted(guest.glob('*-verifier.log.gz')):
   text=gzip.decompress(path.read_bytes()).decode();matches=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert matches,path
   processed,limit=matches[-1];assert limit=='1000000';verifier.append(dict(mode=mode,program=path.name,processed=processed,limit=limit,log_level=1))
  for name,columns in [('timings',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary',('call_ns',))]:
   rr=rows(guest,name+'.csv');assert len(rr)==(128 if name=='ordinary' else 8)
   for col in columns:
    values=[int(r[col]) for r in rr];timings.append(dict(mode=mode,operation=col,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
   write(mode+'-'+name,rr)
  target=raw(guest,'trace-target').strip();text=raw(guest,'workload.trace');events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',line)) for line in text.splitlines() if not line.startswith('#'));assert target=='place_entity' and events>0;traces.append(dict(mode=mode,target=target,native_kernel_trace_events=events,private_busybox_originals=14,live_linux_routes_replaced=0))
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)];assert contracts[0]==contracts[1]
 versions=json.loads(contracts[0]['type_versions']);assert len([k for k in versions if k.startswith('section:')])==4
 check('shared BTF section contracts',4,'same actual field names, types, offsets and extents in both variants, including scalar source globals')
 for v in (1,2):
  text=raw(a.run,f'component{v}.ll')
  for member in ('avg_vruntime','vruntime_eligible','place_entity'):
   name=f'@v{v}_{member}';definitions=[l for l in text.splitlines() if l.startswith('define ') and (name+'(' in l or name+'.implementation(' in l)];assert definitions and all('internal ' in l for l in definitions)
  assert '@sysctl_sched_base_slice =' in text and '@sysctl_sched_features =' in text and f'@v{v}_sysctl_sched_base_slice =' not in text
  check('complete source variant '+str(v),3,'all original bodies static in the actual entry context; original mutable global names retained')
 host=json.loads(raw(a.run,'host-shared-data.log').splitlines()[-1]);assert host['default_namespace_checked'] and host['initializer_change_compatible'] and host['same_size_reorder_distinguished'] and host['same_size_signedness_distinguished'] and host['missing_section_refused'] and host['repeated_option_refused']
 check('version and actual section host controls',11 if host['unchanged_default'] else 10,('default namespace bitcode unchanged; ' if host['unchanged_default'] else 'default namespace checked; ')+' compatible initializer changes, distinct same-size field orders and signedness, missing section and repeated option refusals; host diagnostics only')
 selected=[]
 for cohort in ('completed','open'):
  records=json.loads(raw(a.run,cohort+'-selection.json'));assert len(records)==3 and all(r['admitted'] and r['closure_complete'] and r['global_root_verified'] for r in records)
  selected.extend(dict(cohort=cohort,function=r['function'],id=r['id'],own_body_admitted=r['admitted'],closure_complete=r['closure_complete'],input_ir_hash=r['input_ir_hash']) for r in records)
 check('WK admission selection',6,'all three names have actual completed and open-boundary named admission and closure evidence; RT adds no WK admission')
 failed=a.run.parent/'rt-placement-group-20261014-02';bad=rows(failed/'compiled','cases.csv');good=rows(failed/'native','cases.csv');assert len(bad)==len(good)==144
 mismatch=[]
 for x,y in zip(good,bad):
  if view(x['owned'])['config']!=view(y['owned'])['config']:mismatch.append(dict(iteration=x['iteration'],trial=x['trial'],native_config=view(x['owned'])['config'],compiled_config=view(y['owned'])['config']))
 assert mismatch and rows(failed/'compiled','verdict.csv')[0]['failures']=='8' and rows(failed/'native','verdict.csv')[0]['failures']=='0'
 check('retained settings counterexample',len(mismatch),'unshared source globals reset on eight switches; native completion passes, compiled completion reports eight failures')
 baseline=a.run.parent/'rt-fair-group-20261014-03';assert executable(gzip.decompress((a.run/'manager.o.gz').read_bytes()))==executable(gzip.decompress((baseline/'manager.o.gz').read_bytes()));check('existing compiled runtime',1,'all manager executable sections unchanged from preceding passing scheduler group')
 for name in ('cases','ownership','held'):write(name,rows(a.run/'compiled',name+'.csv'))
 write('states',decoded);write('settings-counterexample',mismatch);write('results',results);write('programs',programs);write('shared-maps',allmaps);write('verifier',verifier);write('timings',timings);write('trace',traces);write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)]);write('selection',selected);write('host-shared-data',[host]);write('differential',checks)
 context=json.loads(raw(a.run,'context.json'));write('context',[dict(key=k,value=json.dumps(v) if isinstance(v,(list,dict)) else v) for k,v in context.items()]);write('attempts',[dict(run='rt-placement-selection-20261014-01',guests=0,result='four source candidates inspected; entity_lag exposes projected arguments and is outside the selected three-member group'),dict(run='rt-placement-group-20261014-01',guests=0,result='weak zero scalar lands in BSS, original scalar in data; ordinary ELF linker refuses section mismatch'),dict(run='rt-placement-group-20261014-02',guests=2,result='native passes; compiled settings reset on eight code switches'),dict(run=a.run.name,guests=2,result='shared global allocations and section type versions preserve settings and all source states')])
 print(json.dumps(dict(comparisons=len(checks),results=results,timings=timings),indent=2))
if __name__=='__main__':main()

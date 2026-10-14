#!/usr/bin/env python3
"""Compare complete placement migrations and retained Linux settings in paired KVM."""
import argparse,csv,gzip,json,re,statistics
from pathlib import Path
from run_minmax import HERE
from extract_placement import raw,rows,view,whole
from extract_parking_handover import executable

def write(name,data):
 data=list(data);assert data
 fields=list(dict.fromkeys(k for r in data for k in r))
 # Full control-state rows exceed 1 MB together; retain every row in two parts.
 parts=[data] if name!='ownership' else [data[:60],data[60:]]
 for i,part in enumerate(parts):
  path=HERE/('placement-layout-'+name+('-'+str(i+1) if len(parts)>1 else '')+'.csv')
  with path.open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(part)
  assert path.stat().st_size<=1000000,path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',required=True,type=Path);p.add_argument('--regression',required=True,type=Path);p.add_argument('--baseline',type=Path,default=Path('results/rt-placement-group-20261014-03'));a=p.parse_args()
 checks=[];results=[];programs=[];allmaps=[];timings=[];traces=[];verifier=[];decoded=[]
 def check(name,n,result):checks.append(dict(check=name,rows=n,result=result))
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','migrations.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name),name
  check(name,len(rows(a.run/'compiled',name)),'equal complete separate native/eBPF histories')
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  verdict=rows(guest,'verdict.csv')[0];assert verdict==dict(loads='9',closes='9',publications='9',requests='152',source_average='152',source_placement='152',source_eligible='152',held_calls='8',refusals='117',rollbacks='8',failures='0'),verdict
  results.append(dict(run=a.run.name,mode=mode,**verdict));cases=rows(guest,'cases.csv');assert len(cases)==152
  prior=0;config=700000;features=467782623;context=None;contexts={0:None};patterns=set();eligible=set();batches=0
  for r in cases:
   v=view(r['owned']);assert r['result']==r['owned'] and r['before']==r['after']==r['variant']
   assert int(r['calls_before'])==prior and int(r['calls_after'])==v['calls']==prior+3
   if r['reset']=='1':
    context=(int(r['base']),int(r['pattern']));features=(features&~7)|[7,6,5,3,1,7,0,7][context[1]];patterns.add(context[1]);batches+=1
   config+=int(r['feed']);assert v['config']==config and v['features']==features and v['lag']==int(r['feed'])*1000 and v['batches']==batches
   assert max(v[k] for k in ('current','on_rq','eligible','relative','custom','queued'))<=1 and v['shift'] in (0,7,10) and not v['inv_weight']
   whole(r['whole'],v,context)
   for counter in range(prior+1,prior+4):contexts[counter]=context
   prior+=3;eligible.add(v['eligible'])
   if mode=='compiled':decoded.append(dict(iteration=r['iteration'],trial=r['trial'],variant=r['variant'],**v))
  assert prior==456 and batches==40 and patterns==set(range(8)) and eligible=={0,1}
  check(mode+' source states and settings',len(cases),'every 1216-byte normalized state reconstructed; 456 direct entry calls plus original nested averages; both settings preserve current values through copies, cancellation and rollback')
  states=rows(guest,'ownership.csv');migration=rows(guest,'migrations.csv');held=rows(guest,'held.csv');assert len(states)==len(migration)==118 and len(held)==8 and migration[-1]['unchanged_checks']=='56'
  for s,m in zip(states,migration):
   assert s['event']==m['event'] and s['state']==m['old_view' if s['current']=='1' else 'new_view']
   v=view(s['state']);assert int(s['counter'])==v['calls'];whole(s['whole'],v,contexts[v['calls']])
  for trial in range(8):
   e={r['event']:r for r in migration if r['trial']==str(trial)};s={r['event']:r for r in states if r['trial']==str(trial)};h=held[trial]
   assert len(e)==(16 if trial%2 else 13) and h['holders']==h['closed']=='1' and s['held_refuses']['counter']==h['counter']
   for name in ('cancel_copied','failed_publication_copied','publication_copied','published'):
    m=e[name];assert m['completed']==m['expected']=='1' and m['old_view']==m['new_view'] and m['reserved']=='0'
    assert m['old_storage']==m['new_storage'] and m['old_magic']==m['new_magic']==str(0x504c4143)
    v=view(m['old_view']);whole(m['old_storage'],v,contexts[v['calls']])
   for name in ('external_refused','external_aborted'):assert e[name]['completed']=='0'
   for field in ('old_view','new_view','old_storage','new_storage'):
    assert e['external_refused'][field]==e['external_aborted'][field]
   assert s['cancel_begin']['state']==s['cancel_copied']['state']==s['cancel_aborted']['state']==s['external_input_restored']['state']
   assert int(s['cancel_old_updated']['counter'])==int(s['cancel_aborted']['counter'])+3
   assert s['cancel_old_updated']['state']==s['failed_publication_copied']['state']==s['partial_rollback']['state']==s['publication_copied']['state']==s['published']['state']
   assert s['publication_copied']['current']!=s['published']['current'] and int(s['retired']['counter'])==int(s['published']['counter'])+3
   if trial%2:
    assert e['reverse_refused']['completed']=='0' and e['reverse_refused']['reserved']=='7' and e['reverse_input_restored']['reserved']=='0'
    for field in ('old_view','new_view','old_storage','new_storage'):assert e['reverse_refused'][field]==e['reverse_aborted'][field]
  check(mode+' migration and rollback',len(migration),'24 copies; eight genuine external-pointer refusals, four reverse-default refusals, eight cancellations and eight partial registration rollbacks; 56 whole-record no-write/source checks')
  maps=rows(guest,'shared-maps.csv');assert len(maps)==36
  sections={r['section'] for r in maps};assert sections=={'.data','.data..read_mostly','.data.placement.old','.data.placement.new','.data.placement.hold'}
  for section in sections:
   mm=[r for r in maps if r['section']==section];assert len({r['map_id'] for r in mm})==1
   expected=1216 if section.endswith('.old') else 1280 if section.endswith('.new') else 24 if section.endswith('.hold') else 4
   assert {int(r['bytes']) for r in mm}=={expected}
   assert len(mm)==(5 if section.endswith('.old') else 4 if section.endswith('.new') else 9)
  allmaps.extend(dict(mode=mode,**r) for r in maps)
  check(mode+' retained source globals',len(maps),'two distinct owned layout maps; Linux settings and hold allocations keep the same IDs through all nine loads')
  ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==2;programs.extend(dict(mode=mode,**r) for r in ps)
  for path in sorted(guest.glob('*-verifier.log.gz')):
   text=gzip.decompress(path.read_bytes()).decode();matches=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert matches,path
   processed,limit=matches[-1];assert limit=='1000000';verifier.append(dict(mode=mode,program=path.name,processed=processed,limit=limit,log_level=1))
  for name,columns in [('timings',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary',('call_ns',)),('layout-timings',('cancel_copy_ns','failed_copy_ns','publish_copy_ns','closed_to_publication_ns'))]:
   rr=rows(guest,name+'.csv');assert len(rr)==(128 if name=='ordinary' else 8)
   for col in columns:
    values=[int(r[col]) for r in rr];timings.append(dict(mode=mode,operation=name+':'+col,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
   write(mode+'-'+name,rr)
  target=raw(guest,'trace-target').strip();text=raw(guest,'workload.trace');events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',line)) for line in text.splitlines() if not line.startswith('#'));assert target=='place_entity' and events>0
  traces.append(dict(mode=mode,target=target,native_kernel_trace_events=events,private_busybox_originals=14,live_linux_routes_replaced=0))
 plan=json.loads(raw(a.run,'migration.json'));assert plan['old_size']==1216 and plan['new_size']==1280
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)]
 assert contracts[0]['symbol_hash']==contracts[1]['symbol_hash'] and contracts[0]['prototype_hash']==contracts[1]['prototype_hash'] and contracts[0]['layouts_hash']!=contracts[1]['layouts_hash']
 versions=[json.loads(c['type_versions']) for c in contracts]
 assert versions[0]['rt_placement_record']==plan['from'] and versions[1]['rt_placement_record_v2']==plan['to']
 for name in ('.data','.data..read_mostly','.data.placement.hold'):assert versions[0]['section:'+name]==versions[1]['section:'+name]
 check('BTF layouts and retained sections',5,'migration uses actual owned type versions; callable ABI and settings section shapes stay fixed while owned layout changes')
 for v in (1,2):
  name=f'v{v}.o';assert executable(gzip.decompress((a.run/(name+'.gz')).read_bytes()))==executable(gzip.decompress((a.baseline/(name+'.gz')).read_bytes())),name
  text=raw(a.run,f'component{v}.ll')
  for member in ('avg_vruntime','vruntime_eligible','place_entity'):
   name=f'@v{v}_{member}';definition=[l for l in text.splitlines() if l.startswith('define ') and (name+'(' in l or name+'.implementation(' in l)];assert definition and all('internal ' in l for l in definition)
  assert '@sysctl_sched_base_slice =' in text and '@sysctl_sched_features =' in text
  check('original Linux variant '+str(v),3,'all provider executable sections unchanged from passing placement group; all original members static in emitted context')
 host=json.loads(raw(a.run,'host-shared-data.log').splitlines()[-1]);assert host['default_namespace_checked'] and host['initializer_change_compatible'] and host['same_size_reorder_distinguished'] and host['same_size_signedness_distinguished'] and host['missing_section_refused'] and host['repeated_option_refused']
 check('shared data host controls',10,'original namespace and actual section compatibility controls pass; host diagnostics only')
 selected=json.loads(raw(a.baseline,'open-selection.json'));assert len(selected)==3 and all(r['admitted'] and r['closure_complete'] and r['global_root_verified'] for r in selected)
 check('WK open-boundary selection',3,'same three admitted BusyBox originals; no new source admission or live route claimed')
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv'):
  data=raw(a.regression/'native',name);assert data==raw(a.regression/'compiled',name)==raw(a.baseline/'compiled',name),name
  check('code-only regression '+name,len(rows(a.regression/'compiled',name)),'both new guest histories equal the complete preceding passing history')
 for name in ('v1.o','v2.o','component1.o','component2.o','manager.o'):
  assert executable(gzip.decompress((a.regression/(name+'.gz')).read_bytes()))==executable(gzip.decompress((a.baseline/(name+'.gz')).read_bytes())),name
  check('code-only executable '+name,1,'all executable sections unchanged from the preceding passing placement group')
 for mode in ('native','compiled'):
  guest=a.regression/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  results.append(dict(run=a.regression.name,mode=mode,**rows(guest,'verdict.csv')[0]))
  maps=rows(guest,'shared-maps.csv');assert len(maps)==36
  for section in {r['section'] for r in maps}:assert len({r['map_id'] for r in maps if r['section']==section})==1
 for v in (1,2):assert raw(a.regression,f'contract{v}.json')==raw(a.baseline,f'contract{v}.json')
 check('code-only section contracts and map reuse',2,'both exact contracts unchanged; all four mutable allocation IDs retained across nine loads in each new guest')
 write('selection',[dict(function=r['function'],id=r['id'],admitted=r['admitted'],closure_complete=r['closure_complete'],input_ir_hash=r['input_ir_hash']) for r in selected])
 write('migration',[{k:json.dumps(v) if isinstance(v,list) else v for k,v in plan.items()}]);write('references',plan['references']);write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)])
 for name in ('cases','ownership','held','migrations'):write(name,rows(a.run/'compiled',name+'.csv'))
 for name,data in [('states',decoded),('results',results),('programs',programs),('shared-maps',allmaps),('verifier',verifier),('timings',timings),('trace',traces),('differential',checks),('host-shared-data',[host])]:write(name,data)
 context=json.loads(raw(a.run,'context.json'));assert context['layout'];write('context',[dict(key=k,value=json.dumps(v) if isinstance(v,(list,dict)) else v) for k,v in context.items()])
 print(json.dumps(dict(comparisons=len(checks),results=results,timings=timings,migration={k:v for k,v in plan.items() if k!='references'}),indent=2))
if __name__=='__main__':main()

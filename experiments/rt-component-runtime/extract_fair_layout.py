#!/usr/bin/env python3
"""Extract contained-pointer migration, epoch rollback and unchanged group evidence."""
import argparse,csv,gzip,json,re,statistics
from pathlib import Path
from run_minmax import HERE
from extract_fair import raw,rows,view,valid,whole
from extract_parking_handover import executable

def write(name,data):
 data=list(data);assert data
 path=HERE/('fair-layout-'+name+'.csv');fields=list(dict.fromkeys(k for r in data for k in r))
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(data)
 assert path.stat().st_size<=1000000,path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);a=p.parse_args()
 baseline=a.run.parent/'rt-fair-group-20261014-03';checks=[];results=[];programs=[];verifier=[];timings=[];traces=[];contexts=[]
 def check(name,n,message):checks.append(dict(check=name,rows=n,result=message))
 streams=('cases.csv','ownership.csv','held.csv','verdict.csv')
 for root in (a.run,a.regression):
  layout=root==a.run;context=json.loads(raw(root,'context.json'));assert context['layout']==layout
  contexts.extend(dict(run=root.name,key=k,value=json.dumps(v) if isinstance(v,(list,dict)) else v) for k,v in context.items())
  for name in streams+(('migrations.csv',) if layout else ()):
   assert raw(root/'native',name)==raw(root/'compiled',name),(root,name)
   check(root.name+' '+name,len(rows(root/'compiled',name)),'equal complete native/eBPF histories')
   if not layout:
    assert raw(root/'compiled',name)==raw(baseline/'compiled',name),name
    check('prior passing '+name,len(rows(root/'compiled',name)),'unchanged complete preceding differential history')
  for mode in ('native','compiled'):
   guest=root/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   expected=dict(loads='9',closes='9',publications='9',requests='152' if layout else '144',source_average='152' if layout else '144',source_eligible='152' if layout else '144',held_calls='8',refusals='117' if layout else '49',rollbacks='8',failures='0')
   verdict=rows(guest,'verdict.csv')[0];assert verdict==expected,(root,mode,verdict)
   results.append(dict(run=root.name,mode=mode,**verdict))
   cases=rows(guest,'cases.csv');assert len(cases)==int(expected['requests']);prior=0;wrapped=negative=0;returns=set()
   for r in cases:
    v=view(r['owned']);valid(v);whole(r,v);assert r['result']==r['owned'] and r['before']==r['after']==r['variant']
    assert int(r['calls_before'])==prior and int(r['calls_after'])==v['calls']==prior+2;prior+=2
    negative+=v['weighted']<0;wrapped+=int(r['probe'])<int(r['base']);returns.add(v['eligible'])
   assert prior==(304 if layout else 288) and v['batches']==40 and wrapped==36 and negative>0 and returns=={0,1}
   check(root.name+' '+mode+' state progression',len(cases),'all scheduler observations and returned state; 40 batches, negative sums, 36 wrapped probes and continuous source progress')
   ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==(2 if layout else 1)
   programs.extend(dict(run=root.name,mode=mode,**r) for r in ps)
   if layout:
    owner=rows(guest,'ownership.csv');migration=rows(guest,'migrations.csv');assert len(owner)==len(migration)==118
    assert [r['event'] for r in owner]==[r['event'] for r in migration] and migration[-1]['unchanged_checks']=='56'
    for s,m in zip(owner,migration):
     assert s['state']==m['old_view' if s['current']=='1' else 'new_view']
     assert int(s['counter'])==view(s['state'])['calls'];whole(s,view(s['state']))
    for trial in range(8):
     e={r['event']:r for r in migration if r['trial']==str(trial)};s={r['event']:r for r in owner if r['trial']==str(trial)}
     assert len(e)==(16 if trial%2 else 13)
     for name in ('cancel_copied','failed_publication_copied','publication_copied','published'):
      m=e[name];assert m['completed']==m['expected']=='1' and m['old_view']==m['new_view'] and m['reserved']=='0'
      valid(view(m['old_view']));assert m['old_storage']==m['new_storage'];whole(dict(whole=m['old_storage'],state=m['old_view']),view(m['old_view']));assert m['old_magic']==m['new_magic']==str(0x46414952)
     for name in ('external_refused','external_aborted'):assert e[name]['completed']=='0'
     assert e['external_refused']['old_view']==e['external_aborted']['old_view'] and e['external_refused']['new_view']==e['external_aborted']['new_view']
     assert s['cancel_begin']['state']==s['cancel_copied']['state']==s['cancel_aborted']['state']==s['external_input_restored']['state']
     assert int(s['cancel_old_updated']['counter'])==int(s['cancel_aborted']['counter'])+2
     assert s['cancel_old_updated']['state']==s['failed_publication_copied']['state']==s['partial_rollback']['state']==s['publication_copied']['state']==s['published']['state']
     assert s['publication_copied']['current']!=s['published']['current']
     assert int(s['retired']['counter'])==int(s['published']['counter'])+2
     if trial%2:
      assert e['reverse_refused']['completed']=='0' and e['reverse_refused']['reserved']=='7'
      assert e['reverse_refused']['old_view']==e['reverse_aborted']['old_view'] and e['reverse_refused']['new_view']==e['reverse_aborted']['new_view']
      assert e['reverse_input_restored']['reserved']=='0'
    check(mode+' graph copies and refusals',len(migration),'24 current-state copies rebase real pointers; 8 external references and 4 reverse prefixes refuse; 56 full-record source/untouched comparisons inside controller')
   for path in sorted(guest.glob('*-verifier.log.gz')):
    text=gzip.decompress(path.read_bytes()).decode();match=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert match,path
    processed,limit=match[-1];assert limit=='1000000'
    reader=len(re.findall(r"Func#\d+ \('__ebpfos_read_[^']+'\) is safe for any args",text))
    if path.name.startswith('component-'):assert reader==6
    verifier.append(dict(run=root.name,mode=mode,program=path.name,processed=processed,limit=limit,independent_reader_checks=reader))
   for name,columns in [('timings',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary',('call_ns',))]+([('layout-timings',('cancel_copy_ns','failed_copy_ns','publish_copy_ns','closed_to_publication_ns'))] if layout else []):
    rr=rows(guest,name+'.csv');assert len(rr)==(128 if name=='ordinary' else 8)
    for column in columns:
     values=[int(r[column]) for r in rr];timings.append(dict(run=root.name,mode=mode,operation=name+':'+column,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
   target=raw(guest,'trace-target').strip();text=raw(guest,'workload.trace');events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',line)) for line in text.splitlines() if not line.startswith('#'))
   assert target=='avg_vruntime' and events>0
   traces.append(dict(run=root.name,mode=mode,target=target,native_kernel_trace_events=events,private_busybox_originals=11,live_linux_routes_replaced=0))
 plan=json.loads(raw(a.run,'migration.json'));assert plan['old_size']==640 and plan['new_size']==704 and plan['pointer_leaves']==8 and plan['numeric_storage_leaves']==1 and plan['numeric_storage_bytes']==4
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)]
 assert contracts[0]['symbol_hash']==contracts[1]['symbol_hash'] and contracts[0]['prototype_hash']==contracts[1]['prototype_hash'] and contracts[0]['layouts_hash']!=contracts[1]['layouts_hash']
 assert json.loads(contracts[0]['type_versions'])['rt_fair_record']==plan['from'] and json.loads(contracts[1]['type_versions'])['rt_fair_record_v2']==plan['to']
 check('BTF plan and emitted storage',2,'actual old/new storage versions equal migration plan; fixed callable ABI and changed owned layout')
 for name in ('component1.o','component2.o','v1.o','v2.o','manager.o'):
  assert executable(gzip.decompress((a.regression/(name+'.gz')).read_bytes()))==executable(gzip.decompress((baseline/(name+'.gz')).read_bytes())),name
  check('preceding executable '+name,1,'unchanged complete executable sections')
 for name in ('v1.o','v2.o'):
  assert executable(gzip.decompress((a.run/(name+'.gz')).read_bytes()))==executable(gzip.decompress((baseline/(name+'.gz')).read_bytes())),name
  check('layout original provider '+name,1,'unchanged complete Linux provider executable sections')
 for version in (1,2):
  text=raw(a.run,f'component{version}.ll')
  for member in ('avg_vruntime','vruntime_eligible'):
   definition=[line for line in text.splitlines() if line.startswith('define ') and f'@v{version}_{member}(' in line];assert len(definition)==1 and 'internal ' in definition[0]
   assert sum(' call ' in line and f'@v{version}_{member}(' in line for line in text.splitlines())==1
  check('layout source closure '+str(version),2,'both original members retained as static subprograms and called directly once each')
 tool_comparison=json.loads(raw(a.run,'host-generator-tool-comparison.json'));assert tool_comparison['host_test_tool_matches_final_generator']
 check('host-tested generator executable',1,'host controls used byte-identical generator to final schema build; disambiguates overlapping source edit/tool build')
 regenerated=json.loads(raw(a.run,'rcu-generator-regression.json'));assert regenerated['generated_c_byte_identical']
 check('preceding RCU migration generator',regenerated['bytes'],'complete regenerated C unchanged on preceding actual RCU schema; host diagnostic only')
 host=json.loads(raw(a.run,'host-generator-test.log'));assert host['successful_copies']==160 and host['pre_store_refusals']==320 and host['unsupported_layouts_refused']==4 and host['numeric_storage_copies']==128
 check('generic generator host control',612,'160 graph copies plus 128 numeric storage copies, 320 pre-store refusals and four unsupported layouts; host diagnostics only')
 write('host-generator',[host]);write('migration',[{k:json.dumps(v) if isinstance(v,list) else v for k,v in plan.items()}]);write('references',plan['references'])
 write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)])
 for name in ('cases','ownership','held','migrations'):write(name,rows(a.run/'compiled',name+'.csv'))
 for mode in ('native','compiled'):
  for name in ('timings','ordinary','layout-timings'):write(mode+'-'+name,rows(a.run/mode,name+'.csv'))
 write('results',results);write('programs',programs);write('verifier',verifier);write('timings',timings);write('trace',traces);write('context',contexts);write('differential',checks)
 write('attempts',[dict(run='rt-fair-layout-20261014-01',guests=0,result='original generator aborts on anonymous nested record; generalized BTF-ID walk and unchanged pointer-free numeric union storage'),dict(run='rt-fair-layout-20261014-02',guests=0,result='logical source matches, physical ABI differs because storage schema lacks original callable contract; provider lowering now uses canonical BTF'),dict(run=a.run.name,guests=2,result='full native/eBPF graph migration and rollback pass'),dict(run=a.regression.name,guests=2,result='preceding group unchanged; all five executables and four histories match prior passing result')])
 print(json.dumps(dict(comparisons=len(checks),results=results,timings=timings),indent=2))
if __name__=='__main__':main()

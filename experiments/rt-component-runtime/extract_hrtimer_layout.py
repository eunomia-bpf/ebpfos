#!/usr/bin/env python3
"""Check complete timer state, typed graph migration and rollback in paired KVM."""
import argparse,csv,gzip,io,json,re,statistics,struct
from pathlib import Path
from run_minmax import HERE
from extract_hrtimer import raw,rows,view,valid
from extract_parking_handover import executable

def write(name,data):
 data=list(data);assert data
 fields=list(dict.fromkeys(k for r in data for k in r));chunks=[];part=[]
 for row in data:
  probe=io.StringIO();w=csv.DictWriter(probe,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows([*part,row])
  if len(probe.getvalue().encode())>900000 and part:chunks.append(part);part=[]
  part.append(row)
 chunks.append(part)
 for i,chunk in enumerate(chunks):
  path=HERE/('hrtimer-layout-'+name+('-%02d'%(i+1) if len(chunks)>1 else '')+'.csv')
  with path.open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(chunk)
  assert path.stat().st_size<=1000000,path

def whole(text,v,external=False):
 b=bytes.fromhex(text);assert len(b)==1664
 e=bytearray(1664)
 def put(at,fmt,value):struct.pack_into('<'+fmt,e,at,value)
 put(1640,'Q',0x4852544d)
 if v['calls']:
  put(8,'I',v['active']);put(20,'B',v['softirq']);put(24,'q',v['expires']);put(40,'q',v['soft_expires'])
  for at,selector in ((32,v['next']),(48,v['soft_next'])):put(at,'Q',0 if not selector else 640+(selector-1)*80+1)
  for i in range(8):
   base=64+i*64;timer=640+i*80;active=(v['active']>>i)&1
   put(base,'Q',1);put(base+24,'q',v['clock_expires'][i]);put(base+56,'q',v['offsets'][i])
   put(base+40,'Q',timer+1 if active else 0);put(base+48,'Q',timer+1 if active else 0)
   put(timer,'Q',1);put(timer+40,'q',v['timer_expires'][i]);put(timer+48,'Q',base+1)
   put(timer+56,'B',active);put(timer+58,'B',i>=4);put(timer+59,'B',i<4)
  if external:put(640+48,'Q',~0 & ((1<<64)-1))
  # The independent decoder rebuilds the exact 360-byte report too.
  values=(v['calls'],v['batches'],v['update'],v['query'],v['expires'],v['soft_expires'],v['active'],v['softirq'],v['next'],v['soft_next'],v['mask'],v['null_functions'],*v['first'],*v['timer_base'],*v['queued'],*v['clock_expires'],*v['offsets'],*v['timer_expires'])
  struct.pack_into('<2Q4q30I24q',e,1280,*values)
 assert b==e,[(i,x,y) for i,(x,y) in enumerate(zip(b,e)) if x!=y][:20]

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);a=p.parse_args()
 baseline=a.run.parent/'rt-hrtimer-group-20261014-06';checks=[];results=[];programs=[];verifier=[];timings=[];traces=[]
 def check(name,n,result):checks.append(dict(check=name,rows=n,result=result))
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','migrations.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name),name
  check(name,len(rows(a.run/'compiled',name)),'equal complete native/eBPF histories')
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  verdict=rows(guest,'verdict.csv')[0];expected=dict(loads='9',closes='9',publications='9',requests='152',source_update='152',entry_query='152',held_calls='8',refusals='117',rollbacks='8',failures='0');assert verdict==expected,verdict
  results.append(dict(mode=mode,**verdict));cases=rows(guest,'cases.csv');assert len(cases)==152
  prior=0;patterns=set();masks=set();zero=empty=pending=scope_diff=0
  for r in cases:
   v=view(r['owned']);valid(v);whole(r['whole'],v)
   assert r['result']==r['owned'] and r['before']==r['after']==r['variant']
   assert int(r['calls_before'])==prior and int(r['calls_after'])==v['calls']==prior+2;prior+=2
   patterns.add(int(r['pattern']));masks.add(v['mask']);zero+=v['update']==0;empty+=v['active']==0;pending+=v['softirq'];scope_diff+=v['update']!=v['query']
  assert prior==304 and v['batches']==40 and patterns==set(range(8)) and masks=={15,240,255} and min(zero,empty,pending,scope_diff)>0
  check(mode+' complete source states',len(cases),f'304 direct entry calls plus original nested calls; every normalized byte reconstructed independently; 40 batches, {zero} zero results, {empty} empty queues, {pending} pending-softirq states, {scope_diff} scope differences')
  ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==2
  programs.extend(dict(mode=mode,**r) for r in ps)
  owner=rows(guest,'ownership.csv');migration=rows(guest,'migrations.csv');assert len(owner)==len(migration)==118
  assert [r['event'] for r in owner]==[r['event'] for r in migration] and migration[-1]['unchanged_checks']=='56'
  for s,m in zip(owner,migration):
   assert s['state']==m['old_view' if s['current']=='1' else 'new_view'];v=view(s['state']);whole(s['whole'],v,s['event'] in ('external_refused','external_aborted'));assert int(s['counter'])==v['calls']
  for trial in range(8):
   e={r['event']:r for r in migration if r['trial']==str(trial)};s={r['event']:r for r in owner if r['trial']==str(trial)}
   assert len(e)==(16 if trial%2 else 13)
   for name in ('cancel_copied','failed_publication_copied','publication_copied','published'):
    m=e[name];assert m['completed']==m['expected']=='1' and m['old_view']==m['new_view'] and m['reserved']=='0'
    valid(view(m['old_view']));assert m['old_storage']==m['new_storage'];whole(m['old_storage'],view(m['old_view']));assert m['old_magic']==m['new_magic']==str(0x4852544d)
   for name in ('external_refused','external_aborted'):assert e[name]['completed']=='0'
   assert e['external_refused']['old_storage']==e['external_aborted']['old_storage'] and e['external_refused']['new_storage']==e['external_aborted']['new_storage']
   assert s['cancel_begin']['state']==s['cancel_copied']['state']==s['cancel_aborted']['state']==s['external_input_restored']['state']
   assert int(s['cancel_old_updated']['counter'])==int(s['cancel_aborted']['counter'])+2
   assert s['cancel_old_updated']['state']==s['failed_publication_copied']['state']==s['partial_rollback']['state']==s['publication_copied']['state']==s['published']['state']
   assert s['publication_copied']['current']!=s['published']['current'] and int(s['retired']['counter'])==int(s['published']['counter'])+2
   if trial%2:
    assert e['reverse_refused']['completed']=='0' and e['reverse_refused']['reserved']=='7'
    assert e['reverse_refused']['old_storage']==e['reverse_aborted']['old_storage'] and e['reverse_refused']['new_storage']==e['reverse_aborted']['new_storage'] and e['reverse_input_restored']['reserved']=='0'
  check(mode+' migration and rollback',len(migration),'24 complete graph copies, 8 external-pointer refusals, 4 reverse-default refusals, 8 cancellations, 8 partial registration reversals; 56 full-record source/untouched checks')
  for path in sorted(guest.glob('*-verifier.log.gz')):
   text=gzip.decompress(path.read_bytes()).decode();matches=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert matches,path
   processed,limit=matches[-1];assert limit=='1000000';verifier.append(dict(mode=mode,program=path.name,processed=processed,limit=limit,log_level=1))
  for name,columns in [('timings',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary',('call_ns',)),('layout-timings',('cancel_copy_ns','failed_copy_ns','publish_copy_ns','closed_to_publication_ns'))]:
   rr=rows(guest,name+'.csv');assert len(rr)==(128 if name=='ordinary' else 8)
   for column in columns:
    values=[int(r[column]) for r in rr];timings.append(dict(mode=mode,operation=name+':'+column,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
   write(mode+'-'+name,rr)
  target=raw(guest,'trace-target').strip();text=raw(guest,'workload.trace');events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',line)) for line in text.splitlines() if not line.startswith('#'))
  assert target=='hrtimer_update_next_event' and events>0;traces.append(dict(mode=mode,target=target,native_kernel_trace_events=events,private_busybox_originals=13,live_linux_routes_replaced=0))
 plan=json.loads(raw(a.run,'migration.json'));assert plan['old_size']==1664 and plan['new_size']==1728 and plan['pointer_leaves']==85 and plan['readonly_leaves']==16 and plan['scalar_leaves']==179 and plan['numeric_storage_leaves']==2 and plan['numeric_storage_bytes']==8 and plan['copy_helper_leaf_limit']==16
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)]
 assert contracts[0]['symbol_hash']==contracts[1]['symbol_hash'] and contracts[0]['prototype_hash']==contracts[1]['prototype_hash'] and contracts[0]['layouts_hash']!=contracts[1]['layouts_hash']
 assert json.loads(contracts[0]['type_versions'])['rt_hrtimer_record']==plan['from'] and json.loads(contracts[1]['type_versions'])['rt_hrtimer_record_v2']==plan['to']
 check('BTF migration and loaded contracts',2,'same entry prototype, actual changed owned versions and generated pointer graph')
 for version in (1,2):
  name=f'v{version}.o';assert executable(gzip.decompress((a.run/(name+'.gz')).read_bytes()))==executable(gzip.decompress((baseline/(name+'.gz')).read_bytes())),name
  text=raw(a.run,f'component{version}.ll')
  for member in ('hrtimer_update_next_event','__hrtimer_get_next_event','hrtimer_bases_first'):
   definitions=[line for line in text.splitlines() if line.startswith('define ') and f'@v{version}_{member}.implementation(' in line];assert len(definitions)==1 and 'internal ' in definitions[0]
  check('complete source variant '+str(version),3,'all three original bodies retained; original provider executable sections unchanged')
 host=json.loads(raw(a.run,'host-generator-test.log'));assert host['const_copies']==host['const_pre_store_refusals']==128 and host['large_graph_copies']==32 and host['large_graph_pre_store_refusals']==16 and host['null_root_refusals']==64 and host['unsupported_layouts_refused']==6 and host['successful_copies']==160 and host['pre_store_refusals']==320 and host['numeric_storage_copies']==128
 check('host generator controls',1082,'original graphs/numeric unions, const equality before stores, 81-pointer graph helpers, NULL roots and six unsupported layouts; host diagnostics only')
 regression=json.loads(raw(a.run,'generator-regressions.json'));assert all(r['generated_c_byte_identical'] for r in regression['schemas']);check('previous migration C',len(regression['schemas']),'complete fair/RCU generated C unchanged')
 if (a.run/'basic-packaging-regression.json.gz').exists():
  basic=json.loads(raw(a.run,'basic-packaging-regression.json'));assert basic['host_controller_build']=='passed' and len(basic['components'])==2 and all(r['all_executable_sections_identical'] for r in basic['components'])
  check('existing timer packaging',2,'both basic component executable sections unchanged; controller host build passes, no new basic KVM claim')
 for name in ('cases','ownership','held','migrations'):write(name,rows(a.run/'compiled',name+'.csv'))
 write('migration',[{k:json.dumps(v) if isinstance(v,list) else v for k,v in plan.items()}]);write('references',plan['references']);write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)])
 write('results',results);write('programs',programs);write('verifier',verifier);write('timings',timings);write('trace',traces);write('host-generator',[host]);write('differential',checks)
 context=json.loads(raw(a.run,'context.json'));write('context',[dict(key=k,value=json.dumps(v) if isinstance(v,(list,dict)) else v) for k,v in context.items()])
 write('attempts',[dict(run='rt-hrtimer-layout-20261014-01',guests=0,result='original BTF walk refuses anonymous numeric union beside pointer; next emission then rejects const member assignments'),dict(run='rt-hrtimer-layout-20261014-02',guests=0,result='complete generated migration exceeds BPF stack; separate all preflight checks from small typed copy helpers'),dict(run='rt-hrtimer-layout-20261014-03',guests=0,result='component storage declaration has no definition/BTF export; give each component its real map definition and reuse manager storage'),dict(run='rt-hrtimer-layout-20261014-04',guests=1,result='native guest executes all requests; first NULL injection is a valid pointer and cannot serve as external-reference refusal'),dict(run='rt-hrtimer-layout-20261014-05',guests=2,result='corrected native controls pass; compiled manager refuses nullable target after validation moved to subprogram; no compiled source entry executes'),dict(run=a.run.name,guests=2,result='public migrator checks its own NULL roots; complete native/eBPF migration and rollback pass')])
 print(json.dumps(dict(comparisons=len(checks),results=results,timings=timings),indent=2))
if __name__=='__main__':main()

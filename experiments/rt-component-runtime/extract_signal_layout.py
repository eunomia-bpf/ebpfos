#!/usr/bin/env python3
"""Independent signal/wait layout migration, rebasing and rollback comparison."""
import argparse,csv,gzip,json,re,statistics,struct,subprocess,tempfile,io,hashlib
from pathlib import Path
from run_minmax import HERE,ROOT,packed,retained_work_members,command
from extract_hrtimer import raw,rows
from extract_parking_handover import executable
MASK=(1<<64)-1
NAMES=('calls','batches','flags','jobctl','blocked','local','shared','type','wait_flags','first','wake','last')
MEMBERS=('recalc_sigpending_tsk','pid_child_should_wake')
def view(text):return dict(zip(NAMES,struct.unpack('<12Q',bytes.fromhex(text))))
def signed(n):return (n&MASK)-(1<<64) if n&(1<<63) else n&MASK
def write(name,data):
 data=list(data);assert data;fields=list(dict.fromkeys(k for r in data for k in r));parts=[];part=[];used=0
 cap=50 if name=='cases' else 20 if name in ('ownership','migrations') else 1000000
 for r in data:
  buf=io.StringIO();csv.DictWriter(buf,fieldnames=fields,lineterminator='\n').writerow(r);n=len(buf.getvalue().encode());assert n<999000
  if part and (used+n>990000 or len(part)>=cap):parts.append(part);part=[];used=0
  part.append(r);used+=n
 if part:parts.append(part)
 for i,part in enumerate(parts):
  p=HERE/('signal-layout-'+name+('-'+str(i+1) if len(parts)>1 else '')+'.csv')
  with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(part)
  assert p.stat().st_size<=1000000,p

def finish_controls(run):
 # Replay the actual retained C++ tools; Python only runs them and reports.
 names=('contained-graph','btf-versions','previous-owned-graph')
 tools=retained_work_members(run,names)
 with tempfile.TemporaryDirectory(prefix='rt-signal-layout-controls-') as directory:
  d=Path(directory)
  for name,data in tools.items():(d/name).write_bytes(data);(d/name).chmod(0o755)
  test=run/'test_owned_void_graph-final.py.gz'
  if not test.exists():test=run/'test_owned_void_graph.py.gz'
  (d/'test.py').write_bytes(gzip.decompress(test.read_bytes()))
  result=command(run,['python3',d/'test.py','--tool',d/'contained-graph','--previous-tool',d/'previous-owned-graph'],'host-owned-void-large')
  packed(run/'host-owned-void-large.json.gz',result)
  prior=[]
  for component,baseline in [('loadavg','rt-loadavg-layout-20261014-05'),('vma','rt-vma-strict-20261014-01'),('dentry','rt-dentry-layout-20261014-04')]:
   blobs=retained_work_members(ROOT/'results'/baseline,('schema.o','generated.c'));work=d/component;work.mkdir();(work/'schema.o').write_bytes(blobs['schema.o'])
   command(run,[d/'contained-graph',work/'schema.o','rt_'+component+'_record',work/'schema.o','rt_'+component+'_record_v2',component+'_layout_types.h','reserved=0',work/'generated.c',work/'plan.json','--empty-unions'],'prior-'+component)
   actual=(work/'generated.c').read_bytes();assert actual==blobs['generated.c'],component
   prior.append(dict(component=component,baseline=baseline,bytes=len(actual),sha256=hashlib.sha256(actual).hexdigest(),result='byte-identical default migration C; host control'))
  packed(run/'prior-generated.json.gz',json.dumps(prior,indent=2).encode())
  (d/'manager.o').write_bytes(gzip.decompress((run/'manager.o.gz').read_bytes()))
  command(run,[d/'btf-versions','--btf',d/'manager.o','--out',d/'manager-types.json'],'manager-types')
  report=json.loads((d/'manager-types.json').read_text())['type_versions'];facts=[]
  for item in report['task_struct']:
   for f in item['fields']:
    if f[0] in ('parent','real_parent'):
     assert f[1]=='ptr(type_tag rcu(struct task_struct))'
     facts.append(dict(type='task_struct',field=f[0],btf_type=f[1],version=item['version']))
  packed(run/'manager-type-versions.json.gz',(d/'manager-types.json').read_bytes());packed(run/'retained-rcu-tags.json.gz',json.dumps(facts,indent=2).encode())

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',required=True,type=Path);p.add_argument('--regression',required=True,type=Path);a=p.parse_args()
 finish_controls(a.run)
 checks=[];results=[];timings=[];programs=[];verifier=[];traces=[];decoded=[]
 def check(name,count,result):checks.append(dict(check=name,rows=count,result=result))
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','layout.csv','migrations.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name),name;check(name,len(rows(a.run/'compiled',name)),'equal separate native/compiled complete histories')
 facts=rows(a.run/'compiled','layout.csv');facts_by={(r['type'],r['field']):(int(r['offset']),int(r['size'])) for r in facts}
 off=lambda t,f:facts_by[t,f][0];size=lambda t:facts_by[t,'*'][1]
 assert size('task_struct')==2368 and size('signal_struct')==720 and size('rt_signal_view')==96 and size('rt_signal_storage')==5952
 assert raw(a.run,'c-layout.csv')==raw(a.run/'compiled','layout.csv')
 report=json.loads(raw(a.run,'btf-report.json'))['type_versions']
 for r in facts:
  items=report[r['type']];item=items[0]
  for v in items[1:]:assert all(v[k]==item[k] for k in ('size','version','fields','canonical_field_types'))
  if r['field']=='*':assert int(r['size'])==item['size']
  else:
   f=[x for x in item['fields'] if x[0]==r['field']];assert len(f)==1 and f[0][2]==int(r['offset'])*8
 check('C/C++/BTF layouts',len(facts),'all source observer sizes and offsets agree with emitted BTF')
 def whole(text,v,ctx,external=None):
  data=bytes.fromhex(text);expected=bytearray(size('rt_signal_storage'));assert len(data)==len(expected)
  def put(at,n,width=8):expected[at:at+width]=(n&((1<<(8*width))-1)).to_bytes(width,'little')
  def ptr(at,target):put(at,0 if target is None else target+1)
  root='rt_signal_storage';task=off(root,'task');parent=off(root,'parent');sig=off(root,'signal');ids=off(root,'pids');wait=off(root,'wait')
  put(off(root,'marker'),0x53494732);expected[off(root,'view'):off(root,'view')+96]=struct.pack('<12Q',*[v[n] for n in NAMES])
  put(task+off('task_struct','thread_info')+off('thread_info','flags'),v['flags'])
  put(task+off('task_struct','jobctl'),v['jobctl']);put(task+off('task_struct','blocked'),v['blocked'])
  put(task+off('task_struct','pending')+off('sigpending','signal'),v['local']);put(sig+off('signal_struct','shared_pending')+off('sigpending','signal'),v['shared'])
  put(wait+off('wait_opts','wo_type'),v['type'],4);put(wait+off('wait_opts','wo_flags'),v['wait_flags'],4)
  if ctx:
   pattern,probe=ctx
   ptr(task+off('task_struct','signal'),sig);ptr(task+off('task_struct','parent'),parent);ptr(task+off('task_struct','thread_pid'),ids+(probe&1)*size('pid'))
   for i in range(4):ptr(sig+off('signal_struct','pids')+i*8,ids+(i&1)*size('pid'))
   ptr(wait+off('wait_opts','wo_pid'),ids+(0 if pattern&2 else 1)*size('pid'))
   ptr(wait+off('wait_opts','child_wait')+off('wait_queue_entry','private'),parent if pattern&4 else None if pattern&8 else task)
  if external:
   slots={'pid':task+off('task_struct','thread_pid'),'void':wait+off('wait_opts','child_wait')+off('wait_queue_entry','private'),'rcu':task+off('task_struct','parent')};put(slots[external],MASK)
  assert data==expected,[(i,x,y) for i,(x,y) in enumerate(zip(data,expected)) if x!=y][:12]
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  verdict=rows(guest,'verdict.csv')[0];assert verdict==dict(loads='9',closes='9',publications='9',requests='152',source_pending='304',source_wake='152',held_calls='8',refusals='133',rollbacks='8',failures='0'),verdict
  results.append(dict(run=a.run.name,mode=mode,**verdict));cases=rows(guest,'cases.csv');assert len(cases)==152
  model=dict.fromkeys(NAMES,0);expected_views={0:dict(model)};contexts={0:None};batches=0;prior=0;patterns=set();types=set();firsts=set();wakes=set();lasts=set();sticky=0;blocked_pending=0;global_pending=0;local_pending=0;job_pending=0;scoped_rejects=0;any_pid=0
  for r in cases:
   base=int(r['base']);probe=int(r['probe']);feed=int(r['feed']);pattern=int(r['pattern']);assert 0<=probe<=4 and -64<=feed<=64 and int(r['calls_before'])==prior
   patterns.add(pattern);types.add(probe)
   if r['reset']=='1':batches+=1;model['flags']=((base^((feed&MASK)<<32))&MASK&~2)|(2 if pattern&16 else 0)
   flags_before=model['flags'];blocked=MASK if pattern&8 else 0;local=base if pattern&2 else 0;shared=base^0xa55aa55aa55aa55a if pattern&4 else 0;job=10092544 if pattern&1 else 1<<60
   pending=bool(job&10092544 or local&~blocked or shared&~blocked);firsts.add(int(pending));job_pending+=bool(job&10092544);local_pending+=bool(local&~blocked);global_pending+=bool(shared&~blocked);blocked_pending+=bool((local or shared) and blocked)
   model.update(flags=flags_before|(2 if pending else 0),jobctl=job,blocked=blocked,local=local,shared=shared,type=probe,wait_flags=0x20000000 if pattern&16 else 0,batches=batches,first=int(pending),calls=prior+1)
   sticky+=not pending and bool(flags_before&2)
   expected_views[prior+1]=dict(model);contexts[prior+1]=(pattern,probe)
   eligible=probe==4 or (probe&1)==(0 if pattern&2 else 1);parent_matches=bool(pattern&4);wake=eligible and (not pattern&16 or parent_matches);wakes.add(int(wake));scoped_rejects+=eligible and bool(pattern&16) and not parent_matches;any_pid+=probe==4
   if probe&1:model.update(jobctl=0,local=0,shared=0);last=False
   else:last=pending
   model.update(wake=int(wake),last=int(last),calls=prior+3);lasts.add(int(last));sticky+=pending and not last
   v=view(r['owned']);assert v==model and r['result']==r['owned'] and int(r['calls_after'])==prior+3 and r['before']==r['after']==r['variant'],(r,v,model)
   whole(r['whole'],v,(pattern,probe));expected_views[prior+3]=dict(model);contexts[prior+3]=(pattern,probe);prior+=3
   if mode=='compiled':decoded.append(dict(iteration=r['iteration'],trial=r['trial'],variant=r['variant'],**v))
  assert prior==456 and batches==40 and patterns==set(range(32)) and types==set(range(5)) and firsts==wakes==lasts=={0,1} and all((sticky,blocked_pending,job_pending,local_pending,global_pending,scoped_rejects,any_pid))
  check(mode+' complete source state',len(cases),f'all5952 normalized owned bytes reconstructed;32 patterns/five PID types; sticky nonclear={sticky}, blocked masks={blocked_pending}, job/local/shared positives={job_pending}/{local_pending}/{global_pending}, parent-scope refusals={scoped_rejects}, any-PID cases={any_pid}')
  states=rows(guest,'ownership.csv');migration=rows(guest,'migrations.csv');held=rows(guest,'held.csv');assert len(states)==len(migration)==166 and len(held)==8 and migration[-1]['unchanged_checks']=='88'
  for state,m in zip(states,migration):
   assert state['event']==m['event'] and state['state']==m['old_view' if state['current']=='1' else 'new_view'];v=view(state['state']);assert int(state['counter'])==v['calls'] and v==expected_views[v['calls']]
   event=state['event'];external=event.split('_')[1] if event.startswith('external_') and event.endswith(('_refused','_aborted')) else None
   whole(state['whole'],v,contexts[v['calls']],external)
  for trial in range(8):
   e={r['event']:r for r in migration if r['trial']==str(trial)};states_by={r['event']:r for r in states if r['trial']==str(trial)};h=held[trial]
   assert len(e)==(22 if trial%2 else 19) and h['holders']==h['closed']=='1' and states_by['held_refuses']['counter']==h['counter']
   for name in ('cancel_copied','failed_publication_copied','publication_copied','published'):
    m=e[name];assert m['completed']==m['expected']=='1' and m['old_view']==m['new_view'] and m['reserved']=='0' and m['old_storage']==m['new_storage'] and m['old_magic']==m['new_magic']==str(0x53494732)
    v=view(m['old_view']);whole(m['old_storage'],v,contexts[v['calls']])
   for domain in ('pid','void','rcu'):
    refused=e['external_'+domain+'_refused'];aborted=e['external_'+domain+'_aborted'];assert refused['completed']==aborted['completed']=='0'
    for field in ('old_view','new_view','old_storage','new_storage'):assert refused[field]==aborted[field]
   assert states_by['cancel_begin']['state']==states_by['cancel_copied']['state']==states_by['cancel_aborted']['state']==states_by['external_rcu_input_restored']['state']
   assert int(states_by['cancel_old_updated']['counter'])==int(states_by['cancel_aborted']['counter'])+3
   assert states_by['cancel_old_updated']['state']==states_by['failed_publication_copied']['state']==states_by['partial_rollback']['state']==states_by['publication_copied']['state']==states_by['published']['state']
   assert states_by['publication_copied']['current']!=states_by['published']['current'] and int(states_by['retired']['counter'])==int(states_by['published']['counter'])+3
   assert int(states_by['partial_rollback']['counter'])==int(h['counter'])+5
   if trial%2:
    assert e['reverse_refused']['completed']=='0' and e['reverse_refused']['reserved']=='7' and e['reverse_input_restored']['reserved']=='0'
    for field in ('old_view','new_view','old_storage','new_storage'):assert e['reverse_refused'][field]==e['reverse_aborted'][field]
  check(mode+' complete migration rollback',len(migration),'24 copies/eight cancellations/24 external PID,void,RCU refusals/four inverse-default refusals;88 full-record unchanged checks; rebased active references and completed source progress retained')
  ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==2;programs.extend(dict(mode=mode,**r) for r in ps)
  maps=rows(guest,'shared-maps.csv');sections={r['section'] for r in maps};assert sections=={'.data.signal.old','.data.signal.new','.data.signal.hold'}
  for section in sections:
   ss=[r for r in maps if r['section']==section];assert len(ss)==(5 if section=='.data.signal.old' else 4 if section=='.data.signal.new' else 9) and len({r['map_id'] for r in ss})==1 and len({r['bytes'] for r in ss})==1
  check(mode+' shared original storage',len(maps),'two layout maps retain their own IDs; hold retains one ID across all nine loads');write(mode+'-shared-maps',maps)
  for path in sorted(guest.glob('*-verifier.log.gz')):
   text=gzip.decompress(path.read_bytes()).decode();found=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert found,path;processed,limit=found[-1];assert limit=='1000000'
   names=re.findall(r"Func#\d+ \('(v[12]_(?:recalc_sigpending_tsk|pid_child_should_wake))'\) is safe for any args",text)
   if path.name.startswith('component-'):assert len(names)==2,(path,names)
   verifier.append(dict(mode=mode,program=path.name,processed=processed,limit=limit,independent_original_entries=len(names)))
  for name,columns in [('timings',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary',('call_ns',)),('layout-timings',('cancel_copy_ns','failed_copy_ns','publish_copy_ns','closed_to_publication_ns'))]:
   rr=rows(guest,name+'.csv');assert len(rr)==(128 if name=='ordinary' else 8)
   for col in columns:
    values=[int(r[col]) for r in rr];timings.append(dict(mode=mode,operation=name+':'+col,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
   write(mode+'-'+name,rr)
  target=raw(guest,'trace-target').strip();events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',line)) for line in raw(guest,'workload.trace').splitlines() if not line.startswith('#'));assert target in MEMBERS and events>0
  traces.append(dict(mode=mode,target=target,native_kernel_trace_events=events,current_checker_private_originals=8,historical_total_private_originals=24,live_linux_routes_replaced=0))
 plan=json.loads(raw(a.run,'migration.json'));assert plan['old_size']==5952 and plan['new_size']==6016 and plan['pointer_leaves']==326 and plan['scalar_leaves']==619 and plan['bitfield_leaves']==113
 assert plan['empty_records']==18 and plan['empty_flexible_tails']==2 and plan['empty_union_leaves']==30 and plan['numeric_storage_bytes']==148
 refs={r['field']:r for r in plan['references']}
 for field,target in [('.state.task.parent','.state.parent'),('.state.task.signal','.state.signal'),('.state.task.thread_pid','.state.pids[0]'),('.state.wait.child_wait.private','.state.parent')]:assert target in refs[field]['targets'],field
 assert all(r['destination_offset']==r['source_offset']+64 for r in plan['references'])
 check('complete BTF reference plan',len(plan['references']),'all retained fields move64 bytes; original typed, RCU and void references use actual owned target sets')
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)];assert contracts[0]['symbol_hash']==contracts[1]['symbol_hash'] and contracts[0]['prototype_hash']==contracts[1]['prototype_hash'] and contracts[0]['layouts_hash']!=contracts[1]['layouts_hash']
 versions=[json.loads(c['type_versions']) for c in contracts];assert versions[0]['rt_signal_record']==plan['from'] and versions[1]['rt_signal_record_v2']==plan['to']
 check('actual BTF publication contracts',2,'same callable interface, two complete owned layouts bound to the generated migration')
 baseline=ROOT/'results/rt-signal-group-20261014-03'
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','layout.csv'):
  assert raw(a.regression/'native',name)==raw(a.regression/'compiled',name)==raw(baseline/'compiled',name),name;check('code-only signal regression '+name,len(rows(a.regression/'compiled',name)),'fresh separate guests retain preceding complete code-only histories')
 for name in ('component1.o','component2.o','manager.o'):
  assert executable(gzip.decompress((a.regression/(name+'.gz')).read_bytes()))==executable(gzip.decompress((baseline/(name+'.gz')).read_bytes())),name;check('code-only executable '+name,1,'all preceding executable sections remain identical')
 for mode in ('native','compiled'):
  assert raw(a.regression/mode,'control.rc').strip()==raw(a.regression/mode,'workload.rc').strip()=='0';results.append(dict(run=a.regression.name,mode=mode,**rows(a.regression/mode,'verdict.csv')[0]))
 selected=json.loads(raw(a.run,'open-selection.json'));assert len(selected)==2 and all(r['admitted'] and r['closure_complete'] and r['global_root_verified'] for r in selected);check('WK selected originals',2,'current-checker open-boundary-admitted BusyBox functions, both freshly admitted/executed here; no WK gain')
 for name,keys in [('host-c-layout',('source_flexible_bound_roundtrip','explicit_zero_bound_retained','source_bitfield_allocation_units_retained')),('host-unwind-test',('actual_exception_path_refused','ordinary_link_passes'))]:
  host=json.loads(raw(a.run,name+'.json'));assert all(host[k] for k in keys);check(name,len(keys),'existing host regression controls pass');write(name,[{k:json.dumps(v) if isinstance(v,(dict,list)) else v for k,v in host.items()}])
 enums=json.loads(raw(a.run,'host-enum-test.json'));assert enums['named_enum_width_sign_cases']==8 and len(enums['incompatible_prototypes_refused'])==6;check('enum and prototype host controls',15,'width/sign, full prototype and strict mismatch controls pass');write('host-enum',[enums])
 for name,key,count in [('host-contained-graph','successful_copies',160),('host-empty-union','successful_copies',128),('host-bitfield','copies',128),('host-owned-void','copies',12)]:
  host=json.loads(raw(a.run,name+'.json'));assert host[key]==count;check(name,count,'host migration controls pass; foreign references and non-default inverse refuse before stores');write(name,[host])
 large=json.loads(raw(a.run,'host-owned-void-large.json'));assert large['large_graph_copies']==16 and large['large_graph_late_refusals']==8;check('large graph last-field preflight',24,'sixteen host round-trip copies and eight late pointer failures leave the complete target untouched');write('host-owned-void-large',[large])
 prior=json.loads(raw(a.run,'prior-generated.json'));assert len(prior)==3 and all(r['result'].startswith('byte-identical') for r in prior);check('preceding default migration output',3,'actual new tool preserves preceding load-average/VMA/dentry generated C byte-for-byte');write('prior-generated',prior)
 tag_facts=json.loads(raw(a.run,'retained-rcu-tags.json'));assert len(tag_facts)==4 and all(r['btf_type']=='ptr(type_tag rcu(struct task_struct))' for r in tag_facts);check('actual migration BTF keeps RCU tags',len(tag_facts),'owned rebasing leaves the published field qualifications intact; no tag erased by lowering');write('retained-rcu-tags',tag_facts)
 first_plan=json.loads(raw(ROOT/'results/rt-signal-layout-20261014-02','migration.json'));assert plan==first_plan;check('phase factoring preserves domain',len(plan['references']),'complete BTF plan and every target equal the stack-rejected migration; no pointer target or field removed')
 for name in ('cases','ownership','held','layout','migrations'):write(name,rows(a.run/'compiled',name+'.csv'))
 write('selection',[dict(function=r['function'],id=r['id'],input_ir_hash=r['input_ir_hash']) for r in selected]);write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)])
 for name,data in [('states',decoded),('results',results),('programs',programs),('verifier',verifier),('timings',timings),('trace',traces),('differential',checks)]:write(name,data)
 context=json.loads(raw(a.run,'context.json'));assert context['image_sha256']=='2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd';write('context',[dict(key=k,value=json.dumps(v) if isinstance(v,(list,dict)) else v) for k,v in context.items()])
 write('migration-plan',[{k:json.dumps(v) if isinstance(v,(dict,list)) else v for k,v in plan.items() if k!='references'}]);write('references',plan['references'])
 summary=dict(comparisons=len(checks),results=results,timings=timings,owned_bytes=size('rt_signal_storage'),new_bytes=6016,current_checker_originals=8,historical_total=24,live_linux_routes_replaced=0)
 packed(a.run/'extract-summary.json.gz',json.dumps(summary,indent=2).encode());packed(a.run/'extract_signal_layout.py.gz',Path(__file__).read_bytes());print(json.dumps(summary,indent=2))
if __name__=='__main__':main()

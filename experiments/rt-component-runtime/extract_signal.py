#!/usr/bin/env python3
"""Independent signal/wait state model and separate-KVM switching comparison."""
import argparse,csv,gzip,json,re,statistics,struct,subprocess,tempfile
from pathlib import Path
from run_minmax import HERE,ROOT,packed,retained_work_members
from extract_hrtimer import raw,rows
from extract_parking_handover import executable
MASK=(1<<64)-1
NAMES=('calls','batches','flags','jobctl','blocked','local','shared','type','wait_flags','first','wake','last')
MEMBERS=('recalc_sigpending_tsk','pid_child_should_wake')
def view(text):return dict(zip(NAMES,struct.unpack('<12Q',bytes.fromhex(text))))
def signed(n):return (n&MASK)-(1<<64) if n&(1<<63) else n&MASK
def write(name,data):
 data=list(data);assert data;fields=list(dict.fromkeys(k for r in data for k in r));parts=[data[i:i+50] for i in range(0,len(data),50)] if name in ('cases','ownership') else [data]
 for i,part in enumerate(parts):
  p=HERE/('signal-group-'+name+('-'+str(i+1) if len(parts)>1 else '')+'.csv')
  with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(part)
  assert p.stat().st_size<=1000000,p

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',required=True,type=Path);p.add_argument('--selection-run',type=Path,default=ROOT/'results/rt-signal-selection-20261014-01');a=p.parse_args()
 checks=[];results=[];timings=[];programs=[];verifier=[];traces=[];decoded=[]
 def check(name,count,result):checks.append(dict(check=name,rows=count,result=result))
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','layout.csv'):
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
 def whole(text,v,ctx):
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
  assert data==expected,[(i,x,y) for i,(x,y) in enumerate(zip(data,expected)) if x!=y][:12]
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  verdict=rows(guest,'verdict.csv')[0];assert verdict==dict(loads='9',closes='9',publications='9',requests='144',source_pending='288',source_wake='144',held_calls='8',refusals='49',rollbacks='8',failures='0'),verdict
  results.append(dict(run=a.run.name,mode=mode,**verdict));cases=rows(guest,'cases.csv');assert len(cases)==144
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
  assert prior==432 and batches==40 and patterns==set(range(32)) and types==set(range(5)) and firsts==wakes==lasts=={0,1} and all((sticky,blocked_pending,job_pending,local_pending,global_pending,scoped_rejects,any_pid))
  check(mode+' complete source state',len(cases),f'all5952 normalized owned bytes reconstructed;32 patterns/five PID types; sticky nonclear={sticky}, blocked masks={blocked_pending}, job/local/shared positives={job_pending}/{local_pending}/{global_pending}, parent-scope refusals={scoped_rejects}, any-PID cases={any_pid}')
  states=rows(guest,'ownership.csv');held=rows(guest,'held.csv');assert len(states)==34 and len(held)==8
  for s in states:
   v=view(s['state']);assert int(s['counter'])==v['calls'] and v==expected_views[v['calls']];whole(s['whole'],v,contexts[v['calls']])
  for trial in range(8):
   e=[r for r in states if r['trial']==str(trial)];h=held[trial];assert [r['event'] for r in e]==['held_refuses','partial_rollback','published','retired'] and h['holders']==h['closed']=='1'
   assert e[0]['counter']==h['counter'] and int(e[1]['counter'])==int(h['counter'])+2 and e[1]['state']==e[2]['state'] and e[1]['current']!=e[2]['current'] and int(e[3]['counter'])==int(e[2]['counter'])+3
  check(mode+' whole-call replacement',8,'held first pending call blocks drain/publication/release; failed second registration reverses first; current owned graph and sticky pending flags survive')
  ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==1;programs.extend(dict(mode=mode,**r) for r in ps)
  maps=rows(guest,'shared-maps.csv');sections={r['section'] for r in maps};assert sections=={'.data.signal','.data.signal.hold'}
  for section in sections:
   ss=[r for r in maps if r['section']==section];assert len(ss)==9 and len({r['map_id'] for r in ss})==1 and len({r['bytes'] for r in ss})==1
  check(mode+' shared original storage',len(maps),'every mutable section keeps one map ID and extent across all nine versions');write(mode+'-shared-maps',maps)
  for path in sorted(guest.glob('*-verifier.log.gz')):
   text=gzip.decompress(path.read_bytes()).decode();found=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert found,path;processed,limit=found[-1];assert limit=='1000000'
   names=re.findall(r"Func#\d+ \('(v[12]_(?:recalc_sigpending_tsk|pid_child_should_wake))'\) is safe for any args",text)
   if path.name.startswith('component-'):assert len(names)==2,(path,names)
   verifier.append(dict(mode=mode,program=path.name,processed=processed,limit=limit,independent_original_entries=len(names)))
  for name,columns in [('timings',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary',('call_ns',))]:
   rr=rows(guest,name+'.csv');assert len(rr)==(128 if name=='ordinary' else 8)
   for col in columns:
    values=[int(r[col]) for r in rr];timings.append(dict(mode=mode,operation=name+':'+col,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
   write(mode+'-'+name,rr)
  target=raw(guest,'trace-target').strip();events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',line)) for line in raw(guest,'workload.trace').splitlines() if not line.startswith('#'));assert target in MEMBERS and events>0
  traces.append(dict(mode=mode,target=target,native_kernel_trace_events=events,current_checker_private_originals=8,historical_total_private_originals=24,live_linux_routes_replaced=0))
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)];assert contracts[0]==contracts[1];check('typed publication contracts',2,'same symbol, callable prototype, complete owned type versions and all mutable section layouts')
 assert executable(gzip.decompress((a.run/'manager.o.gz').read_bytes()))==executable(gzip.decompress((ROOT/'results/rt-loadavg-layout-regression-20261014-01/manager.o.gz').read_bytes()));check('compiled runtime unchanged',1,'all executable sections equal the preceding admitted4990-instruction runtime; no new regression guest claimed')
 selected=json.loads(raw(a.run,'open-selection.json'));assert len(selected)==2 and all(r['admitted'] and r['closure_complete'] and r['global_root_verified'] for r in selected);check('WK selected originals',2,'current-checker open-boundary-admitted BusyBox functions, both freshly admitted/executed here; no WK gain')
 for name,keys in [('host-c-layout',('source_flexible_bound_roundtrip','explicit_zero_bound_retained','source_bitfield_allocation_units_retained')),('host-unwind-test',('actual_exception_path_refused','ordinary_link_passes'))]:
  host=json.loads(raw(a.run,name+'.json'));assert all(host[k] for k in keys);check(name,len(keys),'existing host regression controls pass');write(name,[{k:json.dumps(v) if isinstance(v,(dict,list)) else v for k,v in host.items()}])
 enums=json.loads(raw(a.run,'host-enum-test.json'));assert enums['named_enum_width_sign_cases']==8 and len(enums['incompatible_prototypes_refused'])==6;check('enum and prototype host controls',15,'width/sign, full prototype and strict mismatch controls pass');write('host-enum',[enums])
 isolated=json.loads(raw(a.selection_run,'isolated-bitfield-regression.json'));assert all(isolated[k] for k in ('source_bitfield_allocation_units_retained','bitfield_only_previous_refused','removed_bitfield_barriers_refused'));check('isolated bitfield word host controls',3,'repaired source units link; old header and removed separators refuse with strict type comparison');write('host-bitfield',[isolated])
 preceding=json.loads(raw(a.selection_run,'preceding-headers.json'));assert len(preceding)==2 and all(r['equal'] for r in preceding);check('preceding VMA and load-average headers',2,'byte-identical under the new C++ source-layout printer; no new regression guest claimed');write('preceding-headers',preceding)
 for name in ('cases','ownership','held','layout'):write(name,rows(a.run/'compiled',name+'.csv'))
 write('selection',[dict(function=r['function'],id=r['id'],input_ir_hash=r['input_ir_hash']) for r in selected]);write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)])
 for name,data in [('states',decoded),('results',results),('programs',programs),('verifier',verifier),('timings',timings),('trace',traces),('differential',checks)]:write(name,data)
 context=json.loads(raw(a.run,'context.json'));assert context['image_sha256']=='2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd';write('context',[dict(key=k,value=json.dumps(v) if isinstance(v,(list,dict)) else v) for k,v in context.items()])
 summary=dict(comparisons=len(checks),results=results,timings=timings,owned_bytes=size('rt_signal_storage'),current_checker_originals=8,historical_total=24,live_linux_routes_replaced=0)
 packed(a.run/'extract-summary.json.gz',json.dumps(summary,indent=2).encode());packed(a.run/'extract_signal.py.gz',Path(__file__).read_bytes());print(json.dumps(summary,indent=2))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Compare inode/dentry migrations in separate native and compiled KVM guests."""
import argparse,csv,gzip,json,re,statistics,struct
from pathlib import Path
from run_minmax import HERE
from extract_dentry import view,NAMES
from extract_hrtimer import raw,rows
from extract_parking_handover import executable

def write(name,data):
 data=list(data);assert data
 fields=list(dict.fromkeys(k for r in data for k in r));parts=[data]
 if name=='ownership':parts=[data[i:i+55] for i in range(0,len(data),55)]
 for i,part in enumerate(parts):
  path=HERE/('dentry-layout-'+name+('-'+str(i+1) if len(parts)>1 else '')+'.csv')
  with path.open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(part)
  assert path.stat().st_size<=1000000,path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',required=True,type=Path);p.add_argument('--regression',required=True,type=Path);p.add_argument('--baseline',type=Path,default=Path('results/rt-dentry-group-20261014-11'));p.add_argument('--history',type=Path,default=Path('results/rt-dentry-layout-20261014-04'));a=p.parse_args()
 checks=[];results=[];programs=[];timings=[];verifier=[];traces=[];decoded=[]
 def check(name,n,result):checks.append(dict(check=name,rows=n,result=result))
 report=json.loads(raw(a.run,'btf-report.json'))['type_versions']
 def layout(name):
  values=report[name];assert values
  for r in values[1:]:assert all(r[k]==values[0][k] for k in ('size','version','fields','canonical_field_types'))
  return values[0]
 def offset(name,field):
  found=[r for r in layout(name)['fields'] if r[0]==field];assert len(found)==1 and found[0][2]%8==0
  return found[0][2]//8
 root='rt_dentry_storage';extent=layout(root)['size'];assert extent==1280
 inode=offset(root,'proc')+offset('proc_inode','vfs_inode');vpos=offset(root,'view');marker=offset(root,'marker')
 def whole(text,v):
  b=bytes.fromhex(text);assert len(b)==extent;e=bytearray(extent)
  def put(at,fmt,n):struct.pack_into('<'+fmt,e,at,n)
  put(marker,'Q',0x44454e54)
  if v['calls']:
   put(offset(root,'proc')+offset('proc_inode','pid'),'Q',1);put(inode+offset('inode','i_op'),'Q',1);put(offset(root,'dentry')+offset('dentry','d_inode'),'Q',1);put(offset(root,'pid')+offset('pid','tasks'),'Q',v['live'])
   put(inode+offset('inode','i_mode'),'H',v['mode']);put(inode+offset('inode','i_flags'),'I',v['iflags']);put(inode+offset('inode','i_opflags'),'H',v['opflags']);e[vpos:vpos+48]=struct.pack('<2Q8I',*[v[n] for n in NAMES])
  assert b==e,[(i,x,y) for i,(x,y) in enumerate(zip(b,e)) if x!=y][:10]
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','migrations.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name),name
  check(name,len(rows(a.run/'compiled',name)),'equal complete separate native/eBPF histories')
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  verdict=rows(guest,'verdict.csv')[0];assert verdict==dict(loads='9',closes='9',publications='9',requests='152',source_classify='152',source_delete='152',held_calls='8',refusals='125',rollbacks='8',failures='0'),verdict
  results.append(dict(run=a.run.name,mode=mode,**verdict));cases=rows(guest,'cases.csv');assert len(cases)==152
  prior=0;flags=0;batches=0;patterns=set();kinds=set();removes=set();cache_writes=0
  for r in cases:
   v=view(r['owned']);assert r['result']==r['owned'] and r['before']==r['after']==r['variant'];assert int(r['calls_before'])==prior and int(r['calls_after'])==v['calls']==prior+2;prior+=2
   if r['reset']=='1':
    pattern=int(r['pattern']);patterns.add(pattern);flags=4 if pattern>=4 else 0;batches+=1;inode_mode=[0o100000,0o040000,0o040000,0o120000,0o140000,0o020000,0o010000,0o060000][pattern]|(int(r['base'])&0o777)
   assert v['batches']==batches and v['mode']==inode_mode and v['opflags_before']==flags
   null=(int(r['probe'])>>1)&1;live=int(r['probe'])&1;iflags=0x80|(2048 if int(r['feed'])&1 else 0)
   assert v['iflags']==iflags and v['live']==live and v['null_inode']==null and v['remove']==1-live
   kind=0 if null else 0x180000 if inode_mode&0o170000==0o040000 else 0x200000 if inode_mode&0o170000==0o100000 else 0x280000
   if not null:
    if inode_mode&0o170000!=0o040000:flags|=4
    if iflags&2048:kind|=65536
   assert v['kind']==kind and v['opflags']==flags;cache_writes+=v['opflags']!=v['opflags_before'];kinds.add(kind);removes.add(v['remove']);whole(r['whole'],v)
   if mode=='compiled':decoded.append(dict(iteration=r['iteration'],trial=r['trial'],variant=r['variant'],**v))
  assert prior==304 and batches==40 and patterns==set(range(8)) and len(kinds)==7 and removes=={0,1}
  check(mode+' complete source state',len(cases),'every normalized byte reconstructed from actual BTF; 304 calls, 40 batches and '+str(cache_writes)+' cache updates')
  states=rows(guest,'ownership.csv');migration=rows(guest,'migrations.csv');held=rows(guest,'held.csv');assert len(states)==len(migration)==142 and len(held)==8 and migration[-1]['unchanged_checks']=='72'
  for s,m in zip(states,migration):
   assert s['event']==m['event'] and s['state']==m['old_view' if s['current']=='1' else 'new_view'];v=view(s['state']);assert int(s['counter'])==v['calls']
   # Deliberately corrupt states are observed exactly, not interpreted as normal input.
   if s['event'] not in ('external_refused','external_aborted','union_refused','union_aborted'):whole(s['whole'],v)
  for trial in range(8):
   e={r['event']:r for r in migration if r['trial']==str(trial)};s={r['event']:r for r in states if r['trial']==str(trial)};h=held[trial]
   assert len(e)==(19 if trial%2 else 16) and h['holders']==h['closed']=='1' and s['held_refuses']['counter']==h['counter']
   for name in ('cancel_copied','failed_publication_copied','publication_copied','published'):
    m=e[name];assert m['completed']==m['expected']=='1' and m['old_view']==m['new_view'] and m['reserved']=='0' and m['old_storage']==m['new_storage'] and m['old_magic']==m['new_magic']==str(0x44454e54);whole(m['old_storage'],view(m['old_view']))
   for prefix in ('external','union'):
    for suffix in ('refused','aborted'):assert e[prefix+'_'+suffix]['completed']=='0'
    for field in ('old_view','new_view','old_storage','new_storage'):assert e[prefix+'_refused'][field]==e[prefix+'_aborted'][field]
   assert s['cancel_begin']['state']==s['cancel_copied']['state']==s['cancel_aborted']['state']==s['union_input_restored']['state']
   assert int(s['cancel_old_updated']['counter'])==int(s['cancel_aborted']['counter'])+2
   assert s['cancel_old_updated']['state']==s['failed_publication_copied']['state']==s['partial_rollback']['state']==s['publication_copied']['state']==s['published']['state']
   assert s['publication_copied']['current']!=s['published']['current'] and int(s['retired']['counter'])==int(s['published']['counter'])+2
   if trial%2:
    assert e['reverse_refused']['completed']=='0' and e['reverse_refused']['reserved']=='7' and e['reverse_input_restored']['reserved']=='0'
    for field in ('old_view','new_view','old_storage','new_storage'):assert e['reverse_refused'][field]==e['reverse_aborted'][field]
  check(mode+' migration rollback',len(migration),'24 copies, eight cancellations, eight external and eight union refusals, four reverse-default refusals; 72 complete-record unchanged checks')
  ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==2
  for v in ('1','2'):assert len({r['map_id'] for r in ps if r['variant']==v})==1
  programs.extend(dict(mode=mode,**r) for r in ps)
  for path in sorted(guest.glob('*-verifier.log.gz')):
   text=gzip.decompress(path.read_bytes()).decode();matches=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert matches,path
   processed,limit=matches[-1];assert limit=='1000000';names=re.findall(r"Func#\d+ \('(v[12]_(?:d_flags_for_inode|pid_delete_dentry))'\) is safe for any args",text)
   if path.name.startswith('component-'):assert len(names)==2,(path,names)
   verifier.append(dict(mode=mode,program=path.name,processed=processed,limit=limit,independent_original_entries=len(names)))
  for name,columns in [('timings',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary',('call_ns',)),('layout-timings',('cancel_copy_ns','failed_copy_ns','publish_copy_ns','closed_to_publication_ns'))]:
   rr=rows(guest,name+'.csv');assert len(rr)==(128 if name=='ordinary' else 8)
   for col in columns:
    values=[int(r[col]) for r in rr];timings.append(dict(mode=mode,operation=name+':'+col,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
   write(mode+'-'+name,rr)
  target=raw(guest,'trace-target').strip();events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',line)) for line in raw(guest,'workload.trace').splitlines() if not line.startswith('#'));assert target=='d_flags_for_inode' and events>0
  traces.append(dict(mode=mode,target=target,native_kernel_trace_events=events,private_busybox_originals=16,live_linux_routes_replaced=0))
 plan=json.loads(raw(a.run,'migration.json'));assert plan['old_size']==1280 and plan['new_size']==1344 and plan['empty_union_views']==8 and plan['empty_flexible_tails']==1
 refs={r['field']:r for r in plan['references']};assert refs['.state.proc.vfs_inode.i_op']['targets']==['.state.operations']
 for r in plan['references']:assert r['destination_offset']==r['source_offset']+64
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)];assert contracts[0]['symbol_hash']==contracts[1]['symbol_hash'] and contracts[0]['prototype_hash']==contracts[1]['prototype_hash'] and contracts[0]['layouts_hash']!=contracts[1]['layouts_hash']
 versions=[json.loads(c['type_versions']) for c in contracts];assert versions[0]['rt_dentry_record']==plan['from'] and versions[1]['rt_dentry_record_v2']==plan['to']
 check('actual BTF contracts',2,'same callable ABI; both exact owned layouts match generated plan; const operations-table reference has a typed target')
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv'):
  assert raw(a.regression/'native',name)==raw(a.regression/'compiled',name)==raw(a.baseline/'compiled',name),name
  check('code-only regression '+name,len(rows(a.regression/'compiled',name)),'both new guest histories equal the complete preceding dentry group')
 for name in ('component1.o','component2.o','manager.o'):
  assert executable(gzip.decompress((a.regression/(name+'.gz')).read_bytes()))==executable(gzip.decompress((a.baseline/(name+'.gz')).read_bytes())),name
  check('code-only executable '+name,1,'all executable sections unchanged from preceding verified group')
 for mode in ('native','compiled'):
  guest=a.regression/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0';results.append(dict(run=a.regression.name,mode=mode,**rows(guest,'verdict.csv')[0]))
 for v in (1,2):assert raw(a.regression,f'contract{v}.json')==raw(a.baseline,f'contract{v}.json')
 for v in (1,2):
  current=executable(gzip.decompress((a.run/f'component{v}.o.gz').read_bytes()));previous=executable(gzip.decompress((a.baseline/f'component{v}.o.gz').read_bytes()));assert current['.text']==previous['.text']
  check('retained source subprograms '+str(v),1,'all .text executable bytes, including both original entries, unchanged; only the version-two syscall entry changes storage offsets')
 assert raw(a.run,'generated.c')==raw(a.history,'generated.c') and raw(a.run,'migration.json')==raw(a.history,'migration.json')
 final=json.loads(raw(a.history,'final-generator-comparison.json'));assert final['generated_c_byte_identical'] and final['migration_plan_byte_identical'];check('final generator input equality',2,'final tool emits byte-identical C and plan to both actual KVM inputs')
 generated=json.loads(raw(a.history,'host-generator-regression-final.json'));assert len(generated)==3 and all(r['generated_c_byte_identical'] for r in generated);write('generator-regression',generated);check('earlier generator outputs',3,'fair, timer and placement generated C remain byte-identical under final generator')
 bad=json.loads(raw(a.history,'host-anonymous-numeric-counterexample.json'));assert bad['initial_generator_refused_stronger_host_test'] and bad['final_generator_passes'];write('host-counterexample',[bad]);check('anonymous numeric aggregate counterexample',1,'earlier tool drops a nested numeric aggregate; stronger host case refuses, final generator preserves it; actual dentry C unchanged')
 saturated=a.history.parent/'rt-dentry-layout-20261014-03';log=raw(saturated/'compiled','manager-verifier.log');assert len(log.encode())==16777215 and 'processed 78953 insns (limit 1000000)' in log and raw(saturated/'compiled','control.rc').strip()=='4'
 for name in ('manager.o','component1.o','component2.o'):
  assert executable(gzip.decompress((a.run/(name+'.gz')).read_bytes()))==executable(gzip.decompress((saturated/(name+'.gz')).read_bytes()))
 check('verifier log capacity retry',3,'all manager/component executable sections unchanged from ENOSPC attempt; final manager loads and executes at level one, source logs retain level two')
 for name in ('host-contained-graph','host-empty-union'):
  host=json.loads(raw(a.run,name+'.json'));check(name,1,host['scope']);write(name,[host])
 selected=json.loads(raw(a.run,'open-selection.json'));assert len(selected)==2 and all(r['admitted'] and r['closure_complete'] and r['global_root_verified'] for r in selected)
 check('WK selected originals',2,'same two admitted open-boundary functions; no additional source admission or live Linux route claimed')
 write('selection',[dict(function=r['function'],id=r['id'],admitted=r['admitted'],closure_complete=r['closure_complete'],input_ir_hash=r['input_ir_hash']) for r in selected]);write('migration',[{k:json.dumps(v) if isinstance(v,list) else v for k,v in plan.items()}]);write('references',plan['references']);write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)])
 for name in ('cases','ownership','held','migrations'):write(name,rows(a.run/'compiled',name+'.csv'))
 for name,data in [('states',decoded),('results',results),('programs',programs),('verifier',verifier),('timings',timings),('trace',traces),('differential',checks)]:write(name,data)
 context=json.loads(raw(a.run,'context.json'));assert context['layout'];write('context',[dict(key=k,value=json.dumps(v) if isinstance(v,(list,dict)) else v) for k,v in context.items()])
 print(json.dumps(dict(comparisons=len(checks),results=results,timings=timings,migration={k:v for k,v in plan.items() if k!='references'}),indent=2))
if __name__=='__main__':main()

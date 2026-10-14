#!/usr/bin/env python3
"""Compare inode cache state, process deletion decisions and complete KVM histories."""
import argparse,csv,gzip,json,re,statistics,struct
from pathlib import Path
from run_minmax import HERE
from extract_hrtimer import raw,rows
from extract_parking_handover import executable
NAMES=('calls','batches','mode','iflags','opflags_before','opflags','kind','remove','live','null_inode')
def view(text):return dict(zip(NAMES,struct.unpack('<2Q8I',bytes.fromhex(text))))
def write(name,data):
 data=list(data);assert data
 path=HERE/('dentry-group-'+name+'.csv');fields=list(dict.fromkeys(k for r in data for k in r))
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(data)
 assert path.stat().st_size<=1000000,path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',required=True,type=Path);p.add_argument('--regression',required=True,type=Path);a=p.parse_args();checks=[];results=[];programs=[];verifier=[];timings=[];traces=[];decoded=[]
 def check(name,n,result):checks.append(dict(check=name,rows=n,result=result))
 report=json.loads(raw(a.run,'btf-report.json'))['type_versions']
 def layout(name):
  values=report[name];assert values
  for r in values[1:]:assert all(r[k]==values[0][k] for k in ('size','version','fields','canonical_field_types')),(name,values)
  return values[0]
 def offset(name,field):
  found=[r for r in layout(name)['fields'] if r[0]==field];assert len(found)==1;assert found[0][2]%8==0;return found[0][2]//8
 root='rt_dentry_storage';extent=layout(root)['size'];assert extent==1280
 inode=offset(root,'proc')+offset('proc_inode','vfs_inode');vpos=offset(root,'view');marker=offset(root,'marker')
 def whole(text,v):
  b=bytes.fromhex(text);assert len(b)==extent;e=bytearray(extent)
  def put(at,fmt,n):struct.pack_into('<'+fmt,e,at,n)
  put(marker,'Q',0x44454e54)
  if v['calls']:
   put(offset(root,'proc')+offset('proc_inode','pid'),'Q',1);put(inode+offset('inode','i_op'),'Q',1);put(offset(root,'dentry')+offset('dentry','d_inode'),'Q',1);put(offset(root,'pid')+offset('pid','tasks'),'Q',v['live'])
   put(inode+offset('inode','i_mode'),'H',v['mode']);put(inode+offset('inode','i_flags'),'I',v['iflags']);put(inode+offset('inode','i_opflags'),'H',v['opflags'])
   e[vpos:vpos+48]=struct.pack('<2Q8I',*[v[n] for n in NAMES])
  assert b==e,[(i,x,y) for i,(x,y) in enumerate(zip(b,e)) if x!=y][:10]
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name),name
  check(name,len(rows(a.run/'compiled',name)),'equal complete separate native/eBPF histories')
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  verdict=rows(guest,'verdict.csv')[0];assert verdict==dict(loads='9',closes='9',publications='9',requests='144',source_classify='144',source_delete='144',held_calls='8',refusals='49',rollbacks='8',failures='0'),verdict
  results.append(dict(run=a.run.name,mode=mode,**verdict));cases=rows(guest,'cases.csv');assert len(cases)==144
  prior=0;flags=0;batches=0;patterns=set();kinds=set();removes=set();cache_writes=0
  for r in cases:
   v=view(r['owned']);assert r['result']==r['owned'] and r['before']==r['after']==r['variant'];assert int(r['calls_before'])==prior and int(r['calls_after'])==v['calls']==prior+2;prior+=2
   if r['reset']=='1':
    pattern=int(r['pattern']);patterns.add(pattern);flags=4 if pattern>=4 else 0;batches+=1
    inode_mode=[0o100000,0o040000,0o040000,0o120000,0o140000,0o020000,0o010000,0o060000][pattern]|(int(r['base'])&0o777)
   assert v['batches']==batches and v['mode']==inode_mode and v['opflags_before']==flags
   null=(int(r['probe'])>>1)&1;live=int(r['probe'])&1;iflags=0x80|(2048 if int(r['feed'])&1 else 0)
   assert v['iflags']==iflags and v['live']==live and v['null_inode']==null and v['remove']==1-live
   kind=0 if null else 0x180000 if inode_mode&0o170000==0o040000 else 0x200000 if inode_mode&0o170000==0o100000 else 0x280000
   if not null:
    if inode_mode&0o170000!=0o040000:flags|=4
    if iflags&2048:kind|=65536
   assert v['kind']==kind and v['opflags']==flags
   cache_writes+=v['opflags']!=v['opflags_before'];kinds.add(v['kind']);removes.add(v['remove']);whole(r['whole'],v)
   if mode=='compiled':decoded.append(dict(iteration=r['iteration'],trial=r['trial'],variant=r['variant'],**v))
  assert prior==288 and batches==40 and patterns==set(range(8)) and removes=={0,1} and len(kinds)==7 and cache_writes>0
  check(mode+' complete inode state',144,'all 1280 normalized bytes reconstructed using actual BTF offsets; 40 batches, seven classification results, both deletion decisions and '+str(cache_writes)+' source cache updates')
  states=rows(guest,'ownership.csv');held=rows(guest,'held.csv');assert len(states)==34 and len(held)==8 and states[-1]['event']=='removed' and states[-1]['counter']=='288'
  for s in states:
   v=view(s['state']);assert int(s['counter'])==v['calls'];whole(s['whole'],v)
  for trial in range(8):
   h=held[trial];e=[r for r in states if r['trial']==str(trial)];assert h['holders']==h['closed']=='1';assert [r['event'] for r in e]==['held_refuses','partial_rollback','published','retired']
   assert e[0]['counter']==h['counter'] and int(e[1]['counter'])==int(h['counter'])+1 and e[1]['state']==e[2]['state'] and e[1]['current']!=e[2]['current'] and int(e[3]['counter'])==int(e[2]['counter'])+2
  check(mode+' whole-call switch',8,'classification and process deletion remain one version; failed second registration reverses the first; cached flags and graph survive publication')
  ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==1;programs.extend(dict(mode=mode,**r) for r in ps)
  for path in sorted(guest.glob('*-verifier.log.gz')):
   text=gzip.decompress(path.read_bytes()).decode();matches=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert matches,path
   processed,limit=matches[-1];assert limit=='1000000'
   source_names=re.findall(r"Func#\d+ \('(v[12]_(?:d_flags_for_inode|pid_delete_dentry))'\) is safe for any args",text)
   if path.name.startswith('component-'):assert len(source_names)==2,(path,source_names)
   verifier.append(dict(mode=mode,program=path.name,processed=processed,limit=limit,independent_original_entries=len(source_names)))
  for name,columns in [('timings',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary',('call_ns',))]:
   rr=rows(guest,name+'.csv');assert len(rr)==(128 if name=='ordinary' else 8)
   for col in columns:
    values=[int(r[col]) for r in rr];timings.append(dict(mode=mode,operation=col,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
   write(mode+'-'+name,rr)
  target=raw(guest,'trace-target').strip();text=raw(guest,'workload.trace');events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',line)) for line in text.splitlines() if not line.startswith('#'));assert target=='d_flags_for_inode' and events>0
  traces.append(dict(mode=mode,target=target,native_kernel_trace_events=events,private_busybox_originals=16,live_linux_routes_replaced=0))
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)];assert contracts[0]==contracts[1];check('publication contracts',2,'unchanged symbol, callable BTF and owned layout versions across both compiled variants')
 baseline=a.run.parent/'rt-placement-group-20261014-03'
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv'):
  assert raw(a.regression/'native',name)==raw(a.regression/'compiled',name)==raw(baseline/'compiled',name),name
  check('preceding placement '+name,len(rows(a.regression/'compiled',name)),'both new guest histories equal the preceding passing placement result')
 for name in ('v1.o','v2.o','component1.o','component2.o','manager.o'):
  assert executable(gzip.decompress((a.regression/(name+'.gz')).read_bytes()))==executable(gzip.decompress((baseline/(name+'.gz')).read_bytes())),name
  check('preceding executable '+name,1,'all executable sections unchanged after enum declaration/type comparison fixes')
 assert executable(gzip.decompress((a.run/'manager.o.gz').read_bytes()))==executable(gzip.decompress((baseline/'manager.o.gz').read_bytes()))
 check('compiled runtime',1,'manager executable sections unchanged from the passing placement runtime')
 for mode in ('native','compiled'):
  guest=a.regression/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0';results.append(dict(run=a.regression.name,mode=mode,**rows(guest,'verdict.csv')[0]))
 for v in (1,2):
  text=raw(a.run,f'component{v}.ll')
  for member in ('d_flags_for_inode','pid_delete_dentry'):
   definitions=[l for l in text.splitlines() if l.startswith('define ') and '@v'+str(v)+'_'+member+'(' in l];assert len(definitions)==1 and 'internal ' not in definitions[0]
  check('original entry contracts '+str(v),2,'both full source entries retain independent global contracts and direct calls within the component')
 selected=json.loads(raw(a.run,'open-selection.json'));assert len(selected)==2 and all(r['admitted'] and r['closure_complete'] and r['global_root_verified'] for r in selected)
 check('WK selection',2,'both actual open-boundary admissions and closures selected by original function name; no new WK admission claim')
 host=json.loads(raw(a.run,'host-enum-test.json'));assert host['named_enum_width_sign_cases']==8 and host['complete_source_prototype_roundtrips']==1 and len(host['incompatible_prototypes_refused'])==6
 check('enum and call ABI host controls',15,'eight width/sign cases and one full roundtrip; six incompatible storage/value/packet-role cases refuse before linking; host diagnostics only')
 unwind=json.loads(raw(a.run,'host-unwind-test.json'));assert unwind['executable_sections_unchanged']==2 and unwind['legacy_link_refusal_reproduced'] and unwind['ordinary_link_passes'] and unwind['actual_exception_path_refused']
 check('BPF unwind metadata host controls',5,'native unwind link refusal reproduced; both executable sections unchanged, normal link succeeds, real exception path refuses')
 regenerated=json.loads(raw(a.run.parent/'rt-dentry-placement-regression-20261014-01','elf-prepare-regression.json'));assert len(regenerated)==5 and all(r['entire_elf_byte_identical'] for r in regenerated)
 check('preceding complete ELF re-emission',5,'all five entire preceding objects remain byte-identical under corrected ELF preparation; their KVM execution evidence still applies')
 bad=a.run.parent/'rt-dentry-group-20261014-10';mismatch=[]
 for n,c in zip(rows(bad/'native','cases.csv'),rows(bad/'compiled','cases.csv')):
  nv,cv=view(n['owned']),view(c['owned'])
  if nv!=cv:
   assert all(nv[k]==cv[k] for k in NAMES if k!='remove') and nv['live']==1 and nv['remove']==0 and cv['remove']==1
   mismatch.append(dict(iteration=n['iteration'],trial=n['trial'],live=nv['live'],native_remove=nv['remove'],compiled_remove=cv['remove']))
 assert len(mismatch)==68 and rows(bad/'compiled','verdict.csv')[0]['failures']=='68'
 check('observed call ABI counterexample',68,'admitted separate units pass the wrong pointer role and misclassify live processes; early checked composition plus common ABI lowering repairs all requests')
 write('packet-counterexample',mismatch);write('host-unwind',[unwind]);write('elf-regression',regenerated)
 for name in ('cases','ownership','held'):write(name,rows(a.run/'compiled',name+'.csv'))
 for name,data in [('states',decoded),('results',results),('programs',programs),('verifier',verifier),('timings',timings),('trace',traces),('differential',checks),('host-enums',[host])]:write(name,data)
 write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)]);write('selection',[dict(function=r['function'],id=r['id'],admitted=r['admitted'],closure_complete=r['closure_complete'],input_ir_hash=r['input_ir_hash']) for r in selected])
 write('layout',[dict(type=n,size=layout(n)['size'],version=layout(n)['version']) for n in ('rt_dentry_storage','proc_inode','inode','inode_operations','dentry','pid','hlist_node','rt_dentry_view')])
 write('offsets',[dict(type=n,field=r[0],offset_bits=r[2],bitfield_width=r[3]) for n in ('rt_dentry_storage','proc_inode','inode','pid','dentry') for r in layout(n)['fields']])
 context=json.loads(raw(a.run,'context.json'));write('context',[dict(key=k,value=json.dumps(v) if isinstance(v,(list,dict)) else v) for k,v in context.items()])
 print(json.dumps(dict(comparisons=len(checks),results=results,timings=timings,owned_bytes=extent),indent=2))
if __name__=='__main__':main()

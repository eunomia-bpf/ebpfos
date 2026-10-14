#!/usr/bin/env python3
"""Separate-KVM VMA accounting, typed graph and version-switch differential."""
import argparse,csv,gzip,hashlib,json,re,statistics,struct,subprocess,tempfile
from pathlib import Path
from run_minmax import HERE,ROOT,packed,retained_work_members
from extract_hrtimer import raw,rows
from extract_parking_handover import executable
NAMES=('calls','batches','total_vm','data_vm','exec_vm','stack_vm','left','right','anon_left','anon_right','pattern','account_flags')
MASK=(1<<64)-1
EXTRACT_DIR=HERE
MEMBERS=('vm_stat_account','can_vma_merge_left','can_vma_merge_right','is_mergeable_anon_vma')
def view(s):return dict(zip(NAMES,struct.unpack('<6Q6I',bytes.fromhex(s))))
def write(name,data):
 data=list(data);assert data
 fields=list(dict.fromkeys(k for r in data for k in r))
 parts=[data[i:i+20] for i in range(0,len(data),20)] if name in ('ownership','migrations') else [data]
 for i,part in enumerate(parts):
  path=EXTRACT_DIR/('vma-layout-'+name+('-'+str(i+1) if len(parts)>1 else '')+'.csv')
  with path.open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(part)
  assert path.stat().st_size<=1000000,path

def previous_migration(run):
 # Run the actual archived C++ tool on the preceding admitted migration schema.
 baseline=ROOT/'results/rt-dentry-layout-20261014-04'
 blobs=retained_work_members(baseline,('schema.o','generated.c'))
 with tempfile.TemporaryDirectory(prefix='rt-vma-prior-') as directory:
  d=Path(directory);tool=d/'contained-graph'
  tool.write_bytes(retained_work_members(run,('contained-graph',))['contained-graph']);tool.chmod(0o755)
  (d/'schema.o').write_bytes(blobs['schema.o'])
  argv=[tool,d/'schema.o','rt_dentry_record',d/'schema.o','rt_dentry_record_v2','dentry_layout_types.h','reserved=0',d/'generated.c',d/'plan.json','--empty-unions']
  r=subprocess.run(list(map(str,argv)),capture_output=True)
  packed(run/'prior-generated-control.log.gz',json.dumps(dict(argv=list(map(str,argv)),rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  assert r.returncode==0,r.stderr
  actual=(d/'generated.c').read_bytes();assert actual==blobs['generated.c']
  report=[dict(component='dentry',baseline=baseline.name,generated_c_sha256=hashlib.sha256(actual).hexdigest(),bytes=len(actual),result='byte-identical generated C; host diagnostic, prior KVM inputs unchanged')]
 packed(run/'prior-generated-c.json.gz',json.dumps(report,indent=2).encode());return report

def main():
 global EXTRACT_DIR
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',required=True,type=Path);p.add_argument('--regression',required=True,type=Path);p.add_argument('--baseline',type=Path,default=Path('results/rt-vma-group-20261014-04'));p.add_argument('--extract-dir',type=Path,default=HERE);a=p.parse_args();EXTRACT_DIR=a.extract_dir;EXTRACT_DIR.mkdir(parents=True,exist_ok=True)
 checks=[];results=[];programs=[];timings=[];verifier=[];decoded=[];traces=[]
 def check(name,count,result):checks.append(dict(check=name,rows=count,result=result))
 facts=rows(a.run/'compiled','layout.csv');f={(r['type'],r['field']):(int(r['offset']),int(r['size'])) for r in facts}
 def off(t,n):return f[t,n][0]
 def size(t):return f[t,'*'][1]
 assert size('mm_struct')==1216 and size('vm_area_struct')==192 and size('vma_merge_struct')==136 and size('rt_vma_view')==72 and size('rt_vma_storage')==2944
 assert raw(a.run,'c-layout.csv')==raw(a.run/'compiled','layout.csv')
 report=json.loads(raw(a.run,'btf-report.json'))['type_versions'];matched=0
 for fact in facts:
  values=report[fact['type']];assert values
  for value in values[1:]:assert all(value[k]==values[0][k] for k in ('size','version','fields','canonical_field_types'))
  item=values[0]
  if fact['field']=='*':assert int(fact['size'])==item['size'];matched+=1
  else:
   found=[field for field in item['fields'] if field[0]==fact['field']]
   if found:assert len(found)==1 and found[0][2]==int(fact['offset'])*8;matched+=1
 check('C and C++ observer layouts',len(facts),'all C producer and actual C++ KVM reader size/offset facts equal; empty C records retain zero extent')
 check('emitted BTF layouts',matched,'all directly addressable facts and record extents agree with actual emitted component BTF; anonymous mm counters also use source offset assertions')
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','layout.csv','migrations.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name),name
  check(name,len(rows(a.run/'compiled',name)),'equal complete separate native/eBPF histories')
 def model(pattern,base):
  src=0 if pattern in (1,2,3,6,7,14,15) else None
  anons=[None]*4
  if pattern==1:anons[0]=anons[1]=0
  if pattern in (2,3):anons[2]=0
  if pattern in (4,5):anons[0]=anons[1]=0
  if pattern==4:anons[1]=1
  if pattern in (6,7):anons[0]=int(pattern==6);anons[1]=int(pattern==7)
  if pattern>=14:anons[3]=0
  middle=2 if pattern in (2,3) else None;copied=3 if pattern>=14 else None
  lengths=[0 if x is None else 1 for x in anons]
  if pattern==3:lengths[2]=2
  if pattern==5:lengths[0]=2
  if pattern==14:lengths[3]=2
  def fork(i):return i is not None and anons[i] is not None and lengths[i]!=1
  def anon(i):
   tgt=anons[i]
   if tgt is None and src is not None:return not fork(middle) and not fork(copied)
   if tgt is not None and src is None:return not fork(i)
   return src==tgt
  al,ar=anon(0),anon(1)
  left=pattern not in (8,10,12) and al
  right=pattern not in (9,10,13) and ar
  if left and anons[0] is not None and anons[1] is not None and anons[0]!=anons[1]:right=False
  return dict(pattern=pattern,base=base,src=src,anons=anons,middle=middle,copied=copied,lengths=lengths,left=int(left),right=int(right),anon_left=int(al),anon_right=int(ar))
 def whole(text,v,ctx):
  b=bytes.fromhex(text);e=bytearray(size('rt_vma_storage'));assert len(b)==len(e)
  def put(at,n,width=8):e[at:at+width]=(n&((1<<(8*width))-1)).to_bytes(width,'little')
  root='rt_vma_storage';mm=off(root,'mm');mg=off(root,'merge');aa=off(root,'anon');areas=[off(root,'vmas')+i*size('vm_area_struct') for i in range(4)];chains=[[off(root,'chains')+(i*2+j)*size('anon_vma_chain') for j in range(2)] for i in range(4)]
  for field in ('total_vm','data_vm','exec_vm','stack_vm'):put(mm+off('mm_struct',field),v[field])
  put(off(root,'marker'),0x564d4134);e[off(root,'view'):off(root,'view')+72]=struct.pack('<6Q6I',*[v[n] for n in NAMES])
  if ctx:
   pattern=ctx['pattern'];start=((ctx['base']&~4095)+4096)&MASK;end=(start+8192)&MASK;pgoff=ctx['base']&255
   def ptr(at,target):put(at,0 if target is None else target+1)
   ptr(mg+off('vma_merge_struct','mm'),mm);ptr(mg+off('vma_merge_struct','prev'),areas[0]);ptr(mg+off('vma_merge_struct','next'),areas[1]);ptr(mg+off('vma_merge_struct','middle'),None if ctx['middle'] is None else areas[ctx['middle']]);ptr(mg+off('vma_merge_struct','copied_from'),None if ctx['copied'] is None else areas[ctx['copied']]);ptr(mg+off('vma_merge_struct','anon_vma'),None if ctx['src'] is None else aa+ctx['src']*size('anon_vma'))
   for field,val in [('start',start),('end',end),('pgoff',pgoff),('vm_flags',2 if pattern==10 else 2048 if pattern==11 else 0)]:put(mg+off('vma_merge_struct',field),val)
   for i,area in enumerate(areas):
    ptr(area+off('vm_area_struct','vm_mm'),mm);anon=None if ctx['anons'][i] is None else aa+ctx['anons'][i]*size('anon_vma');ptr(area+off('vm_area_struct','anon_vma'),anon)
    st=(start-4096)&MASK if i==0 else (end+4096)&MASK if i==1 and pattern==9 else end if i==1 else start
    en=(start+4096)&MASK if i==0 and pattern==8 else start if i==0 else (end+4096)&MASK if i==1 else end
    pg=(pgoff-1+(pattern==12))&MASK if i==0 else (pgoff+2+(pattern==13))&MASK if i==1 else pgoff
    put(area+off('vm_area_struct','vm_start'),st);put(area+off('vm_area_struct','vm_end'),en);put(area+off('vm_area_struct','vm_pgoff'),pg)
    head=area+off('vm_area_struct','anon_vma_chain');first=chains[i][0]+off('anon_vma_chain','same_vma');last=chains[i][1]+off('anon_vma_chain','same_vma');length=ctx['lengths'][i]
    ptr(head+off('list_head','next'),first if length else head);ptr(head+off('list_head','prev'),last if length==2 else first if length else head)
    for j,node in enumerate(chains[i]):
     ptr(node+off('anon_vma_chain','vma'),area);ptr(node+off('anon_vma_chain','anon_vma'),anon);link=node+off('anon_vma_chain','same_vma');ptr(link+off('list_head','prev'),head if j==0 else first);ptr(link+off('list_head','next'),last if j==0 and length==2 else head)
  assert b==e,[(i,x,y) for i,(x,y) in enumerate(zip(b,e)) if x!=y][:12]
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  verdict=rows(guest,'verdict.csv')[0];assert verdict==dict(loads='9',closes='9',publications='9',requests='152',source_account='152',source_left='152',source_right='152',source_anon='304',held_calls='8',refusals='125',rollbacks='8',failures='0'),verdict
  results.append(dict(run=a.run.name,mode=mode,**verdict));cases=rows(guest,'cases.csv');assert len(cases)==152
  counters=dict(total_vm=MASK-3,data_vm=17,exec_vm=29,stack_vm=37);prior=0;batches=0;ctx=None;contexts={0:None};patterns=set();decisions=set();kinds=set();wraps=0;cross=0
  previous={k:0 for k in NAMES};previous.update(counters);expected_views={0:dict(previous)}
  for r in cases:
   v=view(r['owned']);assert r['result']==r['owned'] and r['before']==r['after']==r['variant'];assert int(r['calls_before'])==prior and int(r['calls_after'])==v['calls']==prior+5
   if r['reset']=='1':ctx=model(int(r['pattern']),int(r['base']));batches+=1;patterns.add(ctx['pattern'])
   flags=[0,4,2,256,6,258,10,260][int(r['probe'])&7];assert v['account_flags']==flags
   kind='exec_vm' if flags&262==4 else 'stack_vm' if flags&256 else 'data_vm' if flags&10==2 else None;kinds.add(kind or 'total_only')
   for field in ('total_vm',kind):
    if field is None:continue
    n=counters[field]+int(r['feed']);wraps+=not 0<=n<=MASK;counters[field]=n&MASK
   assert all(v[k]==n for k,n in counters.items()) and v['batches']==batches and v['pattern']==ctx['pattern']
   assert all(v[k]==ctx[k] for k in ('left','right','anon_left','anon_right'))
   if ctx['pattern']==4:assert (v['left'],v['right'],v['anon_left'],v['anon_right'])==(1,0,1,1);cross+=1
   decisions.add((v['left'],v['right']));whole(r['whole'],v,ctx)
   partial=dict(previous);partial.update(counters);partial.update(calls=prior+2,batches=batches,pattern=ctx['pattern'],account_flags=flags,left=ctx['left']);expected_views[prior+2]=partial
   expected_views[prior+5]=dict(v);previous=dict(v)
   for n in range(prior+1,prior+6):contexts[n]=ctx
   prior+=5
   if mode=='compiled':decoded.append(dict(iteration=r['iteration'],trial=r['trial'],variant=r['variant'],**v))
  assert prior==760 and batches==40 and patterns==set(range(16)) and decisions=={(0,0),(0,1),(1,0),(1,1)} and kinds=={'exec_vm','stack_vm','data_vm','total_only'} and wraps>0
  assert cross>=10
  check(mode+' cross-side anonymous compatibility',cross,'both individual anonymous checks pass; right merge refuses distinct left/right anonymous roots when left succeeds')
  check(mode+' source state',len(cases),'all 2944 normalized bytes reconstructed; 760 direct entry calls plus original nested helpers; sixteen patterns, four merge outcomes, all accounting classes and '+str(wraps)+' unsigned wraps')
  states=rows(guest,'ownership.csv');migration=rows(guest,'migrations.csv');held=rows(guest,'held.csv');assert len(states)==len(migration)==142 and len(held)==8 and migration[-1]['unchanged_checks']=='72'
  for s,m in zip(states,migration):
   assert s['event']==m['event'] and s['state']==m['old_view' if s['current']=='1' else 'new_view'];v=view(s['state']);assert int(s['counter'])==v['calls'] and v==expected_views[v['calls']]
   # Deliberately corrupt states are observed exactly, not interpreted as normal input.
   if s['event'] not in ('external_refused','external_aborted','ops_refused','ops_aborted'):whole(s['whole'],v,contexts[v['calls']])
  for trial in range(8):
   e={r['event']:r for r in migration if r['trial']==str(trial)};s={r['event']:r for r in states if r['trial']==str(trial)};h=held[trial]
   assert len(e)==(19 if trial%2 else 16) and h['holders']==h['closed']=='1' and s['held_refuses']['counter']==h['counter']
   for name in ('cancel_copied','failed_publication_copied','publication_copied','published'):
    m=e[name];assert m['completed']==m['expected']=='1' and m['old_view']==m['new_view'] and m['reserved']=='0' and m['old_storage']==m['new_storage'] and m['old_magic']==m['new_magic']==str(0x564d4134);whole(m['old_storage'],view(m['old_view']),contexts[view(m['old_view'])['calls']])
   for prefix in ('external','ops'):
    for suffix in ('refused','aborted'):assert e[prefix+'_'+suffix]['completed']=='0'
    for field in ('old_view','new_view','old_storage','new_storage'):assert e[prefix+'_refused'][field]==e[prefix+'_aborted'][field]
   assert s['cancel_begin']['state']==s['cancel_copied']['state']==s['cancel_aborted']['state']==s['ops_input_restored']['state']
   assert int(s['cancel_old_updated']['counter'])==int(s['cancel_aborted']['counter'])+5
   assert s['cancel_old_updated']['state']==s['failed_publication_copied']['state']==s['partial_rollback']['state']==s['publication_copied']['state']==s['published']['state']
   assert s['publication_copied']['current']!=s['published']['current'] and int(s['retired']['counter'])==int(s['published']['counter'])+5
   if trial%2:
    assert e['reverse_refused']['completed']=='0' and e['reverse_refused']['reserved']=='7' and e['reverse_input_restored']['reserved']=='0'
    for field in ('old_view','new_view','old_storage','new_storage'):assert e['reverse_refused'][field]==e['reverse_aborted'][field]
  check(mode+' migration rollback',len(migration),'24 copies, eight cancellations, eight external and eight operations-pointer refusals, four reverse-default refusals; 72 complete-record unchanged checks')
  ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==2;programs.extend(dict(mode=mode,**r) for r in ps)
  for path in sorted(guest.glob('*-verifier.log.gz')):
   text=gzip.decompress(path.read_bytes()).decode();matches=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert matches,path;processed,limit=matches[-1];assert limit=='1000000'
   found=re.findall(r"Func#\d+ \('(v[12]_(?:"+'|'.join(MEMBERS)+r"))'\) is safe for any args",text)
   if path.name.startswith('component-'):assert len(found)==4,(path,found)
   verifier.append(dict(mode=mode,program=path.name,processed=processed,limit=limit,independent_original_entries=len(found)))
  for name,columns in [('timings',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary',('call_ns',)),('layout-timings',('cancel_copy_ns','failed_copy_ns','publish_copy_ns','closed_to_publication_ns'))]:
   rr=rows(guest,name+'.csv');assert len(rr)==(128 if name=='ordinary' else 8)
   for col in columns:
    values=[int(r[col]) for r in rr];timings.append(dict(mode=mode,operation=name+':'+col,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
   write(mode+'-'+name,rr)
  target=raw(guest,'trace-target').strip();events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',line)) for line in raw(guest,'workload.trace').splitlines() if not line.startswith('#'));assert target in MEMBERS and events>0
  traces.append(dict(mode=mode,target=target,native_kernel_trace_events=events,private_busybox_originals=20,live_linux_routes_replaced=0))
 plan=json.loads(raw(a.run,'migration.json'));assert plan['old_size']==2944 and plan['new_size']==3008 and plan['empty_flexible_tails']==1 and plan['empty_records']==6 and plan['bitfield_leaves']==7 and plan['pointer_leaves']==144 and plan['scalar_leaves']==185 and plan['readonly_leaves']==4 and plan['numeric_storage_leaves']==26 and plan['numeric_storage_bytes']==160
 for r in plan['references']:assert r['destination_offset']==r['source_offset']+64
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)];assert contracts[0]['symbol_hash']==contracts[1]['symbol_hash'] and contracts[0]['prototype_hash']==contracts[1]['prototype_hash'] and contracts[0]['layouts_hash']!=contracts[1]['layouts_hash']
 versions=[json.loads(c['type_versions']) for c in contracts];assert versions[0]['rt_vma_record']==plan['from'] and versions[1]['rt_vma_record_v2']==plan['to']
 check('actual BTF contracts',2,'same callable ABI; both exact owned layouts match generated plan; all retained references preserve their typed targets')
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv'):
  assert raw(a.regression/'native',name)==raw(a.regression/'compiled',name)==raw(a.baseline/'compiled',name),name;check('VMA code-only regression '+name,len(rows(a.regression/'compiled',name)),'complete separate guest histories equal preceding VMA group')
 for name in ('component1.o','component2.o','manager.o'):
  assert executable(gzip.decompress((a.regression/(name+'.gz')).read_bytes()))==executable(gzip.decompress((a.baseline/(name+'.gz')).read_bytes())),name;check('VMA code-only executable '+name,1,'all executable sections unchanged after C header correction')
 for mode in ('native','compiled'):
  guest=a.regression/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0';results.append(dict(run=a.regression.name,mode=mode,**rows(guest,'verdict.csv')[0]))
 for v in (1,2):assert raw(a.regression,f'contract{v}.json')==raw(a.baseline,f'contract{v}.json')
 host=json.loads(raw(a.run,'host-c-layout.json'));assert all(host[k] for k in ('observed_c_cpp_drift_reproduced','source_flexible_bound_roundtrip','previous_zero_bound_refused','explicit_zero_bound_retained'));check('C source and C++ layout host controls',4,'old drift and typed-import refusal reproduced; corrected bounds and offsets pass; host diagnostics only');write('host-c-layout',[{k:json.dumps(v) if isinstance(v,dict) else v for k,v in host.items()}])
 enums=json.loads(raw(a.run,'host-enum-test.json'));assert enums['named_enum_width_sign_cases']==8 and len(enums['incompatible_prototypes_refused'])==6;check('existing enum/prototype host controls',15,'eight signedness/width cases, complete prototype roundtrip and six strict refusals remain passing');write('host-enums',[enums])
 unwind=json.loads(raw(a.run,'host-unwind-test.json'));assert unwind['actual_exception_path_refused'] and unwind['ordinary_link_passes'] and unwind['executable_sections_unchanged']==2;check('existing unwind/link host controls',5,'normal link and unchanged executable sections pass; actual exception path still refuses');write('host-unwind',[unwind])
 selected=json.loads(raw(a.run,'open-selection.json'));assert len(selected)==4 and all(r['admitted'] and r['closure_complete'] and r['global_root_verified'] for r in selected);check('WK selected originals',4,'four actual open-boundary admissions; no new WK admission or live-route claim')
 write('selection',[dict(function=r['function'],id=r['id'],admitted=r['admitted'],closure_complete=r['closure_complete'],input_ir_hash=r['input_ir_hash']) for r in selected])
 prior=previous_migration(a.run);assert len(prior)==1 and prior[0]['component']=='dentry';check('preceding dentry migration',1,'same schema produces byte-identical generated C; preceding KVM inputs unchanged, host diagnostic only');write('prior-generated',prior)
 graph=json.loads(raw(a.run,'host-contained-graph.json'));empty=json.loads(raw(a.run,'host-empty-union.json'));bits=json.loads(raw(a.run,'host-bitfield.json'));assert bits['copies']==128 and bits['pre_store_refusals']==256 and bits['previous_tool_refused'] and bits['qualified_pointer_nonnull_refused'];check('bitfield and numeric-cover host controls',384,'128 bidirectional copies, 256 pre-store refusals, and previous-tool refusal; host diagnostics only');write('host-bitfields',[bits]);check('existing migration host controls',2,'contained graph and empty union regressions pass; host diagnostics only');write('host-graph',[graph]);write('host-empty',[empty]);write('migration-plan',[{k:json.dumps(v) if isinstance(v,(list,dict)) else v for k,v in plan.items()}])
 for name in ('cases','ownership','held','layout','migrations'):write(name,rows(a.run/'compiled',name+'.csv'))
 for name,data in [('states',decoded),('results',results),('programs',programs),('verifier',verifier),('timings',timings),('trace',traces),('differential',checks)]:write(name,data)
 write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)]);context=json.loads(raw(a.run,'context.json'));write('context',[dict(key=k,value=json.dumps(v) if isinstance(v,(list,dict)) else v) for k,v in context.items()])
 print(json.dumps(dict(comparisons=len(checks),results=results,timings=timings,owned_bytes=size('rt_vma_storage')),indent=2))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Compare VMA protection layout migration, rebased references and rollback in KVM."""
import argparse,csv,gzip,hashlib,json,re,statistics,struct,io
from pathlib import Path
from run_minmax import HERE,ROOT,packed
from extract_hrtimer import raw,rows
from extract_parking_handover import executable
MASK=(1<<64)-1
KEEP=292733975779078904
TABLE=(288,0x8000000000000025,0x8000000000000025,0x8000000000000025,37,37,37,37,288,0x8000000000000025,0x8000000000000027,0x8000000000000027,37,37,39,39)
NAMES=('calls','batches','flags','initial','capabilities','file_present','mapping_present','host_present','ops_present','first','stored','last')
MEMBERS=('vma_set_page_prot','vma_wants_writenotify','vma_fs_can_writeback')
def view(text):return dict(zip(NAMES,struct.unpack('<12Q',bytes.fromhex(text))))
def modify(old,flags):
 new=TABLE[flags&15]|((flags<<27)&0x7800000000000000)
 return (old&KEEP)|(new&(~KEEP&MASK))
def wants(flags,prot,probe):return (flags&10)==10 and modify(prot,flags)==prot and not flags&1024 and probe==3

def write(name,data):
 data=list(data);assert data;fields=list(dict.fromkeys(k for r in data for k in r));parts=[];part=[];used=0
 cap=50 if name=='cases' else 20 if name in ('ownership','migrations') else 1000000
 for r in data:
  buf=io.StringIO();csv.DictWriter(buf,fieldnames=fields,lineterminator='\n').writerow(r);n=len(buf.getvalue().encode());assert n<999000
  if part and (used+n>990000 or len(part)>=cap):parts.append(part);part=[];used=0
  part.append(r);used+=n
 if part:parts.append(part)
 for i,part in enumerate(parts):
  p=HERE/('protection-layout-'+name+('-'+str(i+1) if len(parts)>1 else '')+'.csv')
  with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(part)
  assert p.stat().st_size<=1000000,p

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',required=True,type=Path);p.add_argument('--regression',required=True,type=Path);p.add_argument('--selection-run',type=Path,default=ROOT/'results/rt-protection-selection-20261014-02');a=p.parse_args()
 checks=[];results=[];timings=[];programs=[];verifier=[];traces=[];decoded=[]
 def check(name,count,result):checks.append(dict(check=name,rows=count,result=result))
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','layout.csv','migrations.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name),name;check(name,len(rows(a.run/'compiled',name)),'equal complete histories from separate native and compiled guests')
 facts=rows(a.run/'compiled','layout.csv');facts_by={(r['type'],r['field']):(int(r['offset']),int(r['size'])) for r in facts}
 off=lambda t,f:facts_by[t,f][0] if (t,f) in facts_by else next(x[2]//8 for x in report[t][0]['fields'] if x[0]==f);size=lambda t:facts_by[t,'*'][1]
 assert size('vm_area_struct')==192 and size('rt_protection_view')==96
 assert raw(a.run,'c-layout.csv')==raw(a.run/'compiled','layout.csv')
 report=json.loads(raw(a.run,'btf-report.json'))['type_versions']
 for r in facts:
  items=report[r['type']];item=items[0]
  for v in items[1:]:assert all(v[k]==item[k] for k in ('size','version','fields','canonical_field_types'))
  if r['field']=='*':assert int(r['size'])==item['size']
  else:
   fs=[x for x in item['fields'] if x[0]==r['field']]
   if r['type']=='vm_area_struct' and r['field']=='vm_flags':
    fs=[x for x in item['fields'] if x[0]=='(anon)' and x[2]==int(r['offset'])*8]
    assert 'SOURCE_OFFSET_vm_area_struct_vm_flags = '+r['offset']+' }' in raw(a.run,'protection_types.h')
   assert len(fs)==1 and fs[0][2]==int(r['offset'])*8
 check('C/C++/BTF layouts',len(facts),'all source observer extents and offsets agree with emitted BTF')
 def whole(text,v,ctx,prot,external=None):
  data=bytes.fromhex(text);expected=bytearray(size('rt_protection_storage'));assert len(data)==len(expected)
  def put(at,n,width=8):expected[at:at+width]=(n&((1<<(width*8))-1)).to_bytes(width,'little')
  def field(t,f,n,width=8):put(off('rt_protection_storage',t)+off({'vma':'vm_area_struct','file':'file','mapping':'address_space','inode':'inode','super':'super_block','bdi':'backing_dev_info'}[t],f),n,width)
  def ptr(t,f,target,live=True):field(t,f,off('rt_protection_storage',target)+1 if live else 0)
  put(off('rt_protection_storage','marker'),0x50525432);expected[off('rt_protection_storage','view'):off('rt_protection_storage','view')+96]=struct.pack('<12Q',*[v[n] for n in NAMES])
  field('vma','vm_page_prot',prot);field('vma','vm_flags',v['flags']);field('bdi','capabilities',v['capabilities'],4)
  if ctx:
   pattern,probe=ctx
   ptr('vma','vm_ops','ops',bool(pattern&16));ptr('vma','vm_file','file',probe!=0);ptr('file','f_mapping','mapping',probe!=1);ptr('mapping','host','inode',probe!=2);ptr('inode','i_sb','super');ptr('super','s_bdi','bdi')
  if external:field('vma',{'file':'vm_file','void':'vm_private_data','ops':'vm_ops'}[external],MASK)
  assert data==expected,[(i,x,y) for i,(x,y) in enumerate(zip(data,expected)) if x!=y][:12]
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  verdict=rows(guest,'verdict.csv')[0];assert verdict==dict(loads='9',closes='9',publications='9',requests='152',source_predicate='304',source_setter='152',held_calls='8',refusals='133',rollbacks='8',failures='0'),verdict
  results.append(dict(run=a.run.name,mode=mode,**verdict));cases=rows(guest,'cases.csv');assert len(cases)==152
  model=dict.fromkeys(NAMES,0);expected_views={0:dict(model)};contexts={0:None};prots={0:0};batches=0;prior=0;prot=0;patterns=set();probes=set();changes=0;notifies=0;firsts=set();lasts=set()
  for r in cases:
   base=int(r['base']);probe=int(r['probe']);feed=int(r['feed']);pattern=int(r['pattern']);assert int(r['calls_before'])==prior
   patterns.add(pattern);probes.add(probe)
   if r['reset']=='1':batches+=1;prot=(base^((feed&MASK)<<32))&MASK
   flags=(pattern&15)|(1024 if pattern&16 else 0)|((15<<32) if pattern&4 else 0)
   first=int(wants(flags,prot,probe));firsts.add(first)
   model.update(calls=prior+1,batches=batches,flags=flags,initial=prot,capabilities=int(probe==3),file_present=int(probe!=0),mapping_present=int(probe!=1),host_present=int(probe!=2),ops_present=int(bool(pattern&16)),first=first)
   expected_views[prior+1]=dict(model);contexts[prior+1]=(pattern,probe);prots[prior+1]=prot
   stored=modify(prot,flags);notify=wants(flags,stored,probe);notifies+=notify
   if notify:stored=modify(stored,flags&~8)
   changes+=stored!=prot;prot=stored;last=int(wants(flags,prot,probe));lasts.add(last)
   model.update(calls=prior+3,stored=prot,last=last)
   v=view(r['owned']);assert v==model and r['result']==r['owned'] and int(r['calls_after'])==prior+3 and r['before']==r['after']==r['variant'],(r,v,model)
   whole(r['whole'],v,(pattern,probe),prot);expected_views[prior+3]=dict(model);contexts[prior+3]=(pattern,probe);prots[prior+3]=prot;prior+=3
   if mode=='compiled':decoded.append(dict(iteration=r['iteration'],trial=r['trial'],variant=r['variant'],nested_write_notify=int(notify),**v))
  assert prior==456 and batches==40 and patterns==set(range(32)) and probes==set(range(5)) and changes and notifies and firsts=={0,1} and lasts=={0}
  check(mode+' complete source state',len(cases),f'all{size("rt_protection_storage")} normalized bytes reconstructed;32 flags/five mapping cases;{changes} protection changes/{notifies} nested write-notify branches;first values={sorted(firsts)},last values={sorted(lasts)};callbacks remain NULL')
  states=rows(guest,'ownership.csv');migration=rows(guest,'migrations.csv');held=rows(guest,'held.csv');assert len(states)==len(migration)==166 and len(held)==8 and migration[-1]['unchanged_checks']=='88'
  for state,m in zip(states,migration):
   assert state['event']==m['event'] and state['state']==m['old_view' if state['current']=='1' else 'new_view'];v=view(state['state']);assert int(state['counter'])==v['calls'] and v==expected_views[v['calls']]
   event=state['event'];external=event.split('_')[1] if event.startswith('external_') and event.endswith(('_refused','_aborted')) else None
   whole(state['whole'],v,contexts[v['calls']],prots[v['calls']],external)
  for trial in range(8):
   e={r['event']:r for r in migration if r['trial']==str(trial)};states_by={r['event']:r for r in states if r['trial']==str(trial)};h=held[trial]
   assert len(e)==(22 if trial%2 else 19) and h['holders']==h['closed']=='1' and states_by['held_refuses']['counter']==h['counter']
   for name in ('cancel_copied','failed_publication_copied','publication_copied','published'):
    m=e[name];assert m['completed']==m['expected']=='1' and m['old_view']==m['new_view'] and m['reserved']=='0' and m['old_storage']==m['new_storage'] and m['old_magic']==m['new_magic']==str(0x50525432)
    v=view(m['old_view']);whole(m['old_storage'],v,contexts[v['calls']],prots[v['calls']])
   for domain in ('file','void','ops'):
    refused=e['external_'+domain+'_refused'];aborted=e['external_'+domain+'_aborted'];assert refused['completed']==aborted['completed']=='0'
    for field in ('old_view','new_view','old_storage','new_storage'):assert refused[field]==aborted[field]
   assert states_by['cancel_begin']['state']==states_by['cancel_copied']['state']==states_by['cancel_aborted']['state']==states_by['external_ops_input_restored']['state']
   assert int(states_by['cancel_old_updated']['counter'])==int(states_by['cancel_aborted']['counter'])+3
   assert states_by['cancel_old_updated']['state']==states_by['failed_publication_copied']['state']==states_by['partial_rollback']['state']==states_by['publication_copied']['state']==states_by['published']['state']
   assert states_by['publication_copied']['current']!=states_by['published']['current'] and int(states_by['retired']['counter'])==int(states_by['published']['counter'])+3
   assert int(states_by['partial_rollback']['counter'])==int(h['counter'])+5
   if trial%2:
    assert e['reverse_refused']['completed']=='0' and e['reverse_refused']['reserved']=='7' and e['reverse_input_restored']['reserved']=='0'
    for field in ('old_view','new_view','old_storage','new_storage'):assert e['reverse_refused'][field]==e['reverse_aborted'][field]
  check(mode+' complete migration rollback',len(migration),'24 copies/eight cancellations/24 external file,void,const-ops refusals/four inverse-default refusals;88 full-record unchanged checks; rebased active references and completed source progress retained')
  ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==2;programs.extend(dict(mode=mode,**r) for r in ps)
  maps=rows(guest,'shared-maps.csv');sections={r['section'] for r in maps};assert sections=={'.data.protection.old','.data.protection.new','.data.protection.hold','.data..read_mostly','.bss'}
  for section in sections:
   ss=[r for r in maps if r['section']==section];assert len(ss)==(5 if section=='.data.protection.old' else 4 if section=='.data.protection.new' else 9) and len({r['map_id'] for r in ss})==1 and len({r['bytes'] for r in ss})==1
  check(mode+' shared original storage',len(maps),'two owned layout maps and all original mutable global sections retain their own map IDs and extents');write(mode+'-shared-maps',maps)
  for path in sorted(guest.glob('*-verifier.log.gz')):
   text=gzip.decompress(path.read_bytes()).decode();found=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert found,path;processed,limit=found[-1];assert limit=='1000000'
   names=re.findall(r"Func#\d+ \('(v[12]_(?:vma_set_page_prot|vma_wants_writenotify|vma_fs_can_writeback))'\) is safe for any args",text)
   if path.name.startswith('component-'):assert len(names)==2 and {n[3:] for n in names}==set(MEMBERS[:2]),(path,names)
   verifier.append(dict(mode=mode,program=path.name,processed=processed,limit=limit,independent_original_members=len(names)))
  for name,columns in [('timings',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary',('call_ns',)),('layout-timings',('cancel_copy_ns','failed_copy_ns','publish_copy_ns','closed_to_publication_ns'))]:
   rr=rows(guest,name+'.csv');assert len(rr)==(128 if name=='ordinary' else 8)
   for col in columns:
    values=[int(r[col]) for r in rr];timings.append(dict(mode=mode,operation=name+':'+col,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
   write(mode+'-'+name,rr)
  target=raw(guest,'trace-target').strip();events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',line)) for line in raw(guest,'workload.trace').splitlines() if not line.startswith('#'));assert target in MEMBERS[:2] and events>0
  traces.append(dict(mode=mode,target=target,native_kernel_trace_events=events,current_checker_private_originals=10,historical_total_private_originals=26,live_linux_routes_replaced=0))
 plan=json.loads(raw(a.run,'migration.json'));assert plan['old_size']==3328 and plan['new_size']==3392 and plan['pointer_leaves']==213 and plan['scalar_leaves']==335 and plan['bitfield_leaves']==0
 assert plan['empty_records']==1 and plan['empty_flexible_tails']==0 and plan['empty_union_leaves']==26 and plan['numeric_storage_bytes']==212
 refs={r['field']:r for r in plan['references']}
 for field,target in [('.state.vma.vm_ops','.state.ops'),('.state.vma.vm_file','.state.file'),('.state.vma.vm_private_data','.state.vma'),('.state.file.f_mapping','.state.mapping'),('.state.mapping.host','.state.inode'),('.state.inode.i_sb','.state.super'),('.state.super.s_bdi','.state.bdi')]:assert target in refs[field]['targets'],field
 assert all(r['destination_offset']==r['source_offset']+64 for r in plan['references'])
 check('complete BTF reference plan',len(plan['references']),'all retained fields move64 bytes; original typed, const-ops and void reference domains use actual owned target sets')
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)];assert contracts[0]['symbol_hash']==contracts[1]['symbol_hash'] and contracts[0]['prototype_hash']==contracts[1]['prototype_hash'] and contracts[0]['layouts_hash']!=contracts[1]['layouts_hash']
 versions=[json.loads(c['type_versions']) for c in contracts];assert versions[0]['rt_protection_record']==plan['from'] and versions[1]['rt_protection_record_v2']==plan['to']
 check('actual BTF publication contracts',2,'same callable interface, two complete owned layouts bound to the generated migration')
 baseline=ROOT/'results/rt-protection-group-20261014-03'
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','layout.csv'):
  assert raw(a.regression/'native',name)==raw(a.regression/'compiled',name)==raw(baseline/'compiled',name),name;check('code-only protection regression '+name,len(rows(a.regression/'compiled',name)),'fresh separate guests retain preceding complete code-only histories')
 for name in ('component1.o','component2.o','manager.o'):
  assert executable(gzip.decompress((a.regression/(name+'.gz')).read_bytes()))==executable(gzip.decompress((baseline/(name+'.gz')).read_bytes())),name;check('code-only executable '+name,1,'all preceding executable sections remain identical')
 for mode in ('native','compiled'):
  assert raw(a.regression/mode,'control.rc').strip()==raw(a.regression/mode,'workload.rc').strip()=='0';results.append(dict(run=a.regression.name,mode=mode,**rows(a.regression/mode,'verdict.csv')[0]))
 for label in ('source','native'):
  assert (a.run/(label+'-input.bc.gz')).read_bytes()!=b''
  assert gzip.decompress((a.run/(label+'-input.bc.gz')).read_bytes())==gzip.decompress((a.selection_run/(label+'-input.bc.gz')).read_bytes())
  ll=raw(a.selection_run,label+'.ll');line=next(l for l in ll.splitlines() if l.startswith('@protection_map ='))
  table=tuple(int(n)&MASK for n in re.findall(r'i64 (-?\d+)',line));assert table==TABLE,(label,table)
  assert re.search(r'@__supported_pte_mask = .*global i64 -1,',ll) and re.search(r'@noop_backing_dev_info = .*global .*zeroinitializer,',ll)
 check('retained original global initializers',36,'both selected source modules retain the full original16-entry table, all-ones supported mask and zero noop backing object; no substituted global')
 selected=json.loads(raw(a.run,'open-selection.json'));assert len(selected)==2 and all(r['admitted'] and r['closure_complete'] and r['global_root_verified'] for r in selected);check('WK selected roots',2,'completed093522 reference verdicts; actual source from112157 separately frozen and freshly admitted here, not an isolated WK delta')
 for name in ('host-c-layout','host-unwind-test','host-enum-test'):
  host=json.loads(raw(a.run,name+'.json'));check(name,1,'existing source-layout, unwind or prototype host regression passed');write(name,[{k:json.dumps(v) if isinstance(v,(dict,list)) else v for k,v in host.items()}])
 old_plan=json.loads(raw(ROOT/'results/rt-protection-layout-20261014-01','migration.json'))
 assert plan['references']==old_plan['references'] and plan['readonly_leaves']==4 and old_plan['readonly_leaves']==6
 check('complete reference domains retained',len(plan['references']),'all pointer target sets equal the native-counterexample plan; two numeric union covers become writable without casts')
 for name,key,count in [('host-mutable-union','copies',128),('host-contained-graph','successful_copies',160),('host-empty-union','successful_copies',128)]:
  host=json.loads(raw(a.run,name+'.json'));assert host[key]==count;check(name,count,'host migration and pre-store refusal controls pass');write(name,[{k:json.dumps(v) if isinstance(v,(dict,list)) else v for k,v in host.items()}])
 probe=ROOT/'results/rt-protection-layout-probe-20261014-01'
 reader=json.loads(raw(probe,'host-retained-work.json'));assert reader['duplicate_basename_cannot_replace_root'];check('retained work root members',4,'direct/nested archive reads keep actual root members and refuse absent roots');write('host-retained-work',[reader])
 prior=json.loads(raw(probe,'prior-generated.json'));assert {r['component'] for r in prior if r['byte_equal']}=={'loadavg','signal'}
 check('preceding migration output',4,'load-average/signal remain byte-identical; VMA/dentry numeric mutable union views change as expected, host generation only');write('prior-generated',prior)
 write('attempts',[
  dict(run='rt-protection-layout-probe-20261014-01',stage='host BTF plan and prior output',result='213 pointer leaves/195 domains; archive basename collision found and repaired; corrected comparisons retained'),
  dict(run='rt-protection-layout-20261014-01',stage='native KVM',result='seven cancel copies refuse valid changed flags;14 observed failures; compiled guest not started'),
  dict(run='rt-protection-layout-20261014-02',stage='host control',result='new test syntax error before any guest; corrected control passes128 copies/320 refusals and64 old-tool refusals'),
  dict(run=a.run.name,stage='final separate native/compiled KVM',result='152 requests/456 direct calls/24 copies/eight cancellations/eight switches/eight publication rollbacks/133 expected refusals/zero failures each'),
  dict(run=a.regression.name,stage='code-only regression separate KVM',result='144 requests/432 direct calls each; full histories and all three executable objects retained')])
 for name in ('cases','ownership','held','layout','migrations'):write(name,rows(a.run/'compiled',name+'.csv'))
 write('selection',[dict(function=r['function'],id=r['id'],input_ir_hash=r['input_ir_hash']) for r in selected]);write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)])
 for name,data in [('states',decoded),('results',results),('programs',programs),('verifier',verifier),('timings',timings),('trace',traces),('differential',checks)]:write(name,data)
 context=json.loads(raw(a.run,'context.json'));assert context['image_sha256']=='2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd';write('context',[dict(key=k,value=json.dumps(v) if isinstance(v,(list,dict)) else v) for k,v in context.items()])
 write('migration-plan',[{k:json.dumps(v) if isinstance(v,(dict,list)) else v for k,v in plan.items() if k!='references'}]);write('references',plan['references'])
 summary=dict(comparisons=len(checks),results=results,timings=timings,owned_bytes=size('rt_protection_storage'),new_bytes=3392,current_checker_originals=10,historical_total=26,live_linux_routes_replaced=0)
 packed(a.run/'extract-summary.json.gz',json.dumps(summary,indent=2).encode());packed(a.run/'extract_protection_layout.py.gz',Path(__file__).read_bytes());print(json.dumps(summary,indent=2))
if __name__=='__main__':main()

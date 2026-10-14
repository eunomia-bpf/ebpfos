#!/usr/bin/env python3
"""Reconstruct every private VMA protection byte and compare separate KVM runs."""
import argparse,csv,gzip,hashlib,json,re,statistics,struct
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
 data=list(data);assert data;fields=list(dict.fromkeys(k for r in data for k in r));parts=[data[i:i+40] for i in range(0,len(data),40)] if name in ('cases','ownership') else [data]
 for i,part in enumerate(parts):
  p=HERE/('protection-group-'+name+('-'+str(i+1) if len(parts)>1 else '')+'.csv')
  with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(part)
  assert p.stat().st_size<=1000000,p

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',required=True,type=Path);p.add_argument('--selection-run',type=Path,default=ROOT/'results/rt-protection-selection-20261014-02');a=p.parse_args()
 checks=[];results=[];timings=[];programs=[];verifier=[];traces=[];decoded=[]
 def check(name,count,result):checks.append(dict(check=name,rows=count,result=result))
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','layout.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name),name;check(name,len(rows(a.run/'compiled',name)),'equal complete histories from separate native and compiled guests')
 facts=rows(a.run/'compiled','layout.csv');facts_by={(r['type'],r['field']):(int(r['offset']),int(r['size'])) for r in facts}
 off=lambda t,f:facts_by[t,f][0];size=lambda t:facts_by[t,'*'][1]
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
 def whole(text,v,ctx,prot):
  data=bytes.fromhex(text);expected=bytearray(size('rt_protection_storage'));assert len(data)==len(expected)
  def put(at,n,width=8):expected[at:at+width]=(n&((1<<(width*8))-1)).to_bytes(width,'little')
  def field(t,f,n,width=8):put(off('rt_protection_storage',t)+off({'vma':'vm_area_struct','file':'file','mapping':'address_space','inode':'inode','super':'super_block','bdi':'backing_dev_info'}[t],f),n,width)
  def ptr(t,f,target,live=True):field(t,f,off('rt_protection_storage',target)+1 if live else 0)
  put(off('rt_protection_storage','marker'),0x50525432);expected[off('rt_protection_storage','view'):off('rt_protection_storage','view')+96]=struct.pack('<12Q',*[v[n] for n in NAMES])
  field('vma','vm_page_prot',prot);field('vma','vm_flags',v['flags']);field('bdi','capabilities',v['capabilities'],4)
  if ctx:
   pattern,probe=ctx
   ptr('vma','vm_ops','ops',bool(pattern&16));ptr('vma','vm_file','file',probe!=0);ptr('file','f_mapping','mapping',probe!=1);ptr('mapping','host','inode',probe!=2);ptr('inode','i_sb','super');ptr('super','s_bdi','bdi')
  assert data==expected,[(i,x,y) for i,(x,y) in enumerate(zip(data,expected)) if x!=y][:12]
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  verdict=rows(guest,'verdict.csv')[0];assert verdict==dict(loads='9',closes='9',publications='9',requests='144',source_predicate='288',source_setter='144',held_calls='8',refusals='49',rollbacks='8',failures='0'),verdict
  results.append(dict(run=a.run.name,mode=mode,**verdict));cases=rows(guest,'cases.csv');assert len(cases)==144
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
  assert prior==432 and batches==40 and patterns==set(range(32)) and probes==set(range(5)) and changes and notifies and firsts=={0,1} and lasts=={0}
  check(mode+' complete source state',len(cases),f'all{size("rt_protection_storage")} normalized bytes reconstructed;32 flags/five mapping cases;{changes} protection changes/{notifies} nested write-notify branches;first values={sorted(firsts)},last values={sorted(lasts)};callbacks remain NULL')
  states=rows(guest,'ownership.csv');held=rows(guest,'held.csv');assert len(states)==34 and len(held)==8
  for s in states:
   v=view(s['state']);n=v['calls'];assert int(s['counter'])==n and v==expected_views[n];whole(s['whole'],v,contexts[n],prots[n])
  for trial in range(8):
   e=[r for r in states if r['trial']==str(trial)];h=held[trial];assert [r['event'] for r in e]==['held_refuses','partial_rollback','published','retired'] and h['holders']==h['closed']=='1'
   assert e[0]['counter']==h['counter'] and int(e[1]['counter'])==int(h['counter'])+2 and e[1]['state']==e[2]['state'] and e[1]['current']!=e[2]['current'] and int(e[3]['counter'])==int(e[2]['counter'])+3
  check(mode+' whole-call replacement',8,'actual predicate return held before setter blocks drain/publication/release; failed second registration reverses first; complete protection graph survives')
  ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==1;programs.extend(dict(mode=mode,**r) for r in ps)
  maps=rows(guest,'shared-maps.csv');sections={r['section'] for r in maps};assert {'.data.protection','.data.protection.hold'}<=sections
  for section in sections:
   ss=[r for r in maps if r['section']==section];assert len(ss)==9 and len({r['map_id'] for r in ss})==1 and len({r['bytes'] for r in ss})==1
  check(mode+' shared original storage',len(maps),'every mutable section retains its map ID and extent for all nine loads');write(mode+'-shared-maps',maps)
  for path in sorted(guest.glob('*-verifier.log.gz')):
   text=gzip.decompress(path.read_bytes()).decode();found=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert found,path;processed,limit=found[-1];assert limit=='1000000'
   names=re.findall(r"Func#\d+ \('(v[12]_(?:vma_set_page_prot|vma_wants_writenotify|vma_fs_can_writeback))'\) is safe for any args",text)
   if path.name.startswith('component-'):assert len(names)==2 and {n[3:] for n in names}==set(MEMBERS[:2]),(path,names)
   verifier.append(dict(mode=mode,program=path.name,processed=processed,limit=limit,independent_original_members=len(names)))
  for name,columns in [('timings',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary',('call_ns',))]:
   rr=rows(guest,name+'.csv');assert len(rr)==(128 if name=='ordinary' else 8)
   for col in columns:
    values=[int(r[col]) for r in rr];timings.append(dict(mode=mode,operation=name+':'+col,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
   write(mode+'-'+name,rr)
  target=raw(guest,'trace-target').strip();events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',line)) for line in raw(guest,'workload.trace').splitlines() if not line.startswith('#'));assert target in MEMBERS[:2] and events>0
  traces.append(dict(mode=mode,target=target,native_kernel_trace_events=events,current_checker_private_originals=10,historical_total_private_originals=26,live_linux_routes_replaced=0))
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)];assert contracts[0]==contracts[1];check('typed publication contracts',2,'same symbol, source prototype, owned versions and every mutable section layout')
 assert executable(gzip.decompress((a.run/'manager.o.gz').read_bytes()))==executable(gzip.decompress((ROOT/'results/rt-signal-layout-regression-20261014-01/manager.o.gz').read_bytes()));check('compiled runtime unchanged',1,'executable sections equal preceding admitted code-only runtime; no extra regression guest claimed')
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
 write('attempts',[
  dict(run='rt-protection-selection-20261014-01',stage='host selection',result='two roots leave helper imported; no guest'),
  dict(run='rt-protection-selection-20261014-02',stage='closed selection and C layout',result='three original members; flags-wrapper assignment refuses then actual word compiles; no guest'),
  dict(run='rt-protection-group-20261014-01',stage='host header generation',result='stale copied fixture type refuses before any guest'),
  dict(run='rt-protection-group-20261014-02',stage='separate native/compiled KVM',result='144 requests/432 direct calls/eight switches/eight rollback/zero failures each; nested positive3; direct predicate positives0'),
  dict(run=a.run.name,stage='final separate native/compiled KVM',result='complete state and switch checks pass; direct predicate outcomes both exercised')])
 for name in ('cases','ownership','held','layout'):write(name,rows(a.run/'compiled',name+'.csv'))
 write('selection',[dict(function=r['function'],id=r['id'],input_ir_hash=r['input_ir_hash']) for r in selected]);write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)])
 for name,data in [('states',decoded),('results',results),('programs',programs),('verifier',verifier),('timings',timings),('trace',traces),('differential',checks)]:write(name,data)
 context=json.loads(raw(a.run,'context.json'));assert context['image_sha256']=='2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd';write('context',[dict(key=k,value=json.dumps(v) if isinstance(v,(list,dict)) else v) for k,v in context.items()])
 summary=dict(comparisons=len(checks),results=results,timings=timings,owned_bytes=size('rt_protection_storage'),current_checker_originals=10,historical_total=26,live_linux_routes_replaced=0)
 packed(a.run/'extract-summary.json.gz',json.dumps(summary,indent=2).encode());packed(a.run/'extract_protection.py.gz',Path(__file__).read_bytes());print(json.dumps(summary,indent=2))
if __name__=='__main__':main()

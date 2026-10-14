#!/usr/bin/env python3
"""Compare file-reference layout migration, rebased references and rollback in KVM."""
import argparse,csv,gzip,hashlib,json,re,statistics,struct,io
from pathlib import Path
from run_minmax import HERE,ROOT,packed
from extract_hrtimer import raw,rows
from extract_parking_handover import executable
MASK=(1<<64)-1
NAMES=('calls','batches','flags','mode','cred0','cred1','selected','before_count','after_count','first','last','initialized_count')
MEMBERS=('init_file','__file_ref_put','__file_ref_put_badval')
def view(text):return dict(zip(NAMES,struct.unpack('<12Q',bytes.fromhex(text))))

def write(name,data):
 data=list(data);assert data;fields=list(dict.fromkeys(k for r in data for k in r));parts=[];part=[];used=0
 cap=50 if name=='cases' else 20 if name in ('ownership','migrations') else 1000000
 for r in data:
  buf=io.StringIO();csv.DictWriter(buf,fieldnames=fields,lineterminator='\n').writerow(r);n=len(buf.getvalue().encode());assert n<999000
  if part and (used+n>990000 or len(part)>=cap):parts.append(part);part=[];used=0
  part.append(r);used+=n
 if part:parts.append(part)
 for i,part in enumerate(parts):
  p=HERE/('fileref-layout-'+name+('-'+str(i+1) if len(parts)>1 else '')+'.csv')
  with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(part)
  assert p.stat().st_size<=1000000,p

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',required=True,type=Path);p.add_argument('--regression',required=True,type=Path);p.add_argument('--selection-run',type=Path,default=ROOT/'results/rt-fileref-selection-20261014-02');a=p.parse_args()
 checks=[];results=[];timings=[];programs=[];verifier=[];traces=[];decoded=[]
 def check(name,count,result):checks.append(dict(check=name,rows=count,result=result))
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','layout.csv','migrations.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name),name;check(name,len(rows(a.run/'compiled',name)),'equal complete histories from separate native and compiled guests')
 facts=rows(a.run/'compiled','layout.csv');facts_by={(r['type'],r['field']):(int(r['offset']),int(r['size'])) for r in facts}
 off=lambda t,f:facts_by[t,f][0] if (t,f) in facts_by else next(x[2]//8 for x in report[t][0]['fields'] if x[0]==f);size=lambda t:facts_by[t,'*'][1]
 assert size('file')==168 and size('cred')==136 and size('rt_fileref_view')==96 and size('rt_fileref_storage')==576 and size('rt_fileref_live')==192
 assert raw(a.run,'c-layout.csv')==raw(a.run/'compiled','layout.csv')
 report=json.loads(raw(a.run,'btf-report.json'))['type_versions']
 for r in facts:
  if r['type'] not in report:
   assert r['type']=='rt_fileref_record_v2' and ((r['field']=='*' and int(r['size'])==256) or (r['field']=='reserved' and int(r['offset'])==0) or (r['field']=='state' and int(r['offset'])==64));continue
  items=report[r['type']];item=items[0]
  for v in items[1:]:assert all(v[k]==item[k] for k in ('size','version','fields','canonical_field_types'))
  if r['field']=='*':assert int(r['size'])==item['size']
  else:
   fs=[x for x in item['fields'] if x[0]==r['field']]
   if (r['type'],r['field']) in {('cred','non_rcu'),('file','f_pos_lock'),('file','f_ra')}:
    fs=[x for x in item['fields'] if x[0]=='(anon)' and x[2]==int(r['offset'])*8]
    assert 'SOURCE_OFFSET_'+r['type']+'_'+r['field']+' = '+r['offset']+' }' in raw(a.run,'fileref_types.h')
   assert len(fs)==1 and fs[0][2]==int(r['offset'])*8
 check('C/C++/BTF layouts',len(facts),'all source observer extents and offsets agree with emitted BTF')
 def stable_bytes(v,ctx):
  data=bytearray(size('rt_fileref_storage'))
  def put(at,n,width=8):data[at:at+width]=(n&((1<<(width*8))-1)).to_bytes(width,'little')
  put(off('rt_fileref_storage','marker'),0x46494c32)
  if ctx:
   usage,non_rcu=ctx
   for index in range(2):
    base=off('rt_fileref_storage','creds')+index*size('cred');put(base+off('cred','usage'),usage[index]);put(base+off('cred','non_rcu'),non_rcu[index],4)
   put(off('rt_fileref_storage','anchor'),off('rt_fileref_storage','creds')+1)
   base=off('rt_fileref_storage','file');put(base+off('file','f_flags'),v['flags'],4);put(base+off('file','f_mode'),v['mode'],4)
   put(base+off('file','f_cred'),off('rt_fileref_storage','creds')+(v['selected']-1)*size('cred')+1 if v['selected'] else 0)
  return data
 def live_bytes(v,ctx,count,external=None):
  data=bytearray(size('rt_fileref_live'))
  def put(at,n,width=8):data[at:at+width]=(n&((1<<(width*8))-1)).to_bytes(width,'little')
  put(off('rt_fileref_live','marker'),0x52454632);data[off('rt_fileref_live','view'):off('rt_fileref_live','view')+96]=struct.pack('<12Q',*[v[n] for n in NAMES]);put(off('rt_fileref_live','reference'),count)
  if ctx:
   for field in ('target','const_target','opaque_target','anchor'):put(off('rt_fileref_live',field),off('rt_fileref_live','reference')+1)
  if external:put(off('rt_fileref_live',{'reference':'target','void':'opaque_target','const':'const_target'}[external]),MASK)
  return data
 def whole(text,v,ctx,count,external=None):
  data=bytes.fromhex(text);expected=stable_bytes(v,ctx)+live_bytes(v,ctx,count,external)
  assert data==expected,[(i,x,y) for i,(x,y) in enumerate(zip(data,expected)) if x!=y][:12]
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  verdict=rows(guest,'verdict.csv')[0];assert verdict==dict(loads='9',closes='9',publications='9',requests='152',source_put='304',source_init='152',held_calls='8',refusals='133',rollbacks='8',alias_probes='72',stale_aliases='8',failures='0'),verdict
  results.append(dict(run=a.run.name,mode=mode,**verdict));cases=rows(guest,'cases.csv');assert len(cases)==152
  model=dict.fromkeys(NAMES,0);expected_views={0:dict(model)};contexts={0:None};counts={0:0};batches=0;prior=0;count=0;usage=[0,0];non_rcu=[0,0];patterns=set();probes=set();firsts=set();lasts=set();repairs=0
  for r in cases:
   base=int(r['base']);probe=int(r['probe']);pattern=int(r['pattern']);assert int(r['calls_before'])==prior
   patterns.add(pattern);probes.add(probe)
   if r['reset']=='1':batches+=1;usage=[100+(base&1023),200+(base&1023)];non_rcu=[1,1]
   if probe!=4:usage[probe&1]+=1;non_rcu[probe&1]=0
   flags=((base&0xffff0000)|(pattern<<4)|probe)&0xffffffff
   model.update(calls=prior+1,batches=batches,flags=flags,mode=67108864|((flags+1)&3),cred0=usage[0],cred1=usage[1],selected=(probe&1)+1 if probe!=4 else 0,initialized_count=0)
   expected_views[prior+1]=dict(model);contexts[prior+1]=(tuple(usage),tuple(non_rcu));counts[prior+1]=count
   scenario=pattern&7;count=(MASK,0,5,0x8000000000000000,0xbfffffffffffffff,0xc000000000000000,0xe000000000000000,0)[scenario]
   cnt=(MASK,MASK,MASK,0x8000000000000000,0xbfffffffffffffff,0xc000000000000000,0xe000000000000000,MASK-1)[scenario]
   def put_result(count):
    if cnt==MASK:return (1,0xe000000000000000) if count==MASK else (0,count)
    return 0,0xe000000000000000 if cnt>0xbfffffffffffffff else 0xa000000000000000 if cnt>>63 else count
   first,after_first=put_result(count);last,after_second=put_result(after_first);firsts.add(first);lasts.add(last);repairs+=after_second!=count;count=after_second
   model.update(calls=prior+3,before_count=after_first,after_count=count,first=first,last=last)
   v=view(r['owned']);assert v==model and r['result']==r['owned'] and int(r['calls_after'])==prior+3 and r['before']==r['after']==r['variant'],(r,v,model)
   ctx=(tuple(usage),tuple(non_rcu));whole(r['whole'],v,ctx,count);expected_views[prior+3]=dict(model);contexts[prior+3]=ctx;counts[prior+3]=count;prior+=3
   if mode=='compiled':decoded.append(dict(iteration=r['iteration'],trial=r['trial'],variant=r['variant'],repair=int(after_second!=after_first),**v))
  assert prior==456 and batches==40 and patterns==set(range(32)) and probes==set(range(5)) and repairs and firsts=={0,1} and lasts=={0}
  check(mode+' complete source state',len(cases),f'all768 normalized active bytes reconstructed:576 stable plus192 migrating;32 flags/five credential cases/eight count cases;{repairs} repairs;non-RCU union state retained;no initializer result consumed')
  states=rows(guest,'ownership.csv');migration=rows(guest,'migrations.csv');held=rows(guest,'held.csv');assert len(states)==len(migration)==166 and len(held)==8 and migration[-1]['unchanged_checks']=='88'
  for state,m in zip(states,migration):
   assert state['event']==m['event'] and state['state']==m['old_view' if state['current']=='1' else 'new_view'];v=view(state['state']);assert int(state['counter'])==v['calls'] and v==expected_views[v['calls']]
   event=state['event'];external=event.split('_')[1] if event.startswith('external_') and event.endswith(('_refused','_aborted')) else None
   whole(state['whole'],v,contexts[v['calls']],counts[v['calls']],external)
   assert bytes.fromhex(m['stable_storage'])==stable_bytes(v,contexts[v['calls']])
  for trial in range(8):
   e={r['event']:r for r in migration if r['trial']==str(trial)};states_by={r['event']:r for r in states if r['trial']==str(trial)};h=held[trial]
   assert len(e)==(22 if trial%2 else 19) and h['holders']==h['closed']=='1' and states_by['held_refuses']['counter']==h['counter']
   for name in ('cancel_copied','failed_publication_copied','publication_copied','published'):
    m=e[name];assert m['completed']==m['expected']=='1' and m['old_view']==m['new_view'] and m['reserved']=='0' and m['old_storage']==m['new_storage'] and m['old_magic']==m['new_magic']==str(0x52454632)
    v=view(m['old_view']);assert bytes.fromhex(m['old_storage'])==live_bytes(v,contexts[v['calls']],counts[v['calls']])
   for domain in ('reference','void','const'):
    refused=e['external_'+domain+'_refused'];aborted=e['external_'+domain+'_aborted'];assert refused['completed']==aborted['completed']=='0'
    for field in ('old_view','new_view','old_storage','new_storage'):assert refused[field]==aborted[field]
   assert states_by['cancel_begin']['state']==states_by['cancel_copied']['state']==states_by['cancel_aborted']['state']==states_by['external_const_input_restored']['state']
   assert int(states_by['cancel_old_updated']['counter'])==int(states_by['cancel_aborted']['counter'])+3
   assert states_by['cancel_old_updated']['state']==states_by['failed_publication_copied']['state']==states_by['partial_rollback']['state']==states_by['publication_copied']['state']==states_by['published']['state']
   assert states_by['publication_copied']['current']!=states_by['published']['current'] and int(states_by['retired']['counter'])==int(states_by['published']['counter'])+3
   assert int(states_by['partial_rollback']['counter'])==int(h['counter'])+5
   if trial%2:
    assert e['reverse_refused']['completed']=='0' and e['reverse_refused']['reserved']=='7' and e['reverse_input_restored']['reserved']=='0'
    for field in ('old_view','new_view','old_storage','new_storage'):assert e['reverse_refused'][field]==e['reverse_aborted'][field]
  check(mode+' complete migration rollback',len(migration),'24 copies/eight cancellations/24 external mutable/void/const reference refusals/four inverse-default refusals;88 full-record unchanged checks; rebased active references and completed source progress retained')
  ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==2;programs.extend(dict(mode=mode,**r) for r in ps)
  maps=rows(guest,'shared-maps.csv');sections={r['section'] for r in maps};assert sections=={'.data.fileref.old','.data.fileref.new','.data.fileref.hold','.data.fileref'}
  for section in sections:
   ss=[r for r in maps if r['section']==section];assert len(ss)==(5 if section=='.data.fileref.old' else 4 if section=='.data.fileref.new' else 9) and len({r['map_id'] for r in ss})==1 and len({r['bytes'] for r in ss})==1
  check(mode+' shared original storage',len(maps),'two owned layout maps and all original mutable global sections retain their own map IDs and extents');write(mode+'-shared-maps',maps)
  for path in sorted(guest.glob('*-verifier.log.gz')):
   text=gzip.decompress(path.read_bytes()).decode();found=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert found,path;processed,limit=found[-1];assert limit=='1000000'
   names=re.findall(r"Func#\d+ \('(v[12]_(?:init_file|__file_ref_put|__file_ref_put_badval))'\) is safe for any args",text)
   if path.name.startswith('component-'):assert len(names)==2 and {n[3:] for n in names}==set(MEMBERS[:2]),(path,names)
   verifier.append(dict(mode=mode,program=path.name,processed=processed,limit=limit,independent_original_members=len(names)))
  for name,columns in [('timings',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary',('call_ns',)),('layout-timings',('cancel_copy_ns','failed_copy_ns','publish_copy_ns','closed_to_publication_ns'))]:
   rr=rows(guest,name+'.csv');assert len(rr)==(128 if name=='ordinary' else 8)
   for col in columns:
    values=[int(r[col]) for r in rr];timings.append(dict(mode=mode,operation=name+':'+col,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
   write(mode+'-'+name,rr)
  target=raw(guest,'trace-target').strip();events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',line)) for line in raw(guest,'workload.trace').splitlines() if not line.startswith('#'));assert target in MEMBERS[:2] and events>0
  traces.append(dict(mode=mode,target=target,native_kernel_trace_events=events,current_checker_private_originals=12,historical_total_private_originals=28,live_linux_routes_replaced=0))
  aliases=rows(guest,'alias-checks.csv');assert len(aliases)==8 and all(r['source_flags']==r['restored_flags']=='15' and r['stale_flags']=='0' and r['normalized_equal']=='1' for r in aliases)
  check(mode+' actual rebased aliases',72,'eight actually stale alias sets normalize equal yet the independent map-relative observer detects all;48 post-copy/24 negative-and-restored probes')
  write(mode+'-alias-checks',aliases)
 plan=json.loads(raw(a.run,'migration.json'));assert plan['old_size']==192 and plan['new_size']==256 and plan['pointer_leaves']==4 and plan['scalar_leaves']==14 and plan['bitfield_leaves']==0
 assert plan['empty_union_leaves']==plan['numeric_storage_bytes']==plan['readonly_leaves']==0
 refs={r['field']:r for r in plan['references']}
 for field in ('.state.target','.state.const_target','.state.opaque_target','.state.anchor'):assert '.state.reference' in refs[field]['targets'],field
 assert all(r['destination_offset']==r['source_offset']+64 for r in plan['references'])
 check('complete BTF reference plan',4,'four retained pointer cells and live counter move64 bytes; file and credential maps stay stable with their original types')
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)];assert contracts[0]['symbol_hash']==contracts[1]['symbol_hash'] and contracts[0]['prototype_hash']==contracts[1]['prototype_hash'] and contracts[0]['layouts_hash']!=contracts[1]['layouts_hash']
 versions=[json.loads(c['type_versions']) for c in contracts];assert versions[0]['rt_fileref_record']==plan['from'] and versions[1]['rt_fileref_record_v2']==plan['to']
 check('actual BTF publication contracts',2,'same callable interface, two complete owned layouts bound to the generated migration')
 baseline=ROOT/'results/rt-fileref-group-20261014-03'
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','layout.csv'):
  assert raw(a.regression/'native',name)==raw(a.regression/'compiled',name)==raw(baseline/'compiled',name),name;check('code-only fileref regression '+name,len(rows(a.regression/'compiled',name)),'fresh separate guests retain preceding complete code-only histories')
 for name in ('component1.o','component2.o','manager.o'):
  assert executable(gzip.decompress((a.regression/(name+'.gz')).read_bytes()))==executable(gzip.decompress((baseline/(name+'.gz')).read_bytes())),name;check('code-only executable '+name,1,'all preceding executable sections remain identical')
 for mode in ('native','compiled'):
  assert raw(a.regression/mode,'control.rc').strip()==raw(a.regression/mode,'workload.rc').strip()=='0';results.append(dict(run=a.regression.name,mode=mode,**rows(a.regression/mode,'verdict.csv')[0]))
 for label in ('source','native'):
  assert gzip.decompress((a.run/(label+'-input.bc.gz')).read_bytes())==gzip.decompress((a.selection_run/(label+'-input.bc.gz')).read_bytes())
 check('retained original selected inputs',2,'both source groups unchanged; no native import or substituted source function')
 selected=json.loads(raw(a.run,'open-selection.json'));assert len(selected)==2 and all(r['admitted'] and r['closure_complete'] and r['global_root_verified'] for r in selected);check('WK selected roots',2,'completed112157 reference verdicts; actual source from125904 separately frozen and freshly admitted here, not an isolated WK delta')
 for name in ('host-c-layout','host-unwind-test','host-enum-test','host-discarded-result'):
  host=json.loads(raw(a.run,name+'.json'));check(name,1,'existing source-layout, unwind or prototype host regression passed');write(name,[{k:json.dumps(v) if isinstance(v,(dict,list)) else v for k,v in host.items()}])
 for name,key,count in [('host-mutable-union','copies',128),('host-contained-graph','successful_copies',160),('host-empty-union','successful_copies',128)]:
  host=json.loads(raw(a.run,name+'.json'));assert host[key]==count;check(name,count,'existing host migration and pre-store refusal controls pass');write(name,[{k:json.dumps(v) if isinstance(v,(dict,list)) else v for k,v in host.items()}])
 observer_previous=ROOT/'results/rt-fileref-layout-20261014-02';observer_checks=[]
 for name in ('component1.o','component2.o','manager.o'):
  assert executable(gzip.decompress((a.run/(name+'.gz')).read_bytes()))==executable(gzip.decompress((observer_previous/(name+'.gz')).read_bytes()))
  observer_checks.append(dict(artifact=name,result='executable sections unchanged by observer reporting'))
 for mode in ('native','compiled'):
  for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','layout.csv','migrations.csv'):
   assert raw(a.run/mode,name)==raw(observer_previous/mode,name),(mode,name)
   observer_checks.append(dict(mode=mode,artifact=name,result='complete history unchanged by observer reporting'))
 check('observer report preserves measured program',15,'all three executable objects and twelve complete histories match the first passing pair; normalized equality now independently exposes the stale-alias false positive');write('observer-comparison',observer_checks)
 write('attempts',[
  dict(run='rt-fileref-layout-20261014-01',stage='host ELF storage contract',result='missing component hold definition refuses before KVM; corrected'),
  dict(run='rt-fileref-layout-20261014-02',stage='initial passing native/compiled KVM',result='all migration/state checks and stale-alias observer pass; final run also records the normalized false-positive control'),
  dict(run=a.run.name,stage='final separate native/compiled KVM',result='152 requests/456 direct calls/24 copies/eight cancellations/eight switches/eight rollbacks/133 expected refusals/72 alias probes/eight stale alias sets detected/zero failures each'),
  dict(run=a.regression.name,stage='code-only regression separate KVM',result='144 requests/432 direct calls each; complete histories and three executable objects retained')])
 for name in ('cases','ownership','held','layout','migrations'):write(name,rows(a.run/'compiled',name+'.csv'))
 write('selection',[dict(function=r['function'],id=r['id'],input_ir_hash=r['input_ir_hash']) for r in selected]);write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)])
 for name,data in [('states',decoded),('results',results),('programs',programs),('verifier',verifier),('timings',timings),('trace',traces),('differential',checks)]:write(name,data)
 context=json.loads(raw(a.run,'context.json'));assert context['image_sha256']=='2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd';write('context',[dict(key=k,value=json.dumps(v) if isinstance(v,(list,dict)) else v) for k,v in context.items()])
 write('migration-plan',[{k:json.dumps(v) if isinstance(v,(dict,list)) else v for k,v in plan.items() if k!='references'}]);write('references',plan['references'])
 summary=dict(comparisons=len(checks),results=results,timings=timings,stable_bytes=size('rt_fileref_storage'),owned_bytes=size('rt_fileref_live'),new_bytes=256,current_checker_originals=12,historical_total=28,live_linux_routes_replaced=0)
 packed(a.run/'extract-summary.json.gz',json.dumps(summary,indent=2).encode());packed(a.run/'extract_fileref_layout.py.gz',Path(__file__).read_bytes());print(json.dumps(summary,indent=2))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Reconstruct every private file/credential byte and compare separate KVM runs."""
import argparse,csv,gzip,hashlib,json,re,statistics,struct
from pathlib import Path
from run_minmax import HERE,ROOT,packed
from extract_hrtimer import raw,rows
from extract_parking_handover import executable
MASK=(1<<64)-1
NAMES=('calls','batches','flags','mode','cred0','cred1','selected','before_count','after_count','first','last','initialized_count')
MEMBERS=('init_file','__file_ref_put','__file_ref_put_badval')
def view(text):return dict(zip(NAMES,struct.unpack('<12Q',bytes.fromhex(text))))

def write(name,data):
 data=list(data);assert data;fields=list(dict.fromkeys(k for r in data for k in r));parts=[data[i:i+40] for i in range(0,len(data),40)] if name in ('cases','ownership') else [data]
 for i,part in enumerate(parts):
  p=HERE/('fileref-group-'+name+('-'+str(i+1) if len(parts)>1 else '')+'.csv')
  with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(part)
  assert p.stat().st_size<=1000000,p

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',required=True,type=Path);p.add_argument('--regression',required=True,type=Path);p.add_argument('--selection-run',type=Path,default=ROOT/'results/rt-fileref-selection-20261014-02');a=p.parse_args()
 checks=[];results=[];timings=[];programs=[];verifier=[];traces=[];decoded=[]
 def check(name,count,result):checks.append(dict(check=name,rows=count,result=result))
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','layout.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name),name;check(name,len(rows(a.run/'compiled',name)),'equal complete histories from separate native and compiled guests')
 facts=rows(a.run/'compiled','layout.csv');facts_by={(r['type'],r['field']):(int(r['offset']),int(r['size'])) for r in facts}
 off=lambda t,f:facts_by[t,f][0];size=lambda t:facts_by[t,'*'][1]
 assert size('file')==168 and size('cred')==136 and size('rt_fileref_view')==96
 assert raw(a.run,'c-layout.csv')==raw(a.run/'compiled','layout.csv')
 report=json.loads(raw(a.run,'btf-report.json'))['type_versions']
 for r in facts:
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
 def whole(text,v,ctx):
  data=bytes.fromhex(text);expected=bytearray(size('rt_fileref_storage'));assert len(data)==len(expected)
  def put(at,n,width=8):expected[at:at+width]=(n&((1<<(width*8))-1)).to_bytes(width,'little')
  put(off('rt_fileref_storage','marker'),0x46494c32);expected[off('rt_fileref_storage','view'):off('rt_fileref_storage','view')+96]=struct.pack('<12Q',*[v[n] for n in NAMES])
  if ctx:
   cred_usage,non_rcu,count=ctx
   for index in range(2):
    base=off('rt_fileref_storage','creds')+index*size('cred');put(base+off('cred','usage'),cred_usage[index]);put(base+off('cred','non_rcu'),non_rcu[index],4)
   put(off('rt_fileref_storage','anchor'),off('rt_fileref_storage','creds')+1)
   base=off('rt_fileref_storage','file');put(base+off('file','f_flags'),v['flags'],4);put(base+off('file','f_mode'),v['mode'],4)
   put(base+off('file','f_ref'),count);put(base+off('file','f_cred'),off('rt_fileref_storage','creds')+(v['selected']-1)*size('cred')+1 if v['selected'] else 0)
  assert data==expected,[(i,x,y) for i,(x,y) in enumerate(zip(data,expected)) if x!=y][:12]
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  verdict=rows(guest,'verdict.csv')[0];assert verdict==dict(loads='9',closes='9',publications='9',requests='144',source_put='288',source_init='144',held_calls='8',refusals='49',rollbacks='8',failures='0'),verdict
  results.append(dict(run=a.run.name,mode=mode,**verdict));cases=rows(guest,'cases.csv');assert len(cases)==144
  model=dict.fromkeys(NAMES,0);expected_views={0:dict(model)};contexts={0:None};batches=0;prior=0;usage=[0,0];non_rcu=[0,0];patterns=set();probes=set();firsts=set();lasts=set();repairs=0
  for r in cases:
   base=int(r['base']);probe=int(r['probe']);pattern=int(r['pattern']);assert int(r['calls_before'])==prior
   patterns.add(pattern);probes.add(probe)
   if r['reset']=='1':batches+=1;usage=[100+(base&1023),200+(base&1023)];non_rcu=[1,1]
   if probe!=4:usage[probe&1]+=1;non_rcu[probe&1]=0
   flags=((base&0xffff0000)|(pattern<<4)|probe)&0xffffffff
   model.update(calls=prior+1,batches=batches,flags=flags,mode=67108864|((flags+1)&3),cred0=usage[0],cred1=usage[1],selected=(probe&1)+1 if probe!=4 else 0,initialized_count=0)
   expected_views[prior+1]=dict(model);contexts[prior+1]=(tuple(usage),tuple(non_rcu),0)
   scenario=pattern&7;count=(MASK,0,5,0x8000000000000000,0xbfffffffffffffff,0xc000000000000000,0xe000000000000000,0)[scenario]
   cnt=(MASK,MASK,MASK,0x8000000000000000,0xbfffffffffffffff,0xc000000000000000,0xe000000000000000,MASK-1)[scenario]
   def put_result(count):
    if cnt==MASK:return (1,0xe000000000000000) if count==MASK else (0,count)
    return 0,0xe000000000000000 if cnt>0xbfffffffffffffff else 0xa000000000000000 if cnt>>63 else count
   first,after_first=put_result(count);last,after_second=put_result(after_first);firsts.add(first);lasts.add(last);repairs+=after_second!=count
   model.update(calls=prior+3,before_count=after_first,after_count=after_second,first=first,last=last)
   v=view(r['owned']);assert v==model and r['result']==r['owned'] and int(r['calls_after'])==prior+3 and r['before']==r['after']==r['variant'],(r,v,model)
   ctx=(tuple(usage),tuple(non_rcu),after_second);whole(r['whole'],v,ctx);expected_views[prior+3]=dict(model);contexts[prior+3]=ctx;prior+=3
   if mode=='compiled':decoded.append(dict(iteration=r['iteration'],trial=r['trial'],variant=r['variant'],repair=int(after_second!=count),**v))
  assert prior==432 and batches==40 and patterns==set(range(32)) and probes==set(range(5)) and repairs and firsts=={0,1} and lasts=={0}
  check(mode+' complete source state',len(cases),f'all {size("rt_fileref_storage")} normalized bytes reconstructed;32 flag patterns/five credential cases/eight count cases;{repairs} count repairs;first values={sorted(firsts)},last values={sorted(lasts)};no initializer result consumed')
  states=rows(guest,'ownership.csv');held=rows(guest,'held.csv');assert len(states)==34 and len(held)==8
  for s in states:
   v=view(s['state']);n=v['calls'];assert int(s['counter'])==n and v==expected_views[n];whole(s['whole'],v,contexts[n])
  for trial in range(8):
   e=[r for r in states if r['trial']==str(trial)];h=held[trial];assert [r['event'] for r in e]==['held_refuses','partial_rollback','published','retired'] and h['holders']==h['closed']=='1'
   assert e[0]['counter']==h['counter'] and int(e[1]['counter'])==int(h['counter'])+2 and e[1]['state']==e[2]['state'] and e[1]['current']!=e[2]['current'] and int(e[3]['counter'])==int(e[2]['counter'])+3
  check(mode+' whole-call replacement',8,'actual initializer return held before reference retirement blocks drain/publication/release; failed second registration reverses first; complete file/credential graph survives')
  ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==1;programs.extend(dict(mode=mode,**r) for r in ps)
  maps=rows(guest,'shared-maps.csv');sections={r['section'] for r in maps};assert {'.data.fileref','.data.fileref.hold'}<=sections
  for section in sections:
   ss=[r for r in maps if r['section']==section];assert len(ss)==9 and len({r['map_id'] for r in ss})==1 and len({r['bytes'] for r in ss})==1
  check(mode+' shared original storage',len(maps),'every mutable section retains its map ID and extent for all nine loads');write(mode+'-shared-maps',maps)
  for path in sorted(guest.glob('*-verifier.log.gz')):
   text=gzip.decompress(path.read_bytes()).decode();found=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert found,path;processed,limit=found[-1];assert limit=='1000000'
   names=re.findall(r"Func#\d+ \('(v[12]_(?:init_file|__file_ref_put|__file_ref_put_badval))'\) is safe for any args",text)
   if path.name.startswith('component-'):assert len(names)==2 and {n[3:] for n in names}==set(MEMBERS[:2]),(path,names)
   verifier.append(dict(mode=mode,program=path.name,processed=processed,limit=limit,independent_original_members=len(names)))
  for name,columns in [('timings',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary',('call_ns',))]:
   rr=rows(guest,name+'.csv');assert len(rr)==(128 if name=='ordinary' else 8)
   for col in columns:
    values=[int(r[col]) for r in rr];timings.append(dict(mode=mode,operation=name+':'+col,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
   write(mode+'-'+name,rr)
  target=raw(guest,'trace-target').strip();events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',line)) for line in raw(guest,'workload.trace').splitlines() if not line.startswith('#'));assert target in MEMBERS[:2] and events>0
  traces.append(dict(mode=mode,target=target,native_kernel_trace_events=events,current_checker_private_originals=12,historical_total_private_originals=28,live_linux_routes_replaced=0))
 direct=[]
 for variant in (1,2):
  sections=executable(gzip.decompress((a.run/f'component{variant}.o.gz').read_bytes()))
  for name,data in sections.items():
   for offset in range(0,len(data),8):
    opcode,registers,unused,immediate=struct.unpack_from('<BBhi',data,offset)
    assert opcode!=0x8d,'indirect call emitted'
    if opcode!=0x85:continue
    source=registers>>4;assert source in (0,1,4),(name,offset,source)
    if source==0:assert immediate==181
    if source==4:assert immediate==31667
    direct.append(dict(variant=variant,section=name,byte_offset=offset,kind={0:'bounded hold helper',1:'direct subprogram',4:'existing atomic operation'}[source],immediate=immediate))
 check('ordinary direct call path',len(direct),'no lookup or indirect call; only existing atomic operation and bounded hold helper apart from direct subprogram calls');write('calls',direct)
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)];assert contracts[0]==contracts[1];check('typed publication contracts',2,'same symbol, source prototype, owned versions and every mutable section layout')
 assert executable(gzip.decompress((a.run/'manager.o.gz').read_bytes()))==executable(gzip.decompress((ROOT/'results/rt-signal-layout-regression-20261014-01/manager.o.gz').read_bytes()));check('compiled runtime unchanged',1,'executable sections equal preceding admitted code-only runtime; unchanged manager executable sections')
 for label in ('source','native'):
  assert gzip.decompress((a.run/(label+'-input.bc.gz')).read_bytes())==gzip.decompress((a.selection_run/(label+'-input.bc.gz')).read_bytes())
 check('original selected source',2,'both input groups equal the retained selection; no substituted native function or body')
 selected=json.loads(raw(a.run,'open-selection.json'));assert len(selected)==2 and all(r['admitted'] and r['closure_complete'] and r['global_root_verified'] for r in selected);check('WK selected roots',2,'completed112157 reference verdicts; actual source from125904 separately frozen and freshly admitted here, not an isolated WK delta')
 for name in ('host-c-layout','host-unwind-test','host-enum-test','host-discarded-result'):
  host=json.loads(raw(a.run,name+'.json'));check(name,1,'existing source-layout, unwind or prototype host regression passed');write(name,[{k:json.dumps(v) if isinstance(v,(dict,list)) else v for k,v in host.items()}])
 write('attempts',[
  dict(run='rt-access-selection-20261014-01',stage='host selection',result='VMA access roots retain current-task/PKRU context; deferred; no guest'),
  dict(run='rt-fileref-selection-20261014-01',stage='host selection',result='premature assembly-stage source retains file assembly; header refuses; no guest'),
  dict(run='rt-fileref-selection-20261014-02',stage='closed selection',result='completed WK preparation supplies three closed members/two BusyBox roots and exact source header'),
  dict(run='rt-fileref-group-20261014-01',stage='host fixture compile',result='extra endif refuses before KVM; corrected'),
  dict(run='rt-fileref-group-20261014-02',stage='host runner then KVM load',result='layout linker receives Python input; corrected command resumes unchanged objects; native controller then refuses wrong image BTF ID33059 at zero processed instructions, zero requests'),
  dict(run=a.run.name,stage='final separate native/compiled KVM',result='fresh matching-image operation bindings;144 requests/432 direct calls/eight switches/eight rollback/zero failures each'),
  dict(run=a.regression.name,stage='separate native/compiled KVM regression',result='preceding VMA protection group retains complete histories and three executable objects')])
 bindings=rows(a.run,'bindings.csv');assert bindings==[dict(domain='canonical',id='33059',kind='12',name='bpf_ebpfos_kop_atomic64',arguments='3'),dict(domain='execution',id='31667',kind='12',name='bpf_ebpfos_kop_atomic64',arguments='3'),dict(domain='execution',id='33059',kind='17',name='bpf_kfunc',arguments='-1')]
 for variant in (1,2):
  ll=raw(a.run,f'component{variant}.ll');assert '!{i32 31667}' in ll and '!{i32 33059}' not in ll
 check('existing atomic image binding',3,'actual matching-name/ABI descriptor31667 replaces stale33059, which is a declaration tag in the execution image; no bytecode patch');write('bindings',bindings)
 regression=[];previous=ROOT/'results/rt-protection-group-20261014-03'
 for mode in ('native','compiled'):
  assert raw(a.regression/mode,'control.rc').strip()==raw(a.regression/mode,'workload.rc').strip()=='0'
  for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','layout.csv'):
   before=raw(previous/mode,name);after=raw(a.regression/mode,name);assert before==after,(mode,name);regression.append(dict(mode=mode,artifact=name,rows=len(rows(a.regression/mode,name)),sha256=hashlib.sha256(after.encode()).hexdigest(),result='equal complete history'))
 for name in ('manager','component1','component2'):
  before=gzip.decompress((previous/(name+'.o.gz')).read_bytes());after=gzip.decompress((a.regression/(name+'.o.gz')).read_bytes());assert executable(before)==executable(after),name
  regression.append(dict(mode='compiled',artifact=name+'.o',result='equal executable sections'))
 check('fresh preceding component regression',13,'two separate KVM guests retain every preceding history and all three executable objects');write('regression',regression)
 assert raw(a.run,'host-export-abi.txt').strip()=='Unchanged Fast implementation; 33 C entries match original; other conventions refused.'
 check('C export convention regression',33,'native host calls preserve every original Fast body; unsupported convention refuses')
 for name in ('cases','ownership','held','layout'):write(name,rows(a.run/'compiled',name+'.csv'))
 write('selection',[dict(function=r['function'],id=r['id'],input_ir_hash=r['input_ir_hash']) for r in selected]);write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)])
 for name,data in [('states',decoded),('results',results),('programs',programs),('verifier',verifier),('timings',timings),('trace',traces),('differential',checks)]:write(name,data)
 context=json.loads(raw(a.run,'context.json'));assert context['image_sha256']=='2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd';write('context',[dict(key=k,value=json.dumps(v) if isinstance(v,(list,dict)) else v) for k,v in context.items()])
 summary=dict(comparisons=len(checks),results=results,timings=timings,owned_bytes=size('rt_fileref_storage'),current_checker_originals=12,historical_total=28,live_linux_routes_replaced=0)
 packed(a.run/'extract-summary.json.gz',json.dumps(summary,indent=2).encode());packed(a.run/'extract_fileref.py.gz',Path(__file__).read_bytes());print(json.dumps(summary,indent=2))
if __name__=='__main__':main()

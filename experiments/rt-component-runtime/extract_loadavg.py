#!/usr/bin/env python3
"""Independent load-average state model and separate-KVM switching comparison."""
import argparse,csv,gzip,json,re,statistics,struct,subprocess,tempfile
from pathlib import Path
from run_minmax import HERE,ROOT,packed,retained_work_members
from extract_hrtimer import raw,rows
from extract_parking_handover import executable
MASK=(1<<64)-1
NAMES=('calls','batches','clock','global_update','tasks','running','uninterruptible','local_update','local_active','load1','load5','load15')
MEMBERS=('calc_global_load','calc_global_load_tick')
def view(text):return dict(zip(NAMES,struct.unpack('<12Q',bytes.fromhex(text))))
def signed(n):return (n&MASK)-(1<<64) if n&(1<<63) else n&MASK
def write(name,data):
 data=list(data);assert data;fields=list(dict.fromkeys(k for r in data for k in r));parts=[data[i:i+50] for i in range(0,len(data),50)] if name in ('cases','ownership') else [data]
 for i,part in enumerate(parts):
  p=HERE/('loadavg-group-'+name+('-'+str(i+1) if len(parts)>1 else '')+'.csv')
  with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(part)
  assert p.stat().st_size<=1000000,p

def missing_state_control(run,bad):
 # The previous declaration-only source module must fail when a caller only
 # declares Linux state. No zero definitions may mask missing source storage.
 meta=json.loads(gzip.decompress((run/'build-control.log.gz').read_bytes()).splitlines()[0]);argv=meta['argv'];prefix=str(run.resolve()/'work')
 with tempfile.TemporaryDirectory(prefix='rt-loadavg-missing-') as directory:
  d=Path(directory);names={Path(x).name for x in argv if x.startswith(prefix) and x.endswith('.o')}|{'loadavg_types.h'}
  for name,data in retained_work_members(run,names).items():(d/name).write_bytes(data)
  (d/'linux-native.o').write_bytes(retained_work_members(bad,('linux-native.o',))['linux-native.o'])
  new=[str(d)+x[len(prefix):] if x.startswith(prefix) else x for x in argv];new[-1]=str(d/'missing-state')
  r=subprocess.run(new,capture_output=True)
  packed(run/'missing-state-link.log.gz',json.dumps(dict(argv=new,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  assert r.returncode and all(n.encode() in r.stderr for n in ('calc_load_update','calc_load_tasks','jiffies_64','avenrun'))
 report=dict(missing_original_definitions_refused=True,missing_symbols=['calc_load_update','calc_load_tasks','jiffies_64','avenrun'],returncode=r.returncode,scope='host linkage control only; declarations cannot supply zero-valued source-state substitutes')
 packed(run/'missing-state-control.json.gz',json.dumps(report,indent=2).encode());return report

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',required=True,type=Path);p.add_argument('--regression',required=True,type=Path);p.add_argument('--bad-run',type=Path,default=ROOT/'results/rt-loadavg-group-20261014-03');a=p.parse_args()
 checks=[];results=[];timings=[];programs=[];verifier=[];traces=[];decoded=[]
 def check(name,count,result):checks.append(dict(check=name,rows=count,result=result))
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','layout.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name),name;check(name,len(rows(a.run/'compiled',name)),'equal separate native/compiled complete histories')
 facts=rows(a.run/'compiled','layout.csv');facts_by={(r['type'],r['field']):(int(r['offset']),int(r['size'])) for r in facts}
 off=lambda t,f:facts_by[t,f][0];size=lambda t:facts_by[t,'*'][1]
 assert size('rq')==2944 and size('rt_loadavg_view')==96 and size('rt_loadavg_storage')==3072
 assert raw(a.run,'c-layout.csv')==raw(a.run/'compiled','layout.csv')
 report=json.loads(raw(a.run,'btf-report.json'))['type_versions']
 for r in facts:
  items=report[r['type']];item=items[0]
  for v in items[1:]:assert all(v[k]==item[k] for k in ('size','version','fields','canonical_field_types'))
  if r['field']=='*':assert int(r['size'])==item['size']
  else:
   f=[x for x in item['fields'] if x[0]==r['field']];assert len(f)==1 and f[0][2]==int(r['offset'])*8
 check('C/C++/BTF layouts',len(facts),'all source observer sizes and offsets agree with emitted BTF')
 def whole(text,v):
  data=bytes.fromhex(text);expected=bytearray(size('rt_loadavg_storage'));assert len(data)==len(expected)
  def put(at,n,width=8):expected[at:at+width]=(n&((1<<(8*width))-1)).to_bytes(width,'little')
  put(off('rt_loadavg_storage','marker'),0x4c4f4144)
  expected[off('rt_loadavg_storage','view'):off('rt_loadavg_storage','view')+96]=struct.pack('<12Q',*[v[n] for n in NAMES])
  for field,name,width in [('nr_running','running',4),('nr_uninterruptible','uninterruptible',8),('calc_load_update','local_update',8),('calc_load_active','local_active',8)]:put(off('rt_loadavg_storage','rq')+off('rq',field),v[name],width)
  assert data==expected,[(i,x,y) for i,(x,y) in enumerate(zip(data,expected)) if x!=y][:12]
 for mode in ('native','compiled'):
  guest=a.run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  verdict=rows(guest,'verdict.csv')[0];assert verdict==dict(loads='9',closes='9',publications='9',requests='144',source_tick='144',source_load='288',held_calls='8',refusals='49',rollbacks='8',failures='0'),verdict
  results.append(dict(run=a.run.name,mode=mode,**verdict));cases=rows(guest,'cases.csv');assert len(cases)==144
  model=dict.fromkeys(NAMES,0);expected_views={0:dict(model)};expected_globals={0:(4294892296,0,0,0,0,0)};batches=0;prior=0;patterns=set();ticks=0;skipped=0;folds=0;updates=0;round_up=0;round_down=0;zero_active=0;double_updates=0;clock_wraps=0
  for r in cases:
   before_clock=model['clock'];base=int(r['base']);probe=int(r['probe']);feed=int(r['feed']);pattern=int(r['pattern'])
   assert 0<=probe<=3 and -64<=feed<=64 and int(r['calls_before'])==prior
   if r['reset']=='1':
    batches+=1;patterns.add(pattern);model.update(local_update=(base+bool(pattern&1))&MASK,local_active=20 if pattern&8 else 0,uninterruptible=(-19 if pattern&4 else 5)&MASK,global_update=(base+(5 if pattern&2 else 0))&MASK,tasks=(-7 if pattern&4 else 11)&MASK,load1=base&4095,load5=(base>>4)&2047,load15=pattern*97)
   model.update(clock=(base+probe*1251)&MASK,running=(probe*7+pattern+13)%31,uninterruptible=(model['uninterruptible']+feed)&MASK,batches=batches)
   clock_wraps+=base+probe*1251>MASK
   if signed((model['clock']-model['local_update'])&MASK)>=0:
    ticks+=1;active=(model['running']+model['uninterruptible'])&MASK
    if active!=model['local_active']:folds+=1;model['tasks']=(model['tasks']+active-model['local_active'])&MASK;model['local_active']=active
    model['local_update']=(model['local_update']+1251)&MASK
   else:skipped+=1
   model['calls']=prior+1;expected_views[prior+1]=dict(model)
   expected_globals[prior+1]=tuple(model[n] for n in ('clock','global_update','tasks','load1','load5','load15'))
   this_updates=0
   for repeat in range(2):
    if signed((model['clock']-model['global_update']-10)&MASK)>=0:
     updates+=1;this_updates+=1;active=max(0,signed(model['tasks']))*2048;zero_active+=active==0
     for field,exp in [('load1',1884),('load5',2014),('load15',2037)]:
      old=model[field];round_up+=active>=old;round_down+=active<old
      model[field]=((old*exp+active*(2048-exp)+(2047 if active>=old else 0))&MASK)>>11
     model['global_update']=(model['global_update']+1251)&MASK
   double_updates+=this_updates==2
   model['calls']=prior+3;v=view(r['owned']);assert v==model and r['result']==r['owned'] and int(r['calls_after'])==prior+3 and r['before']==r['after']==r['variant'],(r,v,model)
   expected_views[prior+3]=dict(model);expected_globals[prior+3]=tuple(model[n] for n in ('clock','global_update','tasks','load1','load5','load15'))
   assert struct.unpack('<6Q',bytes.fromhex(r['global_state']))==expected_globals[prior+3];whole(r['whole'],v);prior+=3
   if mode=='compiled':decoded.append(dict(iteration=r['iteration'],trial=r['trial'],variant=r['variant'],**v))
  assert prior==432 and batches==40 and patterns==set(range(16)) and all((ticks,skipped,folds,updates,round_up,round_down,zero_active,double_updates,clock_wraps))
  check(mode+' complete source state',len(cases),f'3072 owned bytes and all six original global values reconstructed; ticks={ticks}, early={skipped}, folds={folds}, load updates={updates}, up/down rounding={round_up}/{round_down}, zero-active={zero_active}, double updates={double_updates}, clock wraps={clock_wraps}')
  states=rows(guest,'ownership.csv');held=rows(guest,'held.csv');assert len(states)==34 and len(held)==8
  for s in states:
   v=view(s['state']);assert int(s['counter'])==v['calls'] and v==expected_views[v['calls']];whole(s['whole'],v);assert struct.unpack('<6Q',bytes.fromhex(s['global_state']))==expected_globals[v['calls']],(s['event'],v['calls'],struct.unpack('<6Q',bytes.fromhex(s['global_state'])),expected_globals[v['calls']])
  for trial in range(8):
   e=[r for r in states if r['trial']==str(trial)];h=held[trial];assert [r['event'] for r in e]==['held_refuses','partial_rollback','published','retired'] and h['holders']==h['closed']=='1'
   assert e[0]['counter']==h['counter'] and int(e[1]['counter'])==int(h['counter'])+2 and e[1]['state']==e[2]['state'] and e[1]['global_state']==e[2]['global_state'] and e[1]['current']!=e[2]['current'] and int(e[3]['counter'])==int(e[2]['counter'])+3
  check(mode+' whole-call replacement',8,'held tick blocks drain/publication/release; failed second registration reverses first; current owned and original global state survive')
  ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==1;programs.extend(dict(mode=mode,**r) for r in ps)
  maps=rows(guest,'shared-maps.csv');sections={r['section'] for r in maps};assert {'.data.loadavg','.data.loadavg.hold','.bss','.data..cacheline_aligned'}<=sections
  for section in sections:
   ss=[r for r in maps if r['section']==section];assert len(ss)==9 and len({r['map_id'] for r in ss})==1 and len({r['bytes'] for r in ss})==1
  check(mode+' shared original storage',len(maps),'every mutable section keeps one map ID and extent across all nine versions');write(mode+'-shared-maps',maps)
  for path in sorted(guest.glob('*-verifier.log.gz')):
   text=gzip.decompress(path.read_bytes()).decode();found=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert found,path;processed,limit=found[-1];assert limit=='1000000'
   names=re.findall(r"Func#\d+ \('(v[12]_(?:calc_global_load|calc_global_load_tick))'\) is safe for any args",text)
   if path.name.startswith('component-'):assert len(names)==2,(path,names)
   verifier.append(dict(mode=mode,program=path.name,processed=processed,limit=limit,independent_original_entries=len(names)))
  for name,columns in [('timings',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary',('call_ns',))]:
   rr=rows(guest,name+'.csv');assert len(rr)==(128 if name=='ordinary' else 8)
   for col in columns:
    values=[int(r[col]) for r in rr];timings.append(dict(mode=mode,operation=name+':'+col,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
   write(mode+'-'+name,rr)
  target=raw(guest,'trace-target').strip();events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',line)) for line in raw(guest,'workload.trace').splitlines() if not line.startswith('#'));assert target in MEMBERS and events>0
  traces.append(dict(mode=mode,target=target,native_kernel_trace_events=events,current_checker_private_originals=6,historical_total_private_originals=22,live_linux_routes_replaced=0))
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)];assert contracts[0]==contracts[1];check('typed publication contracts',2,'same symbol, callable prototype, complete owned type versions and all mutable section layouts')
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv'):
  assert raw(a.regression/'native',name)==raw(a.regression/'compiled',name)==raw(Path('results/rt-vma-strict-regression-20261014-01')/'compiled',name),name;check('retained-input VMA regression '+name,len(rows(a.regression/'compiled',name)),'both new guest histories equal preceding strict VMA group')
 for name in ('component1.o','component2.o','manager.o'):
  assert executable(gzip.decompress((a.regression/(name+'.gz')).read_bytes()))==executable(gzip.decompress((Path('results/rt-vma-strict-regression-20261014-01')/(name+'.gz')).read_bytes())),name;check('VMA executable '+name,1,'all executable sections unchanged when selected inputs are restored')
 assert executable(gzip.decompress((a.run/'manager.o.gz').read_bytes()))==executable(gzip.decompress((a.regression/'manager.o.gz').read_bytes()));check('compiled runtime',1,'executable sections unchanged from preceding admitted runtime')
 for mode in ('native','compiled'):
  assert raw(a.regression/mode,'control.rc').strip()==raw(a.regression/mode,'workload.rc').strip()=='0';results.append(dict(run=a.regression.name,mode=mode,**rows(a.regression/mode,'verdict.csv')[0]))
 selected=json.loads(raw(a.run,'open-selection.json'));assert len(selected)==2 and all(r['admitted'] and r['closure_complete'] and r['global_root_verified'] for r in selected);check('WK selected originals',2,'actual historical open-boundary-admitted functions, both freshly admitted/executed here; no WK gain')
 for name,keys in [('host-c-layout',('source_flexible_bound_roundtrip','explicit_zero_bound_retained')),('host-unwind-test',('actual_exception_path_refused','ordinary_link_passes'))]:
  host=json.loads(raw(a.run,name+'.json'));assert all(host[k] for k in keys);check(name,len(keys),'existing host regression controls pass');write(name,[{k:json.dumps(v) if isinstance(v,(dict,list)) else v for k,v in host.items()}])
 enums=json.loads(raw(a.run,'host-enum-test.json'));assert enums['named_enum_width_sign_cases']==8 and len(enums['incompatible_prototypes_refused'])==6;check('enum and prototype host controls',15,'width/sign, full prototype and strict mismatch controls pass');write('host-enum',[enums])
 missing=missing_state_control(a.run,a.bad_run);check('missing source state refuses',4,'current extern declarations reject the earlier declaration-only source module at host linkage; no substituted initializers');write('missing-state',[missing])
 for name in ('cases','ownership','held','layout'):write(name,rows(a.run/'compiled',name+'.csv'))
 write('selection',[dict(function=r['function'],id=r['id'],input_ir_hash=r['input_ir_hash']) for r in selected]);write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)])
 for name,data in [('states',decoded),('results',results),('programs',programs),('verifier',verifier),('timings',timings),('trace',traces),('differential',checks)]:write(name,data)
 context=json.loads(raw(a.run,'context.json'));assert context['image_sha256']=='2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd';write('context',[dict(key=k,value=json.dumps(v) if isinstance(v,(list,dict)) else v) for k,v in context.items()])
 summary=dict(comparisons=len(checks),results=results,timings=timings,owned_bytes=size('rt_loadavg_storage'),current_checker_originals=6,historical_total=22,live_linux_routes_replaced=0)
 packed(a.run/'extract-summary.json.gz',json.dumps(summary,indent=2).encode());packed(a.run/'extract_loadavg.py.gz',Path(__file__).read_bytes());print(json.dumps(summary,indent=2))
if __name__=='__main__':main()

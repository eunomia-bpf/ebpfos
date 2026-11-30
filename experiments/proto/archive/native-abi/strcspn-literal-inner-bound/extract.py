#!/usr/bin/env python3
"""Audit source string reads and saved state; Python only reports the experiment."""
import argparse,csv,gzip,io,json,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
BASE=0x100000000;REJECT_BASE=BASE+4096;SENTINEL=0xa55a1234deadcafe

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes())
 def text(name):return read(name).decode()
 def table(name):return list(csv.DictReader(io.StringIO(text(name))))
 def binary(name):return io.BytesIO(gzip.decompress(read(name+'.gz')))
 def words(stream,n):
  data=stream.read(8*n);assert len(data)==8*n;return list(struct.unpack('<'+'Q'*n,data))
 assert all(text(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');literals_data=read('literals.bin');magic,count=struct.unpack_from('<QQ',literals_data);assert magic==0x5354524353504e31 and count==2
 literals=[]
 for i in range(count):
  size=struct.unpack_from('<Q',literals_data,16+24*i)[0];value=literals_data[24+24*i:24+24*i+size];assert value[-1:]==b'\0' and size==2;literals.append(value)
 assert literals==[b' \0',b',\0']
 inputs=binary('native/inputs.bin');source=[];checkpoints={};coverage=[]
 for n in native:
  identity,literal,length,reference=words(inputs,4);query=inputs.read(2048);reject=inputs.read(16);assert len(query)==2048 and len(reject)==16
  assert identity==int(n['id'])==len(source) and literal==int(n['literal']) and length==int(n['input_bytes'])
  assert reject[:2]==literals[literal] and reject[2:]==bytes([0xa5])*14
  result=next(i for i,b in enumerate(query) if not b or b in reject[:1]);assert result==reference==int(n['result'])==int(n['traced'])==int(n['expected'])
  events=[];pending=[];cursor=0
  def take(role,offset):
   value=(reject if role else query)[offset];events.append((role<<32)|(offset<<8)|value);return value
  current=take(0,0)
  if current:
   first=take(1,0)
   while current!=first:
    assert take(1,1)==0
    # The source has already loaded NUL, but returns before testing it in
    # the inner header. Its outer byte and cursor must survive this cut.
    pending.append((2,len(events),cursor))
    cursor+=1;current=take(0,cursor)
    if not current:break
    pending.append((1,len(events),cursor))
  assert cursor==result and len(events)==int(n['reads']) and n['input_errors']==n['errors']=='0'
  filtered=[e for e in events if not e>>32];outer=[(1,next(i+1 for i,e in enumerate(filtered) if e>>8==cursor),cursor) for phase,_,cursor in pending if phase==1]
  checkpoints[identity]={1:pending,2:outer,3:outer}
  source.append(dict(query=query,reject=reject,result=result,events=events,filtered=filtered,literal=literal))
  coverage.append(dict(id=identity,literal=literal,input_bytes=length,result=result,reads=len(events),input_reads=len(filtered),reject_reads=len(events)-len(filtered),
   generic_outer=sum(p==1 for p,_,_ in pending),generic_inner=sum(p==2 for p,_,_ in pending),specialized_pending=len(outer),raw=str(raw)))
 assert not inputs.read(1)
 oracle=binary('native/oracle.bin')
 for identity,s in enumerate(source):
  i,result,n=words(oracle,3);assert i==identity and result==s['result'] and words(oracle,n)==s['events']
 assert not oracle.read(1)
 actual=binary('compiled/events.bin');case_map={};executed={q:[] for q in (1,2,3)}
 for c in cases:
  q,identity,result,n=words(actual,4);assert q==int(c['variant']) and identity==int(c['id']) and result==int(c['result'])
  s=source[identity];assert q in executed and (q==1 or s['literal']==q-2)
  expected=s['events'] if q==1 else s['filtered'];assert words(actual,n)==expected and n==int(c['reads']) and result==s['result']==int(c['oracle'])
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  points=checkpoints[identity][q];assert len(points)==int(c['pending']) and int(c['calls'])==len(points)+3
  assert [int(c['phase1']),int(c['phase2'])]==[sum(p==i for p,_,_ in points) for i in (1,2)]
  assert int(c['input_reads'])==len(s['filtered']) and int(c['reject_reads'])==(len(s['events'])-len(s['filtered']) if q==1 else 0)
  case_map[q,identity]=c;executed[q].append(c)
 assert not actual.read(1)
 assert len(executed[1])==len(native) and len(executed[2])+len(executed[3])==len(native) and len(cases)==2*len(native)
 pending=binary('compiled/pending.bin');seen={key:0 for key in case_map};audits=[];full=0
 while True:
  first=pending.read(8)
  if not first:break
  q=struct.unpack('<Q',first)[0];identity,ordinal,phase,n=words(pending,4);frame=words(pending,128);control=words(pending,4);s=source[identity]
  seen[q,identity]+=1;assert ordinal==seen[q,identity]
  wanted_phase,wanted_n,cursor=checkpoints[identity][q][ordinal-1];assert (phase,n)==(wanted_phase,wanted_n)
  assert frame[:6]==[0,BASE,REJECT_BASE,0,phase,SENTINEL] and control==[0,n,0,0]
  if q>=2:
   # Exact 14-word emitted layout, independently modeled from this source
   # scan position. Include the predecessor store for the source exit PHI.
   assert n==cursor+1 and cursor>=1 and s['query'][cursor]!=0
   expected=[0,BASE,REJECT_BASE,0,1,SENTINEL,BASE,s['query'][0],BASE+cursor,s['query'][cursor],s['query'][cursor],BASE+cursor,BASE+cursor,BASE+cursor-1]+[0]*114
   assert frame==expected,(q,identity,ordinal,cursor,[(i,a,b) for i,(a,b) in enumerate(zip(frame,expected)) if a!=b]);full+=1
  else:assert frame[23:]==[0]*105
 assert all(seen[key]==int(c['pending']) for key,c in case_map.items())
 for q,items in executed.items():audits.append(dict(variant=q,cases=len(items),pending=sum(int(c['pending']) for c in items),full_words_checked=128 if q>=2 else 6,
  unused_tail_checked='14..127' if q>=2 else '23..127',full_input_bytes_checked_by_controller=2064,control_words_checked=4,errors=0,raw=str(raw)))
 admission=table('compiled/admission.csv');measurements=[];boundaries=[];saved=[];definitions=[]
 for row in admission:
  q=int(row['variant']);log=text(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:assert row['rc']=='0' and all("('"+name+"') is safe for any args" in log for name in ('strcspn_step','probe_read'))
  else:assert int(row['rc'])<0 and ('infinite loop' in log or 'too complex' in log)
  shape=text(f'shape-{q}.log');lines=shape.splitlines();i=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[i+1].split(','))
  assert (slots,size,loops,remaining,cuts,spills)==((6,48,2,2,0,0) if q==0 else (23,184,2,0,2,17) if q==1 else (14,112,1,0,1,8))
  items=executed.get(q,[]);measurements.append(dict(variant=q,load_rc=row['rc'],processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,
   record_bytes=size,spills=spills,loops_before_cut=loops,cuts=cuts,bpf_slots=row['instructions'],jit_bytes=row['jit_bytes'],map_bytes=row['map_bytes'],
   comparisons=len(items),reads=sum(int(c['reads']) for c in items),pending=sum(int(c['pending']) for c in items),maximum_pending=max([int(c['pending']) for c in items] or [0]),errors=0,raw=str(raw)))
  if not q:continue
  phases={int(parts[1]):parts[2] for l in lines if l.startswith('phase,') for parts in [l.split(',')]};assert phases==({1:'strcspn.bb.2',2:'strcspn.bb.3'} if q==1 else {1:'strcspn.bb.2'})
  ir=text(f'{q}.ll');start=ir.index('@strcspn_step(');start=ir.rfind('define ',0,start);body=ir[start:ir.index('\n}',start)]
  fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
  defs={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
  def origin(value):
   if not value.startswith('%'):return value
   expr=defs[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
   if conversion:return origin(conversion[1])
   reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
   return 'reload word '+str(fields[reload[1]]) if reload else value
  stores={i:set() for i in range(slots)}
  for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
  meaning={0:'unused',1:'input argument',2:'reject argument',3:'unused',4:'entry/resume/complete phase',5:'source length result'}
  if q>=2:meaning.update({6:'captured input base',7:'first input byte',8:'next pointer already read',9:'next loaded byte',10:'outer byte PHI',11:'outer pointer PHI',12:'source exit-pointer PHI; stored before conditional branch',13:'outer pointer PHI reload; prior cursor at pending'})
  saved.extend(dict(variant=q,word=i,meaning=meaning.get(i,'conservative source SSA/PHI spill'),stored_values='; '.join(sorted(stores[i])),raw=str(raw)) for i in range(slots))
  blocks=dict(re.findall(r'^([\w.]+):[^\n]*\n(.*?)(?=^[\w.]+:|\Z)',body,re.M|re.S))
  for l in lines:
   if not l.startswith('source_edge,'):continue
   _,latch,header=l.split(',');phase=next(k for k,v in phases.items() if v==header)
   boundaries.append(dict(variant=q,phase=phase,latch=latch,header=header,latch_stores='; '.join(f'{fields[field]} <- {origin(value)}' for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',blocks[latch])),header_loaded_words='; '.join(str(fields[field]) for field in re.findall(r'load i64, ptr (%state\.slot\w*)',blocks[header])),pending=sum(int(c[f'phase{phase}']) for c in items),raw=str(raw)))
  pre=shape.split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0]
  definitions.extend(dict(variant=q,value=name,instruction=expr,raw=str(raw)) for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
 assert table('compiled/verdict.csv')==[dict(cases=str(len(cases)),admitted='3',errors='0')]
 wk={r['function']:r for r in csv.DictReader((ROOT/'archive/history/wk-runs/wk-20261013T184705Z-busybox-worklist/functions-01.csv').open())}
 discovery=raw.parent/'proto-strcspn-literal-20261014-discovery';callers=[]
 for l in gzip.decompress((discovery/'discover.log.gz').read_bytes()).decode().splitlines()[1:]:
  _,value,glob,offset,caller=l.split(',');callers.append(dict(caller=caller,literal_hex=value,global_name=glob,offset=offset,busybox_paths=wk[caller]['paths_blocked'] if caller in wk else 0,raw=str(discovery)))
 assert len(callers)==5
 selected=json.loads(text('selection.json'));priority=[dict(function='strcspn',wk_run=selected['wk_run'],paths=selected['row']['paths_blocked'],cause=selected['row']['cause'],original_admission_gain=0,new_operations=0)]
 attempts=[]
 for suffix,outcome in [('discovery','read actual direct-call literal arguments;extract only strcspn and its two literals;no KVM'),('preflight','all four objects and native body emitted;no KVM'),('01','complete separate native/BPF KVM pair')]:
  path=raw.parent/('proto-strcspn-literal-20261014-'+suffix)
  attempts.append(dict(attempt=suffix,native_calls=len(native) if suffix=='01' else 0,compiled_comparisons=len(cases) if suffix=='01' else 0,errors=0,outcome=outcome,raw=str(path)))
 outputs=[('measurements.csv',measurements),('boundaries.csv',boundaries),('saved-state.csv',saved),('source-values.csv',definitions),('native.csv',native),('cases.csv',cases),('coverage.csv',coverage),('pending-audit.csv',audits),('callers.csv',callers),('priority.csv',priority),('attempts.csv',attempts)]
 for name,data in outputs:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original native calls; {len(cases)} compiled comparisons; {full} full 128-word specialized pending records; zero errors')
 print('Pending by variant',{q:sum(int(c['pending']) for c in items) for q,items in executed.items()})
if __name__=='__main__':main()

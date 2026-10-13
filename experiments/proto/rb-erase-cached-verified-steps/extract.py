#!/usr/bin/env python3
"""Extract the two real KVM verdicts and the four unchanged cuts."""
import argparse,csv,gzip,io,re,json,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==2004 and len(cases)==4008
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('model_errors','trace_errors','access_errors','errors'))
  words=list(map(int,line.split()));identity,completion,count=words[:3];assert identity==int(n['id']) and count==int(n['events']) and completion==0 and len(words)==3+count*3+4352
  trace=[words[i:i+3] for i in range(3,3+count*3,3)];assert sum(bool(x[1]&256) for x in trace)==int(n['writes'])
  for off,flags,value in trace:assert off<=4352*4-8 and not off%4 and (flags&255)>>1 in (4,8) and flags>>9 in (0,1,2)
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  assert c['events']==native[int(c['id'])]['events'] and int(c['calls'])==int(c['pending'])+3
  assert sum(int(c[f'phase{i}']) for i in range(1,9))==int(c['pending']) and all(c[f'phase{i}']=='0' for i in (5,6,7,8))

 assert table('compiled/verdict.csv')==[{'cases':'4008','admitted':'2','errors':'0'}]
 measurements=[];headers=None
 for x in table('compiled/admission.csv'):
  q=int(x['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('cached_erase_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:assert x['rc']=='-22';rejection=next(line.strip() for line in log.splitlines() if 'infinite loop detected' in line)
  lines=read(f'shape-{q}.log').splitlines();assert all(v in lines for v in ('inlined_calls,1','promoted_locals,0'))
  k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==4 and (remaining,cuts)==((0,4) if q else (4,0)) and record==slots*8
  if q:
   assert (slots,record,spills)==(99,792,93);h={int(n):name for n,name in re.findall(r'^phase,(\d+),(.+)$','\n'.join(lines),re.M)}
   if headers:assert headers==h
   headers=h
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(2004 if q else 0)
  measurements.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),writes=sum(int(native[int(c['id'])]['writes']) for c in selected),calls=sum(int(c['calls']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,log_bytes=len(log.encode()),raw=str(raw),execution_raw=str(raw) if q else 'unrun'))
 boundaries=[]
 labels=['cached_successor_left','cached_successor_parent','erasure_successor_left','repair_black_height']
 latches=['rb_erase_cached.bb.3','rb_erase_cached.bb.5','rb_erase.bb.12.i','rb_erase.bb.33.i']
 for phase in range(1,5):
  selected=[c for c in cases if c['quantum']=='1'];boundaries.append(dict(phase=phase,source_loop=labels[phase-1],header=headers[phase],latch=latches[phase-1],
   executed_pending_returns=sum(int(c[f'phase{phase}']) for c in selected),cases=sum(int(c[f'phase{phase}'])>0 for c in selected),native_edge_recovery='not separately instrumented',raw=str(raw)))
 coverage=[]
 for label,predicate in [('complete_all_black',lambda n:n['shape']=='0'),('ascending_insertions',lambda n:n['shape']=='1'),('descending_insertions',lambda n:n['shape']=='2'),('alternating_insertions',lambda n:n['shape']=='3'),('balanced_insertions',lambda n:n['shape']=='4'),('consistent_minimum_cache',lambda n:n['pattern']=='0'),('diagnostic_cache_at_victim',lambda n:n['pattern']=='1'),('diagnostic_null_cache',lambda n:n['pattern']=='2'),('single_node',lambda n:n['nodes']=='1'),('63_nodes',lambda n:n['nodes']=='63'),('cached_first',lambda n:n['target']=='0')]:
  selected=[n for n in native if predicate(n)];assert selected
  ids={n['id'] for n in selected};cmp=[c for c in cases if c['id'] in ids];coverage.append(dict(category=label,original_calls=len(selected),compiled_comparisons=len(cmp),events=sum(int(n['events']) for n in selected),writes=sum(int(n['writes']) for n in selected),pending=sum(int(c['pending']) for c in cmp),errors=0,raw=str(raw)))
 selection=json.loads(read('selection.json'));current=selection['blocker'];assert current['callee']=='rb_erase_cached' and current['functions']==841 and current['cause'].startswith('loop_bound:')
 priority=[dict(function=current['callee'],completed_run=selection['wk_run'],busybox_paths=current['functions'],cause=current['cause'],owner=current['owner'],original_admission_gain=0,new_operations=0)]
 attempts=[dict(stage='old WK extraction tool',raw='results/proto-rb-erase-cached-20261013-preflight/extraction.log.gz',outcome='old linker absent; no source extracted',execution='unrun'),
  dict(stage='source signature',raw='results/proto-rb-erase-cached-20261013-preflight/original-root.ll.gz',outcome='canonical physical function returns void; initial pointer-result expectation refuses',execution='unrun'),
  dict(stage='first runner',raw='results/proto-rb-erase-cached-20261013-01/failure.log.gz',outcome='missing leaf after the preflight signature refusal',execution='unrun'),
  dict(stage='corrected source preparation',raw='results/proto-rb-erase-cached-20261013-preflight/shape-retry.log.gz',outcome='current linker; actual void ABI; unchanged generic cut',execution='unrun'),
  dict(stage='native KVM',raw=str(raw)+'/native/control.rc.gz',outcome='rc 0;2004 originals and2004 observations',execution='completed'),
  dict(stage='compiled KVM',raw=str(raw)+'/compiled/control.rc.gz',outcome='rc 0;4008 admitted-form comparisons',execution='completed')]
 ir=read('1.ll');start=ir.index('define i64 @cached_erase_step(');body=ir[start:ir.index('\n}',start)]
 fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
 definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  if reload:return 'reload word '+str(fields[reload[1]])
  return value
 stores={i:set() for i in range(99)}
 for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 semantic={0:'victim node argument',1:'cached root argument',2:'unused',3:'unused',4:'phase 0 initial / 1-4 saved header / 5 complete',5:'diagnostic completion word for void source',6:'captured victim node',7:'captured cached root',8:'cached-leftmost field address',60:'cached successor left-descent current pointer PHI',61:'cached successor parent-climb current pointer PHI',65:'erasure successor current pointer PHI',66:'erasure successor parent PHI',75:'repair parent PHI',76:'repair deficient-child PHI'}
 saved=[dict(word=i,byte_offset=8*i,meaning=semantic.get(i,'conservative SSA or PHI temporary'),stored_values='; '.join(sorted(stores[i])),raw=str(raw)) for i in range(99)]
 for name,data in [('measurements.csv',measurements),('saved-state.csv',saved),('boundaries.csv',boundaries),('coverage.csv',coverage),('cases.csv',cases),('native.csv',native),('priority.csv',priority),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original calls; {len(cases)} compiled comparisons; {sum(int(c["events"]) for c in cases)} accesses; zero errors')
if __name__=='__main__':main()

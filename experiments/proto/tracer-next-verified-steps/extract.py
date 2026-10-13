#!/usr/bin/env python3
"""Audit the two KVM streams; report source edges without changing IR."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000
HEAD=608

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==8800 and len(cases)==17600
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('model_errors','trace_errors','access_errors','errors')) and n['result']==n['expected']
  words=list(map(int,line.split()));identity,result,count=words[:3]
  assert identity==int(n['id']) and result==int(n['result']) and count==int(n['events']) and len(words)==3+count*3
  trace=[words[i:i+3] for i in range(3,len(words),3)];cursor=0
  def take(off,flags):
   nonlocal cursor
   x=trace[cursor];cursor+=1;assert x[:2]==[off,flags],(identity,cursor,x,off,flags);return x[2]
  assert take(104,528)==BASE+256
  pos=int(n['position']);assert take(128,16)==pos and take(128,272)==pos+1
  start=int(n['start']);flags=int(n['flags']);node=0;sampled=visits=backedges=allow_reads=next_reads=0;answer=0;seen=set()
  if start>=0:
   node=take(2048+192*start+128,528);next_reads+=1
   if node:
    assert take(520,8)==flags;sampled=1
    if flags&1:answer=node
    else:
     while node:
      off=node-BASE;assert off>=2048 and not (off-2048)%192 and (off-2048)//192<int(n['nodes']) and off not in seen
      seen.add(off);visits+=1;permitted=take(off+157,2);assert permitted in (0,1);allow_reads+=1
      if permitted:answer=node;break
      node=take(off+128,528);next_reads+=1
      if node:backedges+=1
  assert cursor==count and answer==result and backedges==int(n['backedges'])
  assert sum(bool(x[1]&256) for x in trace)==1
  edges.append(dict(id=identity,nodes=n['nodes'],pattern=n['pattern'],order=n['order'],start=start,flags=flags,position=pos,
   sampled_flags=sampled,global_fast=bool(sampled and flags&1),visits=visits,backedges=backedges,allow_reads=allow_reads,next_reads=next_reads,
   result=result,events=count,writes=1,raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])]
  assert c['events']==n['events'] and int(c['calls'])==int(c['pending'])+3
  assert int(c['pending'])==e['backedges']//int(c['quantum']) and c['phase1']==c['pending']
  assert all(c[f'phase{i}']=='0' for i in range(2,9))
 assert table('compiled/verdict.csv')==[{'cases':'17600','admitted':'2','errors':'0'}]
 measurements=[]
 for x in table('compiled/admission.csv'):
  q=int(x['quantum']);log=read(f'compiled/{q}-verifier.log')
  work,limit,maximum,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('tracer_next_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert x['rc']=='-22';rejection=next(line.strip() for line in log.splitlines() if 'infinite loop detected' in line)
  lines=read(f'shape-{q}.log').splitlines();assert 'source_edge,t_next.7629.bb.4,t_next.7629.bb.3' in lines
  k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','))
  assert loops==1 and record==slots*8 and (remaining,cuts)==((0,1) if q else (1,0))
  if q:assert (slots,record,spills)==(15,120,9) and 'phase,1,t_next.7629.bb.3' in lines
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(8800 if q else 0)
  measurements.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],
   record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,
   peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),
   cases=len(selected),events=sum(int(c['events']) for c in selected),writes=len(selected),pending=sum(int(c['pending']) for c in selected),
   maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));blocker=selection['blocker']
 assert blocker['callee']=='t_next.7629' and blocker['functions']==841 and not selection['previous_measured_readmes']
 assert blocker['cause'].startswith('loop_bound:') and not selection['per_function']['admitted']
 priority=[dict(function=blocker['callee'],wk_run=selection['wk_run'],busybox_paths=blocker['functions'],cause=blocker['cause'],
  original_admission_gain=0,new_operations=0)]
 boundaries=[dict(phase=1,latch='t_next.7629.bb.4',header='t_next.7629.bb.3',condition='rejected candidate next pointer is non-NULL',
  saved_next_word=12,saved_caller_choice='phase 1 identifies source global-bit-clear branch; flag value is not carried',conservative_words=15,record_bytes=120,
  native_backedges=sum(e['backedges'] for e in edges),compiled_pending=sum(int(c['pending']) for c in cases if c['quantum']=='1'),
  resumption='read allow_instances from saved next candidate; do not repeat caller prefix, previous next link or flag gate',raw=str(raw))]
 ir=read('1.ll');start=ir.index('define i64 @tracer_next_step(');body=ir[start:ir.index('\n}',start)]
 fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
 definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  if reload:return 'reload word '+str(fields[reload[1]])
  return value
 stores={i:set() for i in range(15)}
 for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 meanings=['seq_file argument','previous tracer pointer or NULL argument','position pointer argument','unused',
  'phase 0 initial / 1 saved eligibility header / 2 complete','returned tracer pointer or NULL','captured seq_file','captured previous tracer pointer',
  'captured position pointer','sampled trace-array pointer','initial selected next tracer','next tracer loaded at latch','current tracer PHI; selected next on resumption',
  'source result PHI','cross-block reload of current tracer PHI']
 saved=[dict(word=i,byte_offset=i*8,meaning=meanings[i],stored_values='; '.join(sorted(stores[i])),raw=str(raw)) for i in range(15)]
 assert 'reload word 11' in stores[12] and 'reload word 10' in stores[12]
 coverage=[]
 for label,predicate in [('null_previous',lambda e:e['start']<0),('null_successor',lambda e:e['start']>=0 and not e['sampled_flags']),
  ('global_flag_fast_path',lambda e:e['global_fast']),('non_global_filter',lambda e:e['sampled_flags'] and not e['global_fast']),
  ('all_ineligible',lambda e:int(e['pattern'])==0),('all_eligible',lambda e:int(e['pattern'])==1),('only_last_eligible',lambda e:int(e['pattern'])==2),
  ('only_first_eligible',lambda e:int(e['pattern'])==3),('alternating_eligibility',lambda e:int(e['pattern'])==4),('unrelated_flag_bit',lambda e:e['flags']==2),
  ('high_and_global_flag_bits',lambda e:e['flags']==0x80000001)]:
  subset=[e for e in edges if predicate(e)];assert subset
  if label=='global_flag_fast_path':assert all(e['allow_reads']==e['backedges']==0 for e in subset)
  if label in ('null_previous','null_successor'):assert all(e['sampled_flags']==e['allow_reads']==e['backedges']==0 for e in subset)
  coverage.append(dict(category=label,original_calls=len(subset),compiled_comparisons=len(subset)*2,
   flags_reads=sum(e['sampled_flags'] for e in subset),allow_reads=sum(e['allow_reads'] for e in subset),backedges=sum(e['backedges'] for e in subset),positive_results=sum(bool(e['result']) for e in subset),errors=0,raw=str(raw)))
 attempts=[dict(stage='retained scoped source',raw='results/proto-trace-format-20261013-preflight/extraction.log.gz',outcome='original two-name scoped extraction; t_next.7629 inspected but not measured then'),
  dict(stage='source reduction/layout',raw='results/proto-tracer-next-20261013-preflight/',outcome='actual tracer body retained; second function removed; no guest'),
  dict(stage='native KVM',raw=str(raw)+'/native/',outcome='8800 originals and observed clones agree on results, input bytes and read order'),
  dict(stage='compiled KVM',raw=str(raw)+'/compiled/',outcome='17600 comparisons; step/group independently admit; unsplit infinite-loop rejection')]
 compact=[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]
 for name,data in [('measurements.csv',measurements),('boundaries.csv',boundaries),('saved-state.csv',saved),('coverage.csv',coverage),('priority.csv',priority),
  ('attempts.csv',attempts),('native-edges.csv',[{k:e[k] for k in ('id','sampled_flags','global_fast','allow_reads','next_reads','backedges','result','events')} for e in edges]),('cases.csv',compact)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(json.dumps(dict(original_calls=len(native),compiled_comparisons=len(cases),events=sum(int(c['events']) for c in cases),
  writes=len(cases),backedges=sum(e['backedges'] for e in edges),errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()

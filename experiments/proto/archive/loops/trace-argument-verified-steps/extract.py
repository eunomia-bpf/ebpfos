#!/usr/bin/env python3
"""Recover source comparison order and both saved edges from native reads."""
import argparse,csv,gzip,io,json,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==1158 and len(cases)==2316
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced']==n['expected'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(n['id']) and result==int(n['result'])
  trace=[words[i:i+3] for i in range(3,len(words),3)];assert len(trace)==count==int(n['events'])
  cursor=0
  def take(off,flags):
   nonlocal cursor
   x=trace[cursor];cursor+=1;assert x[:2]==[off,flags],(identity,cursor,x,off,flags);return x[2]
  ao=64;bo=64 if n['mode']=='1' else 8192
  ac=take(ao+32,8);bc=take(bo+32,8);assert ac==int(n['a_count']) and bc==int(n['b_count'])
  visited=matched=name_comparisons=byte_pairs=outer=inner=type_exit=count_exit=name_exit=0
  if ac!=bc:expected=min(ac,bc)+1
  else:
   expected=0
   for i in range(ac):
    visited+=1;ap=ao+48+i*56;bp=bo+48+i*56
    at=take(ap+48,528);bt=take(bp+48,528)
    if at!=bt:expected=i+1;type_exit=1;break
    anc=take(ap+16,8);bnc=take(bp+16,8)
    if anc!=bnc:expected=i+1;count_exit=1;break
    an=take(ap+24,528);bn=take(bp+24,528);assert an and bn;name_comparisons+=1;j=0
    while True:
     av=take(an-0x100000000+j,2);bv=take(bn-0x100000000+j,2);byte_pairs+=1
     if av!=bv:expected=i+1;name_exit=1;break
     if not av:matched+=1;break
     inner+=1;j+=1
    if expected:break
    if i+1<ac:outer+=1
  assert cursor==count and expected==result
  edges.append(dict(id=identity,kind=n['kind'],a_count=ac,b_count=bc,result=result,visited_pairs=visited,matched_pairs=matched,name_comparisons=name_comparisons,byte_pairs=byte_pairs,array_backedges=outer,string_backedges=inner,length_exit=int(ac!=bc),type_exit=type_exit,count_exit=count_exit,name_exit=name_exit,events=count,raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];assert c['events']==n['events'] and c['result']==c['oracle']==n['result']
  assert int(c['calls'])==int(c['pending'])+3
  assert sum(int(c[f'phase{i}']) for i in range(1,9))==int(c['pending']) and all(c[f'phase{i}']=='0' for i in range(3,9))
  if c['quantum']=='1':assert (int(c['phase1']),int(c['phase2']))==(e['array_backedges'],e['string_backedges'])
 assert table('compiled/verdict.csv')==[{'cases':'2316','admitted':'2','errors':'0'}]
 original={int(x['quantum']):x for x in table('compiled/admission.csv')};assert set(original)=={0,1,16}
 rows=[];headers=None
 for q,x in original.items():
  log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('trace_arg_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(x['rc'])<0;rejection=next(line.strip() for line in log.splitlines() if 'infinite loop detected' in line or 'too complex' in line or 'too large' in line)
  lines=read(f'shape-{q}.log').splitlines();assert all(v in lines for v in ('probe_bytes,48','arg_bytes,56','inlined_calls,1','promoted_locals,0'))
  k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','))
  assert loops==2 and (remaining,cuts)==((0,2) if q else (2,0)) and record==slots*8
  if q:
   h={int(n):name for n,name in re.findall(r'^phase,(\d+),(.+)$','\n'.join(lines),re.M)};assert record==248 and spills==25
   if headers:assert headers==h
   headers=h
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(1158 if q else 0)
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),writes=0,calls=sum(int(c['calls']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,log_bytes=len(log.encode()),raw=str(raw),execution_raw=str(raw) if q else 'unrun'))
 loop_path=raw/'source-loop-analysis.log.gz'
 if not loop_path.exists():
  with tempfile.NamedTemporaryFile(suffix='.bc') as f:
   f.write(gzip.decompress((raw/'0.bc.gz').read_bytes()));f.flush();argv=['opt-18','-passes=print<loops>','-disable-output',f.name]
   run=subprocess.run(argv,capture_output=True);run.check_returncode();loop_path.write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=run.returncode,scope='retained selected unrestricted unit')).encode()+b'\n'+run.stdout+run.stderr))
 root_loops=read('source-loop-analysis.log').split("Loop info for function 'trace_arg_step':\n",1)[1].split('Loop info for function',1)[0]
 depths={h:int(d) for d,h in re.findall(r'Loop at depth (\d+) containing: %([^,<]+)<header>',root_loops)};assert depths=={headers[1]:1,headers[2]:2}
 boundaries=[]
 for phase,key,label in [(1,'array_backedges','advance_pair_after_equal_name'),(2,'string_backedges','continue_name_after_equal_nonzero_bytes')]:
  selected=[c for c in cases if c['quantum']=='1'];count=sum(int(c[f'phase{phase}']) for c in selected);assert count==sum(e[key] for e in edges)
  boundaries.append(dict(phase=phase,source_loop=label,header=headers[phase],original_loop_depth=phase,executed_backedges=count,cases=sum(int(c[f'phase{phase}'])>0 for c in selected),raw=str(raw)))
 coverage=[]
 for label,predicate in [('equal',lambda n:n['result']=='0'),('type_first',lambda n:n['kind']=='1'),('count_first',lambda n:n['kind']=='2'),('name_first',lambda n:n['kind']=='3'),('simultaneous_differences',lambda n:n['kind']=='4'),('hidden_after_nul',lambda n:n['kind']=='5'),('unequal_lengths',lambda n:n['kind']=='6'),('raw_i32_high_bit',lambda n:int(n['result'])>=0x80000000),('high_byte',lambda n:int(n['byte'])>=128),('long_names',lambda n:int(n['text'])>=63),('same_object',lambda n:n['mode']=='1'),('same_name_pointer',lambda n:n['mode']=='2'),('null_type_identity',lambda n:n['mode']=='3'),('128_arguments',lambda n:n['a_count']==n['b_count']=='128')]:
  selected=[edges[int(n['id'])] for n in native if predicate(n)];assert selected
  coverage.append(dict(category=label,cases=len(selected),visited_pairs=sum(e['visited_pairs'] for e in selected),name_comparisons=sum(e['name_comparisons'] for e in selected),byte_pairs=sum(e['byte_pairs'] for e in selected),array_backedges=sum(e['array_backedges'] for e in selected),string_backedges=sum(e['string_backedges'] for e in selected),events=sum(e['events'] for e in selected),raw=str(raw)))
 for name,data in [('measurements.csv',rows),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('cases.csv',cases),('native.csv',native)]:
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original-native requests; {len(cases)} compiled comparisons; {sum(int(c["events"]) for c in cases)} ordered reads; zero errors')
if __name__=='__main__':main()

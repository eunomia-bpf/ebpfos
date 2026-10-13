#!/usr/bin/env python3
"""Extract early mount matches, subtree boundary and both actual taken edges."""
import argparse,csv,gzip,io,json,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--retry',type=Path,required=True);a=p.parse_args();raw=a.raw;retry=a.retry
 def read(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 def table(root,name):return list(csv.DictReader(io.StringIO(read(root,name))))
 assert all(read(raw,mode+'/control.rc').strip()=='0' for mode in ('native','compiled')) and read(retry,'compiled/control.rc').strip()=='0'
 native=table(raw,'native/cases.csv');cases=table(raw,'compiled/cases.csv');assert len(native)==600 and len(cases)==1200
 edges=[]
 for line,n in zip(read(raw,'native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced']==n['expected'] and int(n['errors'])==int(n['input_errors'])==0
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(n['id']) and result==int(n['result'])
  trace=[words[i:i+3] for i in range(3,len(words),3)];assert len(trace)==count==int(n['events'])
  nodes=int(n['nodes']);cursor=0;visits=[];child_edges=sibling_edges=parent_edges=0;current=1 if nodes else 0;matched=-1
  def address(index):return 0x100000040+index*320
  def node(value):
   assert (value-0x100000040)%320==0
   index=(value-0x100000040)//320;assert 1<=index<=nodes;return index
  def load(index,field,width,pointer):
   nonlocal cursor
   assert 1<=index<=nodes;event=trace[cursor];cursor+=1
   assert event[:2]==[64+index*320+field,(width<<1)|(512 if pointer else 0)]
   return event[2]
  if nodes==0:assert count==0 and result==0 and int(n['visits'])==0
  while current:
   flags=load(current,264,4,False);assert 0<=flags<=0xffffffff;visits.append(current)
   if flags&2:matched=current;assert result==1 and cursor==count;break
   child=load(current,96,8,True)
   if child!=address(current)+96:
    current=node(child-112);child_edges+=1;continue
   walk=current
   while walk!=1:
    sibling=load(walk,112,8,True);parent=load(walk,16,8,True);parent_index=node(parent)
    if sibling==parent+96:parent_edges+=1;walk=parent_index
    else:current=node(sibling-112);sibling_edges+=1;break
   else:current=0;assert result==0 and cursor==count
  assert cursor==count and len(visits)==int(n['visits']) and len(set(visits))==len(visits) and matched==int(n['match'])
  assert child_edges+sibling_edges==max(0,len(visits)-1)
  if result:assert trace[-1][0]==64+matched*320+264 and trace[-1][1]==8 and trace[-1][2]&2
  else:assert len(visits)==nodes
  if n['mode']=='5':assert result==0
  if n['mode']=='8':assert result==int(n['bit']=='1')
  edges.append(dict(id=identity,nodes=nodes,shape=n['shape'],mode=n['mode'],bit=n['bit'],result=result,match=matched,visits=len(visits),child_backedges=child_edges,sibling_backedges=sibling_edges,outer_backedges=child_edges+sibling_edges,parent_backedges=parent_edges,events=count,raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];assert c['events']==n['events'] and c['result']==c['oracle']==n['result']
  assert int(c['calls'])==int(c['pending'])+3
  assert sum(int(c[f'phase{i}']) for i in range(1,9))==int(c['pending']) and all(c[f'phase{i}']=='0' for i in range(3,9))
  if c['quantum']=='1':assert int(c['phase1'])==e['outer_backedges'] and int(c['phase2'])==e['parent_backedges']
 assert table(raw,'compiled/verdict.csv')==[{'cases':'1200','admitted':'2','errors':'0'}]
 original={int(x['quantum']):x for x in table(raw,'compiled/admission.csv')};named={int(x['quantum']):x for x in table(retry,'compiled/admission.csv')}
 assert set(original)=={0,1,16} and set(named)=={1,16}
 assert json.loads(read(raw,'compiled-command.json'))['image_sha256']==json.loads(read(retry,'compiled-command.json'))['image_sha256']
 def stats(log):
  matches=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
  assert matches;result=tuple(map(int,matches[-1]));assert result[1]==1000000;return result
 rows=[];headers={}
 for q,x in original.items():
  log=read(raw,f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=stats(log);evidence=str(raw);log_bytes=len(log.encode())
  if q:
   assert gzip.decompress((raw/f'{q}.o.gz').read_bytes())==gzip.decompress((retry/f'{q}.o.gz').read_bytes())
   full=read(retry,f'compiled/{q}-verifier.log');assert stats(full)==stats(log)
   assert named[q]['rc']==x['rc']=='0' and named[q]['instructions']==x['instructions'] and named[q]['jit_bytes']==x['jit_bytes']
   assert "('mount_unbindable_step') is safe for any args" in full
   if q==16:assert "('parser_group_16') is safe for any args" in full
   evidence=str(retry);log_bytes=len(full.encode());rejection=''
  else:
   assert int(x['rc'])<0;rejection=next(line.strip() for line in log.splitlines() if 'infinite loop detected' in line or 'too complex' in line or 'too large' in line)
  lines=read(raw,f'shape-{q}.log').splitlines();assert 'inlined_calls,0' in lines and 'promoted_locals,0' in lines
  assert 'mount_bytes,312' in lines and 'flags_offset,264' in lines
  index=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[index+1].split(','))
  assert loops==2 and (remaining,cuts)==((0,2) if q else (2,0)) and record==slots*8
  selected_headers={int(n):name for n,name in re.findall(r'^phase,(\d+),(.+)$','\n'.join(lines),re.M)}
  if q:
   assert len(selected_headers)==2 and record==136 and spills==11
   if headers:assert headers==selected_headers
   headers=selected_headers
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(600 if q else 0)
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),writes=0,calls=sum(int(c['calls']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,log_bytes=log_bytes,raw=evidence,execution_raw=str(raw) if q else 'unrun'))
 loop_path=raw/'source-loop-analysis.log.gz'
 if not loop_path.exists():
  with tempfile.NamedTemporaryFile(suffix='.bc') as f:
   f.write(gzip.decompress((raw/'0.bc.gz').read_bytes()));f.flush();argv=['opt-18','-passes=print<loops>','-disable-output',f.name]
   run=subprocess.run(argv,capture_output=True);run.check_returncode();loop_path.write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=run.returncode,scope='retained selected unrestricted unit')).encode()+b'\n'+run.stdout+run.stderr))
 root_loops=read(raw,'source-loop-analysis.log').split("Loop info for function 'mount_unbindable_step':\n",1)[1].split('Loop info for function',1)[0]
 depths={h:int(d) for d,h in re.findall(r'Loop at depth (\d+) containing: %([^,<]+)<header>',root_loops)};assert len(depths)==2
 boundaries=[]
 for phase,header in sorted(headers.items()):
  count=sum(int(c[f'phase{phase}']) for c in cases if c['quantum']=='1');assert count==sum(e['outer_backedges' if phase==1 else 'parent_backedges'] for e in edges)
  boundaries.append(dict(phase=phase,source_loop='next_mount_flags' if phase==1 else 'continue_parent_climb',header=header,original_loop_depth=depths[header],executed_backedges=count,cases=sum(int(c[f'phase{phase}'])>0 for c in cases if c['quantum']=='1'),raw=str(raw)))
 coverage=[]
 selectors=[('null_root',lambda n:n['nodes']=='0'),('found',lambda n:n['result']=='1'),('full_negative_walk',lambda n:n['result']=='0' and n['nodes']!='0'),('match_at_root',lambda n:n['match']=='1'),('public_flag_decoy',lambda n:n['mode']=='5'),('all_private_flag_bits',lambda n:n['mode']=='8'),('deep_chain',lambda n:n['shape']=='0' and n['nodes']=='512')]
 for label,predicate in selectors:
  selected=[edges[int(n['id'])] for n in native if predicate(n)];assert selected
  coverage.append(dict(category=label,cases=len(selected),visits=sum(n['visits'] for n in selected),events=sum(n['events'] for n in selected),outer_backedges=sum(n['outer_backedges'] for n in selected),parent_backedges=sum(n['parent_backedges'] for n in selected),maximum_events=max(n['events'] for n in selected),raw=str(raw)))
 attempts=[dict(attempt=1,native_rc=0,compiled_rc=0,diagnostic='original/clone/recursive flag model and both returning forms execute; compact logs',raw=str(raw)),dict(attempt=2,native_rc='unrun',compiled_rc=0,diagnostic='same exact objects/image; named global loads only',raw=str(retry))]
 for name,data in [('measurements.csv',rows),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original-native requests; {len(cases)} compiled comparisons; {sum(int(c["events"]) for c in cases)} ordered reads; zero errors')
if __name__=='__main__':main()

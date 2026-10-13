#!/usr/bin/env python3
"""Extract parent choice, left-first descent and complete postorder sequences."""
import argparse,csv,gzip,io,json,re,subprocess,tempfile
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--retry',type=Path,required=True);a=p.parse_args();raw=a.raw;retry=a.retry
 def read(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 def table(root,name):return list(csv.DictReader(io.StringIO(read(root,name))))
 assert all(read(raw,mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 assert read(retry,'compiled/control.rc').strip()=='0'
 native=table(raw,'native/cases.csv');cases=table(raw,'compiled/cases.csv');assert len(native)==3413 and len(cases)==6826
 def pointer(index):return 0 if index<0 else 0x100000040+24*index
 def node(value,n):assert value>=0x100000040 and (value-0x100000040)%24==0 and (value-0x100000040)//24<int(n['nodes']);return (value-0x100000040)//24
 edges=[];categories={}
 for line,n in zip(read(raw,'native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced']==n['expected'] and int(n['errors'])==int(n['input_errors'])==0
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(n['id']) and result==int(n['result'])
  trace=[words[i:i+3] for i in range(3,len(words),3)];assert len(trace)==count==int(n['events']) and result==pointer(int(n['next']))
  query=int(n['query']);left_edges=right_edges=visited=0;category='null_request';cursor=0
  if query<0:assert trace==[] and result==0
  else:
   address,flags,packed=trace[0];cursor=1;assert address==64+24*query and flags==1040 and packed&3==int(n['tag'])
   parent=packed&~3
   if parent==0:assert count==1 and result==0;category='root_finished'
   else:
    parent_index=node(parent,n);left=trace[1];cursor=2;assert left[:2]==[64+24*parent_index+16,528]
    if left[2]!=pointer(query):assert count==2 and result==parent;category='return_parent_from_right'
    else:
     right=trace[2];cursor=3;assert right[:2]==[64+24*parent_index+8,528]
     if right[2]==0:assert count==3 and result==parent;category='return_parent_without_sibling'
     else:
      category='descend_right_sibling';current=right[2]
      while True:
       index=node(current,n);visited+=1;event=trace[cursor];cursor+=1
       assert event[:2]==[64+24*index+16,528]
       if event[2]:current=event[2];left_edges+=1;continue
       event=trace[cursor];cursor+=1;assert event[:2]==[64+24*index+8,528]
       if event[2]:current=event[2];right_edges+=1;continue
       assert result==current and cursor==count;break
  assert cursor==count and left_edges==int(n['left_backedges']) and right_edges==int(n['right_backedges'])
  categories[identity]=category
  edges.append(dict(id=identity,tree=n['tree'],category=category,query=query,next=n['next'],descendant_visits=visited,left_backedges=left_edges,right_backedges=right_edges,events=count,raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];assert c['events']==n['events'] and c['result']==c['oracle']==n['result']
  assert int(c['calls'])==int(c['pending'])+3
  assert sum(int(c[f'phase{i}']) for i in range(1,9))==int(c['pending']) and all(c[f'phase{i}']=='0' for i in range(2,9))
  if c['quantum']=='1':assert int(c['phase1'])==int(n['left_backedges'])+int(n['right_backedges'])
 assert table(raw,'compiled/verdict.csv')==[{'cases':'6826','admitted':'2','errors':'0'}]
 # Independently composed next results must enumerate the recursive postorder.
 groups=defaultdict(list)
 for n in native:groups[int(n['tree'])].append(n)
 sequences=[]
 for identity,group in sorted(groups.items()):
  actual=[n for n in group if int(n['query'])>=0];actual.sort(key=lambda n:int(n['post_index']));first=group[0]
  count=int(first['nodes']);assert len(actual)==count and [int(n['post_index']) for n in actual]==list(range(count))
  assert len({n['query'] for n in actual})==count
  for i,n in enumerate(actual):assert int(n['next'])==(int(actual[i+1]['query']) if i+1<count else -1)
  indices={int(n['query']):n for n in actual};at=int(actual[0]['query']) if actual else -1;walk=[]
  while at>=0:
   assert at not in walk;walk.append(at);at=int(indices[at]['next'])
  assert walk==[int(n['query']) for n in actual] and (not walk or walk[-1]==0)
  for q in ('1','16'):
   selected={int(c['id']):c for c in cases if c['quantum']==q and native[int(c['id'])]['tree']==str(identity)}
   assert len(selected)==len(group)
   for n in actual:assert int(selected[int(n['id'])]['result'])==pointer(int(n['next']))
  sequences.append(dict(tree=identity,kind=first['kind'],variant=first['variant'],tag=first['tag'],nodes=count,first=walk[0] if walk else -1,visited=len(walk),last=walk[-1] if walk else -1,native_sequence_errors=0,single_sequence_errors=0,group_sequence_errors=0,raw=str(raw)))
 original={int(x['quantum']):x for x in table(raw,'compiled/admission.csv')};named={int(x['quantum']):x for x in table(retry,'compiled/admission.csv')}
 assert set(original)=={0,1,16} and set(named)=={1,16}
 assert json.loads(read(raw,'compiled-command.json'))['image_sha256']==json.loads(read(retry,'compiled-command.json'))['image_sha256']
 def stats(log):
  matches=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
  assert matches;result=tuple(map(int,matches[-1]));assert result[1]==1000000;return result
 rows=[];header=None
 for q,x in original.items():
  log=read(raw,f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=stats(log);evidence=str(raw);log_bytes=len(log.encode())
  if q:
   assert gzip.decompress((raw/f'{q}.o.gz').read_bytes())==gzip.decompress((retry/f'{q}.o.gz').read_bytes())
   full=read(retry,f'compiled/{q}-verifier.log');assert stats(full)==stats(log)
   assert named[q]['rc']==x['rc']=='0' and named[q]['instructions']==x['instructions'] and named[q]['jit_bytes']==x['jit_bytes']
   assert "('postorder_step') is safe for any args" in full
   if q==16:assert "('parser_group_16') is safe for any args" in full
   evidence=str(retry);log_bytes=len(full.encode());rejection=''
  else:
   assert int(x['rc'])<0;rejection=next(line.strip() for line in log.splitlines() if 'infinite loop detected' in line or 'too complex' in line or 'too large' in line)
  lines=read(raw,f'shape-{q}.log').splitlines();assert 'inlined_calls,0' in lines and 'promoted_locals,0' in lines
  index=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[index+1].split(','))
  assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0)) and record==slots*8
  headers={int(n):name for n,name in re.findall(r'^phase,(\d+),(.+)$','\n'.join(lines),re.M)}
  if q:
   assert len(headers)==1 and record==120 and spills==9
   if header:assert header==headers[1]
   header=headers[1]
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(3413 if q else 0)
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),writes=0,calls=sum(int(c['calls']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,log_bytes=log_bytes,raw=evidence,execution_raw=str(raw) if q else 'unrun'))
 loop_path=raw/'source-loop-analysis.log.gz'
 if not loop_path.exists():
  with tempfile.NamedTemporaryFile(suffix='.bc') as f:
   f.write(gzip.decompress((raw/'0.bc.gz').read_bytes()));f.flush();argv=['opt-18','-passes=print<loops>','-disable-output',f.name]
   run=subprocess.run(argv,capture_output=True);run.check_returncode();loop_path.write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=run.returncode,scope='retained selected unrestricted unit')).encode()+b'\n'+run.stdout+run.stderr))
 root_loops=read(raw,'source-loop-analysis.log').split("Loop info for function 'postorder_step':\n",1)[1].split('Loop info for function',1)[0]
 depths={h:int(d) for d,h in re.findall(r'Loop at depth (\d+) containing: %([^,<]+)<header>',root_loops)};assert depths=={header:1}
 count=sum(int(c['phase1']) for c in cases if c['quantum']=='1');assert count==sum(e['left_backedges']+e['right_backedges'] for e in edges)
 boundaries=[dict(phase=1,source_loop='follow_selected_child_from_shared_latch',header=header,original_loop_depth=1,left_backedges=sum(e['left_backedges'] for e in edges),right_backedges=sum(e['right_backedges'] for e in edges),executed_backedges=count,cases=sum(int(c['phase1'])>0 for c in cases if c['quantum']=='1'),raw=str(raw))]
 coverage=[]
 selectors=[(label,lambda n,label=label:categories[int(n['id'])]==label) for label in ('null_request','root_finished','return_parent_from_right','return_parent_without_sibling','descend_right_sibling')]
 selectors += [(label,lambda n,kind=kind:int(n['kind'])==kind) for kind,label in enumerate(('empty_tree','complete_black_tree','low_bit_diagnostics','single_chain','sibling_chain','left_preferred_forks'))]
 for label,predicate in selectors:
  selected=[n for n in native if predicate(n)];assert selected
  coverage.append(dict(category=label,cases=len(selected),events=sum(int(n['events']) for n in selected),left_backedges=sum(int(n['left_backedges']) for n in selected),right_backedges=sum(int(n['right_backedges']) for n in selected),maximum_events=max(int(n['events']) for n in selected),raw=str(raw)))
 attempts=[dict(attempt=1,native_rc=0,compiled_rc=0,diagnostic='original/clone/recursive order and both returning forms execute; compact logs',raw=str(raw)),dict(attempt=2,native_rc='unrun',compiled_rc=0,diagnostic='same exact objects/image; named global loads only',raw=str(retry))]
 for name,data in [('measurements.csv',rows),('boundaries.csv',boundaries),('native-edges.csv',edges),('sequences.csv',sequences),('coverage.csv',coverage),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original-native requests; {len(cases)} compiled comparisons; {len(sequences)} complete postorder sequences; {sum(int(c["events"]) for c in cases)} ordered reads; zero errors')
if __name__=='__main__':main()

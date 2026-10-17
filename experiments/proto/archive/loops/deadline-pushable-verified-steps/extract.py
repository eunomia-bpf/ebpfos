#!/usr/bin/env python3
"""Recover candidate filtering and all three tree cuts from native reads."""
import argparse,csv,gzip,io,json,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==732 and len(cases)==1464
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced']==n['expected'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(n['id']) and result==int(n['result'])
  trace=[words[i:i+3] for i in range(3,len(words),3)];assert len(trace)==count==int(n['events'])
  cursor=0
  def take(off,flags):
   nonlocal cursor
   x=trace[cursor];cursor+=1;assert x[:2]==[off,flags],(identity,cursor,x,off,flags);return x[2]
  root=take(2096,528);node=take(2104,528) if root else 0
  visited=mask_reads=on_cpu_skips=affinity_skips=outer=descend=ascend=empty_nodes=0;expected=0;seen=[]
  while node:
   assert node not in seen;seen.append(node);visited+=1;offset=node-0x100000000
   running=take(offset-908,8)
   if running:on_cpu_skips+=1
   else:
    mask=take(offset-152,16);mask_reads+=1
    if mask&(1<<int(n['cpu'])):expected=node-960;break
    affinity_skips+=1
   packed=take(offset,1040)
   if packed==node:empty_nodes+=1;node=0;break
   right=take(offset+8,528)
   if right:
    child=right
    while True:
     left=take(child-0x100000000+16,528)
     if not left:successor=child;break
     descend+=1;child=left
   else:
    current=node
    while True:
     parent=take(current-0x100000000,1040)&~3
     if not parent:successor=0;break
     parent_right=take(parent-0x100000000+8,528)
     if current!=parent_right:successor=parent;break
     ascend+=1;current=parent
   node=successor
   if node:outer+=1
  assert cursor==count and expected==result
  assert visited==on_cpu_skips+affinity_skips+int(bool(result))
  edges.append(dict(id=identity,kind=n['kind'],pattern=n['pattern'],cpu=n['cpu'],nodes=n['nodes'],result=result,visited=visited,mask_reads=mask_reads,on_cpu_skips=on_cpu_skips,affinity_skips=affinity_skips,outer_backedges=outer,left_backedges=descend,parent_backedges=ascend,empty_node_exit=empty_nodes,events=count,raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];assert c['events']==n['events'] and c['result']==c['oracle']==n['result']
  assert int(c['calls'])==int(c['pending'])+3
  assert sum(int(c[f'phase{i}']) for i in range(1,9))==int(c['pending']) and all(c[f'phase{i}']=='0' for i in range(4,9))
  if c['quantum']=='1':assert (int(c['phase1']),int(c['phase2']),int(c['phase3']))==(e['outer_backedges'],e['left_backedges'],e['parent_backedges'])
 assert table('compiled/verdict.csv')==[{'cases':'1464','admitted':'2','errors':'0'}]
 original={int(x['quantum']):x for x in table('compiled/admission.csv')};assert set(original)=={0,1,16}
 rows=[];headers=None
 for q,x in original.items():
  log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('deadline_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(x['rc'])<0;rejection=next(line.strip() for line in log.splitlines() if 'infinite loop detected' in line or 'too complex' in line or 'too large' in line)
  lines=read(f'shape-{q}.log').splitlines();assert all(v in lines for v in ('layout,task_struct,2368','layout,sched_dl_entity,272','layout,rq,2944','layout,dl_rq,104','layout,cpumask,8','layout,rb_node,24','inlined_calls,0','promoted_locals,0'))
  k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','))
  assert loops==3 and (remaining,cuts)==((0,3) if q else (3,0)) and record==slots*8
  if q:
   h={int(n):name for n,name in re.findall(r'^phase,(\d+),(.+)$','\n'.join(lines),re.M)};assert record==176 and spills==16
   if headers:assert headers==h
   headers=h
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(732 if q else 0)
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),writes=0,calls=sum(int(c['calls']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,log_bytes=len(log.encode()),raw=str(raw),execution_raw=str(raw) if q else 'unrun'))
 loop_path=raw/'source-loop-analysis.log.gz'
 if not loop_path.exists():
  with tempfile.NamedTemporaryFile(suffix='.bc') as f:
   f.write(gzip.decompress((raw/'0.bc.gz').read_bytes()));f.flush();argv=['opt-18','-passes=print<loops>','-disable-output',f.name]
   run=subprocess.run(argv,capture_output=True);run.check_returncode();loop_path.write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=run.returncode,scope='retained selected unrestricted unit')).encode()+b'\n'+run.stdout+run.stderr))
 root_loops=read('source-loop-analysis.log').split("Loop info for function 'deadline_step':\n",1)[1].split('Loop info for function',1)[0]
 depths={h:int(d) for d,h in re.findall(r'Loop at depth (\d+) containing: %([^,<]+)<header>',root_loops)};assert depths=={headers[1]:1,headers[2]:2,headers[3]:2}
 boundaries=[]
 for phase,key,label in [(1,'outer_backedges','test_saved_successor_candidate'),(2,'left_backedges','descend_saved_left_child'),(3,'parent_backedges','continue_with_saved_parent')]:
  selected=[c for c in cases if c['quantum']=='1'];count=sum(int(c[f'phase{phase}']) for c in selected);assert count==sum(e[key] for e in edges)
  boundaries.append(dict(phase=phase,source_loop=label,header=headers[phase],original_loop_depth=1 if phase==1 else 2,executed_backedges=count,cases=sum(int(c[f'phase{phase}'])>0 for c in selected),raw=str(raw)))
 coverage=[]
 for label,predicate in [('found',lambda n:n['result']!='0'),('absent',lambda n:n['result']=='0'),('complete_balanced',lambda n:n['kind']=='1'),('left_chain',lambda n:n['kind']=='2'),('right_chain',lambda n:n['kind']=='3'),('alternating_chain',lambda n:n['kind']=='4'),('last_eligible',lambda n:n['pattern']=='2'),('running_skips',lambda n:n['pattern']=='6'),('other_cpu_bits_only',lambda n:n['pattern']=='7'),('empty_root_with_cache',lambda n:n['kind']=='5'),('null_cached_first',lambda n:n['kind']=='6'),('marked_empty_node',lambda n:n['kind']=='7'),('packed_parent_tags',lambda n:n['kind']=='8'),('cpu63',lambda n:n['cpu']=='63'),('63_tasks',lambda n:n['nodes']=='63')]:
  selected=[edges[int(n['id'])] for n in native if predicate(n)];assert selected
  coverage.append(dict(category=label,cases=len(selected),visited=sum(e['visited'] for e in selected),mask_reads=sum(e['mask_reads'] for e in selected),on_cpu_skips=sum(e['on_cpu_skips'] for e in selected),affinity_skips=sum(e['affinity_skips'] for e in selected),outer_backedges=sum(e['outer_backedges'] for e in selected),left_backedges=sum(e['left_backedges'] for e in selected),parent_backedges=sum(e['parent_backedges'] for e in selected),events=sum(e['events'] for e in selected),raw=str(raw)))
 assert 'btq' in read('native-disassembly.log')
 assert 'P_X86_LOWER changed=1 unmapped=0' in read('landed-assembly.log')
 assert json.loads(read('assembly-input.json'))['sha256']=='f706062809b8fd5206cef49d74ec7adc4f570f3eb4e85342a83d3e233dbe898d'
 for name,data in [('measurements.csv',rows),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('cases.csv',cases),('native.csv',native)]:
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original-native requests; {len(cases)} compiled comparisons; {sum(int(c["events"]) for c in cases)} ordered reads; zero errors')
if __name__=='__main__':main()

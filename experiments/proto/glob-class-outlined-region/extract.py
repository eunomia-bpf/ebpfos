#!/usr/bin/env python3
"""Audit source traces, unchanged complete records and outlined region edges."""
import argparse,csv,gzip,io,json,re,struct
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
PATTERN_BASE=64;TEXT_BASE=4096;ADDRESS_BASE=0x100000000

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def payload(n):
  path=raw/(n+'.gz')
  return gzip.decompress(path.read_bytes()) if path.exists() else gzip.decompress(gzip.decompress((raw/(n+'.gz.gz')).read_bytes()))
 def read(n):return payload(n).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 context=json.loads(read('context.json'));assert all(json.loads(read(mode+'-command.json'))['image_sha256']==context['image_sha256'] for mode in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==2394 and len(cases)==4788
 assert all(n['errors']=='0' and n['result']==n['original']==n['expected'] for n in native)
 edges=[]
 for line in read('native/oracle.txt').splitlines():
  v=list(map(int,line.split()));id,result,count=v[:3];taken=v[3:6];trace=[v[i:i+3] for i in range(6,len(v),3)];n=native[id]
  assert len(trace)==count and result==int(n['result']) and taken==[int(n[f'phase{i}']) for i in (1,2,3)]
  pattern_reads=text_reads=0;end=int(n['end']);plen=int(n['pattern_bytes']);tlen=int(n['text_bytes'])
  for off,flags,value in trace:
   assert flags==2 and 0<=value<256
   if PATTERN_BASE<=off<=PATTERN_BASE+plen:pattern_reads+=1
   else:
    assert TEXT_BASE<=off<=TEXT_BASE+tlen and (end<0 or off<TEXT_BASE+end),(id,off,end)
    text_reads+=1
  edges.append(dict(id=id,phase1=taken[0],phase2=taken[1],phase3=taken[2],reads=count,pattern_reads=pattern_reads,text_reads=text_reads,pattern_read_past_nul=0,text_read_at_or_past_end=0,result=result))
 assert len(edges)==2394
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];q=int(c['quantum']);assert q in (1,2)
  assert (c['result'],c['reads'])==(n['result'],n['reads']);assert int(c['pending'])==sum(e[f'phase{i}'] for i in (1,2,3))
  assert int(c['calls'])==int(c['pending'])+3 and sum(int(c[f'phase{i}']) for i in (1,2,3))==int(c['pending'])
  assert tuple(int(c[f'phase{i}']) for i in (1,2,3))==tuple(e[f'phase{i}'] for i in (1,2,3))
 assert rows('compiled/verdict.csv')==[{'cases':'4788','errors':'0'}]
 measured=[];boundaries=[];stacks=[]
 for r in rows('compiled/admission.csv'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  shape=read(f'shape-{q}.log');m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',shape);assert m
  slots,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==3 and (remaining,cuts)==((0,3) if q else (3,0))
  sizes=[(name,int(size,16)) for name,size in re.findall(r'Functions: \[([^\]]+)\]\n    Size: 0x([0-9A-Fa-f]+)',read(f'stack-{q}.log'))];assert sizes
  stacks.extend(dict(variant=q,function=name,backend_stack_bytes=size,raw=str(raw)) for name,size in sizes)
  if q:assert all(size==0 for _,size in sizes)
  selected=[c for c in cases if int(c['quantum'])==q]
  if q:
   assert r['rc']=='0' and "('glob_lookup_step') is safe for any args" in log
   assert "('probe_read') is safe for any args" in log
   if q==2:assert "('glob_class_span') is safe for any args" in log
   assert (slots,size,spills)==(98,784,92);rejection=''
   if q==1:
    for phase,latch,header in re.findall(r'source_edge,(\d+),([^\n,]+),([^\n,]+)',shape):
     key='phase'+phase
     boundaries.append(dict(phase=phase,latch=latch,header=header,native_taken_backedges=sum(e[key] for e in edges),jit_pending_returns=sum(int(c['phase'+phase]) for c in selected),raw=str(raw)))
  else:
   assert int(r['rc'])<0;m=re.search(r'infinite loop detected at insn \d+|The sequence of \d+ jumps is too complex\.|BPF program is too large\. Processed \d+ insn',log);assert m;rejection=m.group()
  measured.append(dict(variant=q,load_rc=r['rc'],rejection=rejection,instructions=r['instructions'],jit_bytes=r['jit_bytes'],map_bytes=r['map_bytes'],backend_stack_bytes=sum(size for _,size in sizes),record_bytes=size,spills=spills,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q!=0),independent_class_span=int(q==2),cases=len(selected),phase1=sum(int(c['phase1']) for c in selected),phase2=sum(int(c['phase2']) for c in selected),phase3=sum(int(c['phase3']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),reads=sum(int(c['reads']) for c in selected),pending=sum(int(c['pending']) for c in selected),errors=0,raw=str(raw)))
 sel=json.loads(read('selection.json'));priority=[dict(function='glob_match_str',wk_worklist=sel['priority'],busybox_paths=sel['blocker']['paths_blocked'],cause=sel['blocker']['cause'],new_operations=0)]
 attempts=[dict(attempt='preflight',stage='build identical generic controls and inspect the selected region; no KVM',native_rc='unrun',compiled_rc='unrun',raw='results/proto-glob-region-20261014-preflight'),dict(attempt='preflight-02',stage='LLVM validation rejects new call without debug location; no KVM',native_rc='unrun',compiled_rc='unrun',raw='results/proto-glob-region-20261014-preflight-02'),dict(attempt='01',stage='add call-site debug location; separate original-native and BPF KVM pair',native_rc=0,compiled_rc=0,raw=str(raw))]
 outputs=[('stack.csv',stacks),('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('native.csv',native),('cases.csv',cases),('priority.csv',priority),('attempts.csv',attempts)]
 source=read('shape-1.log').split('PRE_CUT_BEGIN\n',1)[1].split('PRE_CUT_END',1)[0];precut={m[1]:m[2] for m in re.finditer(r'^\s*(%[\w.]+) = (.*)$',source,re.M)};ir=read('1.ll');begin=re.search(r'define[^\n]*@glob_lookup_step\(',ir).start();body=ir[begin:ir.index('\n}',begin)+2];postcut={m[1]:m[2].split(', !dbg',1)[0] for m in re.finditer(r'^\s*(%[\w.]+) = (.*)$',body,re.M)};slots={m[1]:int(m[2]) for m in re.finditer(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
 def origin(value,visited=None):
  visited=set() if visited is None else visited
  if value in visited or value in precut:return value
  visited.add(value);statement=postcut.get(value,'')
  if statement.startswith(('ptrtoint ','inttoptr ','zext ','trunc ','bitcast ')):
   operands=re.findall(r'%[\w.]+',statement)
   if operands:return origin(operands[0],visited)
  return value
 stored={}
 for m in re.finditer(r'store i64 ([^,]+), ptr (%state\.slot\w*)',body):
  cell=slots[m[2]]
  if cell>=6:stored.setdefault(cell,origin(m[1]))
 assert set(stored)==set(range(6,98));definitions={};uses=[];block=''
 for line in source.splitlines():
  label=re.match(r'^([\w.]+):',line)
  if label:block=label[1]
  d=re.match(r'^\s*(%[\w.]+) = (.*)$',line);statement=d[2] if d else line
  if d:definitions[d[1]]=(block,statement)
  if line.startswith(' '):uses.append((block,statement))
 phis=[v for v,(_,s) in definitions.items() if s.startswith('phi ')];cross=[v for v,(home,s) in definitions.items() if not s.startswith(('phi ','alloca ')) and any(v in re.findall(r'%[\w.]+',u) and (home!=b or u.startswith('phi ')) for b,u in uses)];original={6+i:v for i,v in enumerate(cross+phis)};saved=[]
 for cell,first in sorted(stored.items()):
  value=original.get(cell,first);statement=precut.get(value,postcut.get(value,'constant or generated reload'));operands=re.findall(r'%state\.slot\w*',statement);kind='cross-block value' if cell<6+len(cross) else 'PHI' if cell<6+len(cross)+len(phis) else 'generated PHI reload';saved.append(dict(cell=cell,storage_bits=64,kind=kind,source_value=value,source_statement=statement,first_written_value=first,referenced_cell=slots[operands[0]] if kind=='generated PHI reload' and operands else ''))
 outputs += [('saved-values.csv',saved),('source-values.csv',[dict(value=v,instruction=s) for v,s in precut.items()])]
 # Snapshots contain every frame word (including unused tail) plus all eight
 # controls. Both arms stop at the same source backedges, so compare directly.
 blob=payload('compiled/records.bin');stride=(4+256+8)*8;assert len(blob)%stride==0
 seen=Counter();pending=Counter();completed=Counter();baseline={};paired=0;states=[]
 case_map={(int(c['quantum']),int(c['id'])):c for c in cases}
 for pos in range(0,len(blob),stride):
  q,identity,call,status=struct.unpack_from('<4Q',blob,pos);assert (q,identity) in case_map and status in (0,1)
  key=(identity,call);assert call==seen[q,identity];seen[q,identity]+=1
  frame=struct.unpack_from('<256Q',blob,pos+32);controls=struct.unpack_from('<8Q',blob,pos+32+256*8)
  assert controls[0]==0 and controls[1]<=int(native[identity]['reads']) and controls[2:]==(0,)*6
  assert frame[0]==0 and not any(frame[98:]) and frame[1]==ADDRESS_BASE+PATTERN_BASE and frame[2]==ADDRESS_BASE+TEXT_BASE
  end=int(native[identity]['end']);assert frame[3]==(0 if end<0 else ADDRESS_BASE+TEXT_BASE+end)
  assert frame[4] in ((1,2,3) if not status else (4,)) and frame[5]==(0xa55a1234deadcafe if not status else int(native[identity]['result']))
  if status:completed[q,identity]+=1
  else:pending[q,identity]+=1
  state=blob[pos+32:pos+stride]
  if q==1:assert key not in baseline;baseline[key]=state
  else:assert q==2 and baseline.pop(key)==state;paired+=1
 assert not baseline and paired==sum(int(c['pending'])+1 for c in cases if c['quantum']=='1')
 for (q,identity),case in sorted(case_map.items()):
  assert pending[q,identity]==int(case['pending']) and completed[q,identity]==1 and seen[q,identity]==pending[q,identity]+1
  states.append(dict(variant=q,id=identity,pending=pending[q,identity],completed=1,compared_frame_words=256,compared_control_words=8,common_prefix_and_tail_checks=1,errors=0,raw=str(raw)))
 outputs.append(('records.csv',states))
 def function_ir(q,name):
  return re.search(r'^define[^\n]*@'+name+r'\(.*?^}',read(f'{q}.ll'),re.M|re.S).group()
 control_ir=function_ir(1,'glob_lookup_step');helper_ir=function_ir(2,'glob_class_span');outlined_ir=function_ir(2,'glob_lookup_step')
 def fields(body):return {n:int(i) for n,i in re.findall(r'(%[\w.]+) = getelementptr i64, ptr %state, i64 (\d+)',body)}
 def blocks(body):return dict(re.findall(r'^([\w.]+):[^\n]*\n(.*?)(?=^[\w.]+:|\Z)',body,re.M|re.S))
 maps=[fields(control_ir),fields(helper_ir)];bodies=[blocks(control_ir),blocks(helper_ir)];accesses=[];regions=[]
 for n in range(9,14):
  block=f'glob_match_str.bb.{n}';sequences=[]
  for q,index in ((1,0),(2,1)):
   text=bodies[index][block+('.outlined' if index else '')];sequence=[]
   for line in text.splitlines():
    match=re.search(r'(load|store) i64(?:,| [^,]+,) ptr (%[\w.]+)',line)
    if match:
     operation,field=match.groups();assert field in maps[index];word=maps[index][field];sequence.append((operation,word));accesses.append(dict(variant=q,block=block,ordinal=len(sequence),operation=operation,word=word,byte_offset=word*8,raw=str(raw)))
   sequences.append(sequence)
  assert sequences[0]==sequences[1]
  regions.append(dict(source_block=block,helper_block=block+'.outlined',instructions=int(dict(re.findall(r'^region_block,([^,]+),(\d+)$',read('shape-2.log'),re.M))[block]),record_reads=sum(op=='load' for op,_ in sequences[0]),record_writes=sum(op=='store' for op,_ in sequences[0]),record_words_read=';'.join(str(w) for op,w in sequences[0] if op=='load'),record_words_written=';'.join(str(w) for op,w in sequences[0] if op=='store'),raw=str(raw)))
 exits=[dict(selector=int(code),destination=dest,source='malformed class: literal fallback' if code=='1' else 'closing bracket: match/inversion test' if code=='2' else 'more spans: caller saves phase3 and returns pending',raw=str(raw)) for code,dest in re.findall(r'^region_exit,(\d+),([^\n]+)',read('shape-2.log'),re.M)]
 assert [(r['selector'],r['destination']) for r in exits]==[(1,'glob_match_str.bb.17'),(2,'glob_match_str.bb.14'),(3,'pending158')]
 assert all(f'glob_match_str.bb.{n}:' not in outlined_ir for n in range(9,14)) and 'call i64 @glob_class_span(ptr %state)' in outlined_ir
 outputs += [('region.csv',regions),('region-record-accesses.csv',accesses),('region-exits.csv',exits)]
 for name,data in outputs:
  if name=='cases.csv':data=[{'variant':r['quantum'],**{k:v for k,v in r.items() if k!='quantum'}} for r in data]
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(json.dumps(dict(cross_values=len(cross),phis=len(phis),generated_reloads=92-len(cross)-len(phis),original_calls=len(native),comparisons=len(cases),reads=sum(int(c['reads']) for c in cases),pending=sum(int(c['pending']) for c in cases),snapshots=len(blob)//stride,paired_records=paired,errors=0,measurements=measured,boundaries=boundaries)))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Extract name length/hash cuts, namespace reads and reserved hash outputs."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
NS_ADDRESS=128+96;ADDRESS_BASE=0x100000000

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==950 and len(cases)==1900
 assert all(n['errors']=='0' and n['result']==n['original']==n['expected'] for n in native)
 edges=[]
 for line in read('native/oracle.txt').splitlines():
  v=list(map(int,line.split()));id,result,count=v[:3];trace=[v[i:i+3] for i in range(3,len(v),3)];n=native[id];length=int(n['length']);start=int(n['offset']);present=int(n['namespace'])
  assert len(trace)==count and result==int(n['result']);pos=0
  if present:assert trace[0]==[NS_ADDRESS,16,int(n['salt'])];pos=1
  scan=trace[pos:pos+length+1];hashed=trace[pos+length+1:]
  assert len(scan)==length+1 and len(hashed)==length and hashed==scan[:-1]
  assert scan[-1]==[start+length,2,0]
  for i,(off,flags,byte) in enumerate(scan):assert off==start+i and flags==2 and 0<=byte<256 and (byte!=0 if i<length else byte==0)
  assert count==2*length+1+present
  edges.append(dict(id=id,length_edges=length,hash_edges=max(length-1,0),namespace_reads=present,length_reads=length+1,hash_reads=length,reads=count,result=result))
 assert len(edges)==950
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];q=int(c['quantum']);assert q in (1,16)
  assert (c['result'],c['reads'])==(n['result'],n['reads']);assert int(c['pending'])==(e['length_edges']+e['hash_edges'])//q
  assert int(c['calls'])==int(c['pending'])+3 and sum(int(c[f'phase{i}']) for i in (1,2))==int(c['pending'])
  if q==1:assert tuple(int(c[f'phase{i}']) for i in (1,2))==(e['length_edges'],e['hash_edges'])
 assert rows('compiled/verdict.csv')==[{'cases':'1900','errors':'0'}]
 measured=[];boundaries=[]
 for r in rows('compiled/admission.csv'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  shape=read(f'shape-{q}.log');m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',shape);assert m
  slots,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==2 and (remaining,cuts)==((0,2) if q else (2,0))
  selected=[c for c in cases if int(c['quantum'])==q]
  if q:
   assert r['rc']=='0' and "('name_hash_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   assert (slots,size,spills)==(22,176,16);rejection=''
   if q==1:
    for phase,latch,header in re.findall(r'source_edge,(\d+),([^\n,]+),([^\n,]+)',shape):
     key={1:'length_edges',2:'hash_edges'}[int(phase)]
     boundaries.append(dict(phase=phase,latch=latch,header=header,native_taken_backedges=sum(e[key] for e in edges),jit_pending_returns=sum(int(c['phase'+phase]) for c in selected),raw=str(raw)))
  else:
   assert int(r['rc'])<0;m=re.search(r'infinite loop detected at insn \d+|The sequence of \d+ jumps is too complex\.|BPF program is too large\. Processed \d+ insn',log);assert m;rejection=m.group()
  measured.append(dict(quantum=q,load_rc=r['rc'],rejection=rejection,instructions=r['instructions'],jit_bytes=r['jit_bytes'],record_bytes=size,spills=spills,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q!=0),independent_group=int(q==16),cases=len(selected),phase1=sum(int(c['phase1']) for c in selected),phase2=sum(int(c['phase2']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),reads=sum(int(c['reads']) for c in selected),pending=sum(int(c['pending']) for c in selected),errors=0,raw=str(raw)))
 sel=json.loads(read('selection.json'));priority=[dict(function='kernfs_name_hash',wk_archive=sel['wk_archive'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],new_operations=0)]
 attempts=[dict(attempt='preflight',stage='one recursive canonical extraction',native_rc='unrun',compiled_rc='unrun',raw='results/proto-kernfs-name-hash-20261013-preflight'),dict(attempt='01',stage='first build and separate native/JIT KVM pass',native_rc=0,compiled_rc=0,raw=str(raw))]
 outputs=[('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('native.csv',native),('cases.csv',cases),('priority.csv',priority),('attempts.csv',attempts)]
 source=read('shape-1.log').split('PRE_CUT_BEGIN\n',1)[1].split('PRE_CUT_END',1)[0];precut={m[1]:m[2] for m in re.finditer(r'^\s*(%[\w.]+) = (.*)$',source,re.M)};ir=read('1.ll');begin=re.search(r'define[^\n]*@name_hash_step\(',ir).start();body=ir[begin:ir.index('\n}',begin)+2];postcut={m[1]:m[2].split(', !dbg',1)[0] for m in re.finditer(r'^\s*(%[\w.]+) = (.*)$',body,re.M)};slots={m[1]:int(m[2]) for m in re.finditer(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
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
 assert set(stored)==set(range(6,22));definitions={};uses=[];block=''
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
 special=[]
 for n in native:
  if int(n['target'])>=0:
   target=int(n['target']);answer=target+2 if target<2 else min(target,2147483646)
   assert int(n['result'])==answer
   special.append(dict(id=n['id'],kind='reserved output',raw_hash_before_reservation=target,length=n['length'],salt=n['salt'],result=n['result'],expected=answer))
  elif n['alias']=='1':special.append(dict(id=n['id'],kind='name aliases namespace ID',raw_hash_before_reservation='',length=n['length'],salt=n['salt'],result=n['result'],expected=n['expected']))
 assert len(special)==24
 outputs.append(('special-cases.csv',special))
 outputs.append(('selection.csv',[dict(function='strstr',decision='source inspection only; comparison-loop question already measured for strnstr; no compilation or guest repeated',raw='results/proto-string-substring-20261013-preflight'),dict(function='kernfs_name_hash',decision='unmeasured namespace-salted string hash and full-width arithmetic',raw=str(raw))]))
 for name,data in outputs:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(json.dumps(dict(cross_values=len(cross),phis=len(phis),generated_reloads=16-len(cross)-len(phis),original_calls=len(native),comparisons=len(cases),reads=sum(int(c['reads']) for c in cases),pending=sum(int(c['pending']) for c in cases),errors=0,measurements=measured,boundaries=boundaries)))
if __name__=='__main__':main()

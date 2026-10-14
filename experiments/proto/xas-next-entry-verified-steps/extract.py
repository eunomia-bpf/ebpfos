#!/usr/bin/env python3
"""Extract XArray source writes, partial images and the unchanged saved state."""
import argparse,csv,gzip,io,json,re,struct,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent

def elf_sections(blob):
 assert blob[:6]==b'\x7fELF\x02\x01';offset=struct.unpack_from('<Q',blob,40)[0];stride,count,names=struct.unpack_from('<HHH',blob,58);headers=[struct.unpack_from('<IIQQQQIIQQ',blob,offset+i*stride) for i in range(count)];strings=blob[headers[names][4]:headers[names][4]+headers[names][5]]
 return {strings[h[0]:].split(b'\0',1)[0].decode():blob[h[4]:h[4]+h[5]] for h in headers if h[1]!=8}

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();raw=a.raw
 def read(n,folder=raw):return gzip.decompress((folder/(n+'.gz')).read_bytes()).decode()
 def rows(n,folder=raw):return list(csv.DictReader(io.StringIO(read(n,folder))))
 def write(name,data):
  with (a.out/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (a.out/name).stat().st_size<=1000000
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==224 and len(cases)==448
 assert all(n['max']=='18446744073709551615' for n in native)
 assert all(n['errors']==n['original_errors']=='0' and n['result']==n['original']==n['model'] for n in native)
 for c in cases:
  n=native[int(c['id'])];assert c['result']==c['oracle']==n['result'] and c['events']==n['events'];assert all(v=='0' for k,v in c.items() if k.endswith('_errors'));assert int(c['calls'])==int(c['pending'])+3 and int(c['pending'])==sum(int(c[f'phase{i}']) for i in (1,2,3,4))
 assert rows('compiled/verdict.csv')==[dict(cases='448',admitted='2',errors='0')]
 measured=[];boundaries=[]
 for r in rows('compiled/admission.csv'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log');v=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert v;work,limit,maximum,total,peak=map(int,v[-1]);assert limit==1000000
  shape=read(f'shape-{q}.log');m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',shape);assert m;slots,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==4 and (remaining,cuts)==((0,4) if q else (4,0));selected=[c for c in cases if int(c['quantum'])==q]
  if q:
   assert r['rc']=='0' and "('next_entry_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   assert (slots,size,spills)==(75,600,69);rejection=''
   if q==1:
    for phase,(latch,header) in enumerate(re.findall(r'source_edge,([^\n,]+),([^\n,]+)',shape),1):boundaries.append(dict(phase=phase,latch=latch,header=header,pending_returns=sum(int(c[f'phase{phase}']) for c in selected),raw=str(raw)))
  else:
   assert r['rc']=='-22';m=re.search(r'infinite loop detected at insn \d+',log);assert m;rejection=m.group()
  events=sum(int(c['events']) for c in selected);stores=sum(int(native[int(c['id'])]['writes']) for c in selected)
  measured.append(dict(quantum=q,load_rc=r['rc'],rejection=rejection,instructions=r['instructions'],jit_bytes=r['jit_bytes'],record_bytes=size,spills=spills,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q!=0),independent_group=int(q==16),cases=len(selected),events=events,reads=events-stores,writes=stores,pending=sum(int(c['pending']) for c in selected),phase1=sum(int(c['phase1']) for c in selected),phase2=sum(int(c['phase2']) for c in selected),phase3=sum(int(c['phase3']) for c in selected),phase4=sum(int(c['phase4']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,raw=str(raw)))
 fast=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  words=list(map(int,line.split()));identity,result,count=words[:3];events=[words[i:i+3] for i in range(3,3+3*count,3)]
  cursor=0
  def take(offset,flags):
   nonlocal cursor
   event=events[cursor];cursor+=1;assert event[:2]==[offset,flags],(identity,cursor,event,offset,flags);return event[2]
  node=take(88,528);backedges=0;examined=0;fallback='non_node';result_from_fast=0
  if node and not node&3:
   shift=take(node-0x100000000,2);fallback='node_shift'
   if not shift:
    offset=take(82,2);index=take(72,16);fallback='offset_mismatch'
    if offset==(index&63):
     while True:
      if index==0xffffffffffffffff or offset==63:fallback='slot_or_index_boundary';break
      value=take(node-0x100000000+40+(offset+1)*8,528);examined+=1
      if value&3==2:fallback='internal_entry';break
      offset+=1;index+=1
      assert take(82,258)==offset and take(72,272)==index
      if value:result_from_fast=value;fallback='none';assert cursor==count and value==result;break
      backedges+=1
  selected=next(c for c in cases if c['quantum']=='1' and c['id']==str(identity));assert int(selected['phase1'])==backedges
  fast.append(dict(id=identity,height=n['height'],mode=n['mode'],start=n['start'],pattern=n['pattern'],maximum=n['max'],fast_examined_slots=examined,fast_backedges=backedges,prefix_events=cursor,fallback=fallback,fast_result=result_from_fast,raw=str(raw)))
 write('fast-path.csv',fast)
 writes={72:0,82:0,88:0}
 for line in read('native/oracle.txt').splitlines():
  values=list(map(int,line.split()));id,result,count=values[:3];assert len(values)==3+count*3+65536 and result==int(native[id]['result']);trace=values[3:3+count*3];stores=0
  for off,kind,value in zip(trace[0::3],trace[1::3],trace[2::3]):
   if kind&256:assert (off,kind) in [(72,272),(82,258),(88,784)];writes[off]+=1;stores+=1
  assert stores==int(native[id]['writes'])
 write('writes.csv',[dict(field={72:'xa_index',82:'xa_offset',88:'xa_node'}[off],cursor_offset=off-64,width=1 if off==82 else 8,native_stores=n,compiled_stores=2*n) for off,n in writes.items()])
 source=read('shape-1.log').split('PRE_CUT_BEGIN\n',1)[1].split('PRE_CUT_END',1)[0];precut={m[1]:m[2] for m in re.finditer(r'^\s*(%[\w.]+) = (.*)$',source,re.M)};ir=read('1.ll');begin=re.search(r'define[^\n]*@next_entry_step\(',ir).start();body=ir[begin:ir.index('\n}',begin)+2];postcut={m[1]:m[2].split(', !dbg',1)[0] for m in re.finditer(r'^\s*(%[\w.]+) = (.*)$',body,re.M)};slots={m[1]:int(m[2]) for m in re.finditer(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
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
 assert set(stored)==set(range(6,75));definitions={};uses=[];block=''
 for line in source.splitlines():
  label=re.match(r'^([\w.]+):',line)
  if label:block=label[1]
  d=re.match(r'^\s*(%[\w.]+) = (.*)$',line);statement=d[2] if d else line
  if d:definitions[d[1]]=(block,statement)
  if line.startswith(' '):uses.append((block,statement))
 phis=[v for v,(_,s) in definitions.items() if s.startswith('phi ')];cross=[v for v,(home,s) in definitions.items() if not s.startswith(('phi ','alloca ')) and any(v in re.findall(r'%[\w.]+',u) and (home!=b or u.startswith('phi ')) for b,u in uses)];original={6+i:v for i,v in enumerate(cross+phis)};saved=[]
 for cell,first in sorted(stored.items()):
  value=original.get(cell,first);statement=precut.get(value,postcut.get(value,'constant or generated reload'));operands=re.findall(r'%state\.slot\w*',statement);kind='cross-block value' if cell<6+len(cross) else 'PHI' if cell<6+len(cross)+len(phis) else 'generated PHI reload';saved.append(dict(cell=cell,storage_bits=64,kind=kind,source_value=value,source_statement=statement,first_written_value=first,referenced_cell=slots[operands[0]] if kind=='generated PHI reload' and operands else ''))
 write('saved-values.csv',saved);write('source-values.csv',[dict(value=v,instruction=s) for v,s in precut.items()])
 sel=json.loads(read('selection.json'));write('priority.csv',[dict(function='xas_next_entry',wk_archive=sel['wk_archive'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],new_operations=0)])
 write('measurements.csv',measured);write('boundaries.csv',boundaries);write('native.csv',native);write('cases.csv',cases)
 print(json.dumps(dict(original_calls=224,comparisons=448,accesses=sum(int(c['events']) for c in cases),writes=sum(int(native[int(c['id'])]['writes']) for c in cases),pending=sum(int(c['pending']) for c in cases),errors=0,cross_values=len(cross),phis=len(phis),generated_reloads=69-len(cross)-len(phis),measurements=measured,boundaries=boundaries)))
if __name__=='__main__':main()

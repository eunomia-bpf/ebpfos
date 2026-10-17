#!/usr/bin/env python3
"""Audit native/BPF tree effects and describe the retained finite callback."""
import argparse,csv,gzip,io,json,re,struct,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000;SENTINEL=0xa55a1234deadcafe;MASK=(1<<64)-1;INPUT_BYTES=4352*4

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes())
 def text(name):return read(name).decode()
 def table(name):return list(csv.DictReader(io.StringIO(text(name))))
 def binary(name):return io.BytesIO(gzip.decompress(read(name+'.gz')))
 def words(stream,n):
  b=stream.read(n*8);assert len(b)==n*8;return list(struct.unpack('<'+'Q'*n,b))
 def value(buf,off,width=8):return int.from_bytes(buf[off:off+width],'little')
 def index(ptr,n):
  if not ptr:return -1
  off=ptr-BASE-1024-16;assert off>=0 and off%256==0 and off//256<n;return off//256
 def signed_sub(a,b):
  x=(a-b)&MASK;return x-(1<<64) if x>>63 else x
 def audit_tree(initial,final,n,target):
  visited=set();order=[]
  def walk(node,parent):
   if node<0:return 1,None,None,None
   assert node not in visited and node!=target;visited.add(node);off=1024+256*node;packed=value(final,off+16)
   assert index(packed&~3,n)==parent;left=index(value(final,off+32),n);right=index(value(final,off+24),n);black=bool(packed&1)
   if not black:
    assert all(child<0 or value(final,1024+256*child+16)&1 for child in (left,right))
   l=walk(left,node);order.append(node);r=walk(right,node);assert l[0]==r[0]
   best=value(initial,off+120);lo=hi=value(initial,off+144)
   for child in (l,r):
    if child[1] is not None:
     if signed_sub(child[1],best)<0:best=child[1]
     lo=min(lo,child[2]);hi=max(hi,child[3])
   assert value(final,off+48)==best and value(final,off+56)==lo and value(final,off+64)==hi
   return l[0]+black,best,lo,hi
  root=index(value(final,64),n)
  if root>=0:assert value(final,1024+root*256+16)&1
  walk(root,-1);wanted=[i for i in range(n) if i!=target];assert order==wanted
  assert value(final,72)==(BASE+1024+256*wanted[0]+16 if wanted else 0)
  off=1024+256*target;shift=value(initial,56,4);weight=value(initial,off);weight=max(2,weight>>shift) if shift else weight
  assert value(final,32)==(value(initial,32)-weight*((value(initial,off+120)-value(initial,48))&MASK))&MASK
  assert value(final,40)==value(initial,40)-weight
 assert all(text(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==867 and len(cases)==1734
 inputs=binary('native/inputs.bin');oracle_text=gzip.decompress(read('native/oracle.txt.gz')).decode();sources=[]
 for line,n in zip(oracle_text.splitlines(),native,strict=True):
  identity=words(inputs,1)[0];initial=inputs.read(INPUT_BYTES);assert len(initial)==INPUT_BYTES and identity==int(n['id'])==len(sources)
  data=list(map(int,line.split()));i,count=data[:2];assert i==identity and count==int(n['events']) and len(data)==2+count*3+4352
  trace=[data[i:i+3] for i in range(2,2+count*3,3)];final=struct.pack('<'+'I'*4352,*data[2+count*3:]);state=bytearray(initial)
  n_nodes=int(n['nodes']);target=int(n['target']);writes=0;writable=set()
  for off in (32,40,64,72):writable.update(range(off,off+8))
  for node in range(n_nodes):
   for field in (16,24,32,48,56,64):writable.update(range(1024+node*256+field,1024+node*256+field+8))
  for off,flags,v in trace:
   width=(flags&255)>>1;assert width in (4,8) and off<=INPUT_BYTES-8 and off%4==0 and flags>>9 in (0,1,2)
   if flags&256:
    assert set(range(off,off+width))<=writable;state[off:off+width]=v.to_bytes(width,'little');writes+=1
   else:assert value(state,off,width)==v,(identity,off,flags,value(state,off,width),v)
  assert bytes(state)==final and writes==int(n['writes'])
  audit_tree(initial,final,n_nodes,target)
  assert all(n[k]=='0' for k in ('model_errors','trace_errors','access_errors','errors'))
  sources.append(dict(initial=initial,final=final,trace=trace,writes=writes))
 assert not inputs.read(1)
 measurements=[];counts={};headers={};boundaries=[];saved=[];definitions=[];calls=[];helper_values=[]
 for admission in table('compiled/admission.csv'):
  q=int(admission['quantum']);log=text(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert admission['rc']=='0' and all("('"+name+"') is safe for any args" in log for name in ('fair_dequeue_step','probe_read','probe_write'))
   if q==2:assert "('rotation_complete') is safe for any args" in log
   rejection=''
  else:
   assert int(admission['rc'])<0;rejection=next(l.strip() for l in log.splitlines() if 'infinite loop' in l or 'too complex' in l)
  shape=text(f'shape-{q}.log');lines=shape.splitlines();j=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[j+1].split(','))
  assert (slots,size,loops,remaining,cuts,spills)==((6,48,6,6,0,0) if q==0 else (294,2352,6,0,6,288) if q==1 else (168,1344,6,0,6,162))
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(867 if q else 0)
  counts[q]=slots;measurements.append(dict(variant=q,load_rc=admission['rc'],processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,record_bytes=size,spills=spills,cuts=cuts,
   bpf_slots=admission['instructions'],jit_bytes=admission['jit_bytes'],map_bytes=admission['map_bytes'],comparisons=len(selected),events=sum(int(c['events']) for c in selected),writes=sum(sources[int(c['id'])]['writes'] for c in selected),
   pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
  if not q:continue
  headers[q]={int(parts[1]):parts[2] for l in lines if l.startswith('phase,') for parts in [l.split(',')]}
  ir=text(f'{q}.ll');start=ir.index('@fair_dequeue_step(');start=ir.rfind('define ',0,start);body=ir[start:ir.index('\n}',start)]
  fields={n:int(i) for n,i in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
  defs={n:expr.split(', !dbg')[0] for n,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
  def origin(v):
   if not v.startswith('%'):return v
   expr=defs[v];cast=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
   if cast:return origin(cast[1])
   reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
   return 'reload word '+str(fields[reload[1]]) if reload else v
  stores={i:set() for i in range(slots)}
  for v,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(v))
  saved.extend(dict(variant=q,word=i,byte_offset=8*i,stored_values='; '.join(sorted(stores[i])),raw=str(raw)) for i in range(slots))
  blocks=dict(re.findall(r'^([\w.]+):[^\n]*\n(.*?)(?=^[\w.]+:|\Z)',body,re.M|re.S))
  for l in lines:
   if not l.startswith('source_edge,'):continue
   _,latch,header=l.split(',');phase=next(k for k,v in headers[q].items() if v==header)
   boundaries.append(dict(variant=q,phase=phase,latch=latch,header=header,latch_stores='; '.join(f'{fields[f]} <- {origin(v)}' for v,f in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',blocks[latch])),
    header_loaded_words='; '.join(str(fields[f]) for f in re.findall(r'load i64, ptr (%state\.slot\w*)',blocks[header])),pending=sum(int(c[f'phase{phase}']) for c in selected),raw=str(raw)))
  pre=shape.split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0]
  definitions.extend(dict(variant=q,value=n,instruction=expr,raw=str(raw)) for n,expr in re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
  if q==2:
   block=''
   for line in pre.splitlines():
    label=re.match(r'^([\w.]+):',line)
    if label:block=label[1]
    call=re.search(r'call void @rotation_complete\(i64 ([%\w.]+), i64 ([%\w.]+)\)',line)
    if call:calls.append(dict(caller_block=block,callee='rotation_complete',old_node_value=call[1],new_node_value=call[2],result='void',callee_resume_state_bytes=0,raw=str(raw)))
   assert len(calls)==6
   hstart=ir.index('@rotation_complete(');hstart=ir.rfind('define ',0,hstart);helper=ir[hstart:ir.index('\n}',hstart)]
   helper_values.extend(dict(value=n,instruction=expr.split(', !dbg')[0],raw=str(raw)) for n,expr in re.findall(r'^  (%[\w.]+) = (.*)$',helper,re.M))

 assert headers[1]==headers[2] and set(headers[2])==set(range(1,7))
 assert 'outlined_rotation,source_blocks,19,call_sites,6,parameters,i64_old;i64_new,result,void,source_loops,0' in text('shape-2.log')
 actual=binary('compiled/actual.bin');case_map={};phase_counts={};total_events=0
 for c in cases:
  q,identity,n=words(actual,3);trace=[words(actual,3) for _ in range(n)];final=actual.read(INPUT_BYTES);frame=words(actual,512);s=sources[identity]
  assert q==int(c['quantum']) and identity==int(c['id']) and n==int(c['events']) and q in (1,2)
  assert trace==s['trace'] and final==s['final'];assert frame[:6]==[BASE,BASE+1024+256*int(native[identity]['target']),0,0,7,0] and frame[counts[q]:]==[0]*(512-counts[q])
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  assert int(c['calls'])==int(c['pending'])+3 and int(c['pending'])==sum(int(c[f'phase{i}']) for i in range(1,7)) and c['phase7']==c['phase8']=='0'
  case_map[q,identity]=c;phase_counts[q,identity]=[int(c[f'phase{i}']) for i in range(1,7)];total_events+=n
 assert not actual.read(1)
 for identity in range(len(native)):assert phase_counts[1,identity]==phase_counts[2,identity]
 pending=binary('compiled/pending.bin');seen={key:0 for key in case_map};replays={key:bytearray(sources[key[1]]['initial']) for key in case_map};positions={key:0 for key in case_map};audit_rows=[]
 while True:
  first=pending.read(8)
  if not first:break
  q=struct.unpack('<Q',first)[0];identity,ordinal,phase,n=words(pending,4);frame=words(pending,512);image=pending.read(INPUT_BYTES);control=words(pending,4);key=(q,identity);trace=sources[identity]['trace'];seen[key]+=1
  assert ordinal==seen[key] and 1<=phase<=6 and control==[0,n,0,0] and positions[key]<=n<=len(trace)
  state=replays[key]
  for off,flags,v in trace[positions[key]:n]:
   if flags&256:width=(flags&255)>>1;state[off:off+width]=v.to_bytes(width,'little')
  positions[key]=n;assert bytes(state)==image
  assert frame[:6]==[BASE,BASE+1024+256*int(native[identity]['target']),0,0,phase,SENTINEL]
  assert frame[counts[q]:]==[0]*(512-counts[q])
 for key,c in case_map.items():assert seen[key]==int(c['pending'])
 assert table('compiled/verdict.csv')==[dict(cases='1734',admitted='2',errors='0')]
 for q in (1,2):audit_rows.append(dict(variant=q,cases=867,final_images=867,pending_images=sum(v for (variant,_),v in seen.items() if variant==q),image_bytes=INPUT_BYTES,common_record_words=6,unused_tail_first_word=counts[q],backing_words=512,control_words=4,full_compiler_spill_model=0,errors=0,raw=str(raw)))
 selection=json.loads(text('selection.json'));priority=[dict(function='__dequeue_entity',wk_run=selection['wk_run'],paths=selection['row']['paths_blocked'],cause=selection['row']['cause'],original_admission_gain=0,new_operations=0)]
 scoped_path=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())/'docs/history/wk-runs/wk-busybox-open-scope-20261014T181433Z-result/functions.csv'
 scoped=next(r for r in csv.DictReader(scoped_path.open()) if r['function']=='__dequeue_entity');assert scoped['cause'].startswith('loop_bound:') and scoped['own_body_admitted']=='False'
 priority.append(dict(function='__dequeue_entity',wk_run='wk-busybox-open-scope-20261014T181433Z',paths='not counted in per-function row',cause=scoped['cause'],original_admission_gain=0,new_operations=0))
 def sections(data):
  assert data[:6]==b'\x7fELF\x02\x01';off=struct.unpack_from('<Q',data,40)[0];size,count,names=struct.unpack_from('<HHH',data,58);hs=[struct.unpack_from('<IIQQQQIIQQ',data,off+i*size) for i in range(count)];h=hs[names];ss=data[h[4]:h[4]+h[5]]
  return {ss[h[0]:].split(b'\0')[0].decode():data[h[4]:h[4]+h[5]] for h in hs if h[1]!=8}
 controls=[];before=raw.parent/'proto-fair-rotation-20261014-01'
 for name in ('0','1','2','native','traced'):
  old=sections(gzip.decompress((before/(name+'.o.gz')).read_bytes()));new=sections(read(name+'.o'))
  for section in ['.text']+(['syscall'] if name in ('0','1','2') else []):
   assert old[section]==new[section];controls.append(dict(object=name,section=section,bytes=len(old[section]),equal=1,sha256=hashlib.sha256(old[section]).hexdigest(),before_raw=str(before),after_raw=str(raw)))

 attempts=[dict(attempt='preflight',native_calls=0,compiled_comparisons=0,outcome='fresh selected source closure;all objects emit;no KVM;unrelated source debug units retained',raw=str(raw.parent/'proto-fair-rotation-20261014-preflight')),
  dict(attempt='01',native_calls=867,compiled_comparisons=0,outcome='native passes;module-wide debug stripping removes reader BTF function info;libbpf ENOENT before verification;no compiled execution',raw=str(raw.parent/'proto-fair-rotation-20261014-01')),
  dict(attempt='02',native_calls=867,compiled_comparisons=1734,outcome='preserve fixture compile unit/helper metadata while dropping unrelated source units;complete separate KVM pair',raw=str(raw))]
 for name,data in [('code-control.csv',controls),('calls.csv',calls),('helper-values.csv',helper_values),('measurements.csv',measurements),('boundaries.csv',boundaries),('saved-state.csv',saved),('source-values.csv',definitions),('native.csv',native),('cases.csv',cases),('pending-audit.csv',audit_rows),('priority.csv',priority),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'867 original calls; 1734 compiled comparisons; {total_events} exact accesses; {sum(seen.values())} complete pending images; zero errors')
 print('Phase counts',[sum(int(c[f'phase{i}']) for c in cases if c['quantum']=='2') for i in range(1,7)])
if __name__=='__main__':main()

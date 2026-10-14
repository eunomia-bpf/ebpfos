#!/usr/bin/env python3
"""Audit pure setup rematerialization against native histories and all saved words."""
import argparse,csv,gzip,io,json,re,struct
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def payload(name):
  p=raw/(name+'.gz')
  return gzip.decompress(p.read_bytes()) if p.exists() else gzip.decompress(gzip.decompress((raw/(name+'.gz.gz')).read_bytes()))
 def read(name):return payload(name).decode()
 def write(name,data):
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==1594 and len(cases)==3188
 histories=[];traces=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['expected']==n['final_original'] and n['errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(n['id']) and result==int(n['result']) and count==int(n['reads'])
  trace=[words[i:i+3] for i in range(3,3+count*3,3)];assert len(trace)==count
  assert len(words)==3+3*count+16384+12
  traces.append(trace)
  pid=int(n['pid']);cursor=0;odd_reads=inner_edges=outer_edges=attempts=missing_upper=missing_lower=bit_reads=0;expected=0;roots=[];lowers=[]
  def take(off,flags):
   nonlocal cursor
   event=trace[cursor];cursor+=1;assert event[:2]==[off,flags],(identity,cursor,event,off,flags);return event[2]
  if int(n['null_list']) or pid>=1<<30:assert count==0 and result==0
  else:
   while True:
    attempts+=1;seq=take(64,8);odd=0
    while seq&1:odd+=1;seq=take(64,8)
    odd_reads+=odd;inner_edges+=max(odd-1,0)
    upper=take(64+40+8*(pid>>22),528);roots.append(upper)
    expected=0
    if not upper:missing_upper+=1
    else:
     lower=take(upper-BASE+8*((pid>>14)&255),528);lowers.append(lower)
     if not lower:missing_lower+=1
     else:
      word=take(lower-BASE+8*((pid&16383)//64),16);expected=(word>>(pid&63))&1;bit_reads+=1
    validation=take(64,8)
    if validation==seq:break
    outer_edges+=1
   assert attempts==int(n['retries'])+1 and outer_edges==int(n['retries'])
   assert odd_reads==attempts*int(n['odd'])
  assert cursor==count and result==expected
  histories.append(dict(id=identity,pid=pid,kind=n['kind'],null_list=n['null_list'],attempts=attempts,odd_reads=odd_reads,inner_backedges=inner_edges,outer_backedges=outer_edges,missing_upper=missing_upper,missing_lower=missing_lower,bit_reads=bit_reads,root_changed=int(len(set(roots))>1),lower_changed=int(len(set(lowers))>1),result=result,changed_result=n['changed_result'],reads=count,raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];h=histories[int(c['id'])]
  assert c['result']==c['oracle']==n['result'] and c['reads']==n['reads']
  assert int(c['calls'])==int(c['pending'])+3 and int(c['phase1'])+int(c['phase2'])==int(c['pending'])
  if int(c['variant']) in (1,2):assert int(c['phase1'])==h['outer_backedges'] and int(c['phase2'])==h['inner_backedges']
 assert table('compiled/verdict.csv')==[{'cases':'3188','errors':'0'}]
 # Model the actual source predecessor stores from native read histories.
 # This is a fixed source algorithm/state model, not an LLVM interpreter.
 def states(identity):
  n=native[identity];pid=int(n['pid']);null=int(n['null_list']);kind=int(n['kind']);initial=int(n['initial_sequence']);cursor=0
  frame=[0]*128;frame[:8]=[0 if null else BASE+64,pid,0,0,0,0xa55a1234deadcafe,0 if null else BASE+64,pid]
  ctrl=[0]*16;ctrl[0]=kind;ctrl[1]=int(n['odd']);ctrl[2]=int(n['retries']);ctrl[7]=BASE;ctrl[8]=initial;ctrl[11]=pid
  def take(off,flags):
   nonlocal cursor
   if off==64 and flags==8:
    if ctrl[5]:ctrl[5]=0;seq=(initial+2*(ctrl[3]-1)+(2 if ctrl[3]<=ctrl[2] else 0))&0xffffffff
    else:
     if not ctrl[4]:ctrl[3]+=1
     ctrl[4]+=1;seq=(initial+2*(ctrl[3]-1))&0xffffffff
     if ctrl[4]<=ctrl[1]:seq|=1
   else:seq=None
   if off==64+40+8*(pid>>22) and flags==528:ctrl[4]=0;ctrl[5]=1
   assert cursor<len(traces[identity]);event=traces[identity][cursor];cursor+=1;assert event[:2]==[off,flags]
   if seq is not None:assert event[2]==seq
   ctrl[10]=cursor;return event[2]
  if null or pid>=1<<30:
   frame[4]=3;frame[5]=0;yield frame.copy(),ctrl.copy(),1;return
  frame[8:11]=[BASE+64+40+8*(pid>>22),(pid>>14)&255,pid&16383]
  phase=0
  while True:
   if phase!=2:
    seq=take(64,8);frame[11]=frame[16]=seq
   else:seq=1
   if seq&1:
    seq=take(64,8);frame[12]=frame[16]=seq
    if seq&1:
     phase=frame[4]=2;yield frame.copy(),ctrl.copy(),0;continue
   frame[19]=frame[16]
   upper=take(frame[8]-BASE,528);frame[13]=upper;frame[17]=0
   if upper:
    lower=take(upper-BASE+8*frame[9],528);frame[14]=lower;frame[17]=0
    if lower:
     value=take(lower-BASE+8*((pid&16383)//64),16);frame[15]=(value>>(pid&63))&1;frame[17]=frame[15]
   validation=take(64,8);frame[18]=frame[17]
   if validation==frame[19]:
    frame[4]=3;frame[5]=frame[18];assert cursor==len(traces[identity]);yield frame.copy(),ctrl.copy(),1;return
   phase=frame[4]=1;yield frame.copy(),ctrl.copy(),0
 blob=payload('compiled/records.bin');stride=148*8;assert len(blob)%stride==0
 seen=Counter();pending=Counter();completed=Counter();models={};pairs={};paired=0
 for offset in range(0,len(blob),stride):
  values=struct.unpack_from('<148Q',blob,offset);variant,identity,call,status=values[:4];frame=list(values[4:132]);ctrl=list(values[132:]);key=(variant,identity)
  assert variant in (1,2) and identity<1594;seen[key]+=1;assert call==seen[key] and status in (0,1)
  if key not in models:models[key]=states(identity)
  wanted,wanted_ctrl,wanted_status=next(models[key]);assert status==wanted_status and ctrl==wanted_ctrl,(key,call,'controls')
  if variant==2:wanted=wanted[:8]+wanted[11:20]+[0]*111
  assert frame==wanted,(key,call,[(i,x,y) for i,(x,y) in enumerate(zip(frame,wanted)) if x!=y])
  if status==0:pending[key]+=1
  else:
   completed[key]+=1
   try:next(models[key]);raise AssertionError('Unexpected model continuation')
   except StopIteration:pass
   del models[key]
  common=frame[:8]+frame[11:20] if variant==1 else frame[:17]
  packed=struct.pack('<33Q',*common,*ctrl);pair=(identity,call)
  if variant==1:pairs[pair]=(status,packed)
  else:assert pairs.pop(pair)==(status,packed);paired+=1
 assert not pairs and not models
 audit=[]
 for c in cases:
  variant,identity=int(c['variant']),int(c['id']);key=variant,identity
  assert pending[key]==int(c['pending']) and completed[key]==1 and seen[key]==pending[key]+1
  audit.append(dict(variant=variant,id=identity,pending=pending[key],completed=completed[key],modeled_backing_words=128,modeled_control_words=16,active_words=20 if variant==1 else 17,errors=0,raw=str(raw)))
 rows=[];stacks=[];accesses=[];stores=[];saved=[];boundaries=[]
 for x in table('compiled/admission.csv'):
  q=int(x['variant']);log=read(f'compiled/{q}-verifier.log')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and all("('"+name+"') is safe for any args" in log for name in ('pid_lookup_step','probe_read'));rejection=''
  else:assert int(x['rc'])<0;rejection=next(l.strip() for l in log.splitlines() if 'infinite loop detected' in l or 'too complex' in l or 'too large' in l)
  shape=read(f'shape-{q}.log');lines=shape.splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','))
  assert (slots,record,loops,remaining,cuts,spills)=={0:(6,48,2,2,0,0),1:(20,160,2,0,2,14),2:(17,136,2,0,2,11)}[q]
  if q:assert 'phase,1,trace_pid_list_is_set.bb.2' in lines and 'phase,2,trace_pid_list_is_set.bb.3' in lines
  sizes=[(name,int(size,16)) for name,size in re.findall(r'Functions: \[([^\]]+)\]\n    Size: 0x([0-9A-Fa-f]+)',read(f'stack-{q}.log'))];assert sizes
  stacks.extend(dict(variant=q,function=name,backend_stack_bytes=size,raw=str(raw)) for name,size in sizes)
  selected=[c for c in cases if int(c['variant'])==q]
  rows.append(dict(variant=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,saved_source_cells=spills,cuts=cuts,remaining_loops=remaining,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,backend_stack_bytes=sum(size for _,size in sizes),independently_verified_step=int(q>0),cases=len(selected),reads=sum(int(c['reads']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
  if not q:continue
  body=re.search(r'^define[^\n]*@pid_lookup_step\(.*?^}',read(f'{q}.ll'),re.M|re.S).group();fields={v:int(i) for v,i in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
  blocks=dict(re.findall(r'^([\w.]+):[^\n]*\n(.*?)(?=^[\w.]+:|\Z)',body,re.M|re.S));allstores=[]
  for block,bb in blocks.items():
   for value,field in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',bb):
    word=fields[field];stores.append(dict(variant=q,block=block,word=word,value=value,raw=str(raw)));allstores.append(word)
  accesses.append(dict(variant=q,record_load_sites=len(re.findall(r'load i64, ptr ',body)),record_store_sites=len(allstores),reader_call_sites=len(re.findall(r'call i64 @probe_read',body)),source_inline_asm_sites=len(re.findall(r'call void asm sideeffect',body)),raw=str(raw)))
  for latch,header,phase,condition in [('trace_pid_list_is_set.bb.7','trace_pid_list_is_set.bb.2',1,'validation counter differs'),('trace_pid_list_is_set.bb.3','trace_pid_list_is_set.bb.3',2,'repeated counter remains odd')]:
   boundaries.append(dict(variant=q,phase=phase,latch=latch,header=header,condition=condition,predecessor_stored_words=';'.join(str(fields[field]) for _,field in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',blocks[latch])),header_loaded_words=';'.join(str(fields[field]) for field in re.findall(r'load i64, ptr (%state\.slot\w*)',blocks[header])),source_edges=sum(h['outer_backedges' if phase==1 else 'inner_backedges'] for h in histories),raw=str(raw)))
  if q==1:assert any(s['block']=='trace_pid_list_is_set.bb.1' and s['word'] in (8,9,10) for s in stores)
  else:assert not any(op in blocks['trace_pid_list_is_set.bb.1'] for op in ('load ','store ','call '))
 remat=[];shape=read('shape-2.log');assert 'rematerialization,setup,trace_pid_list_is_set.bb.1,original_instructions,8,cloned_instructions,8,consumer_blocks,3,source_reads_added,0' in shape
 source_defs=dict(re.findall(r'^  %([\w.]+) = (.*)$',read('shape-1.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0],re.M))
 for original,setup,consumer,copy in re.findall(r'^rematerialized,([^,]+),([^,]+),([^,]+),([^\n]+)$',shape,re.M):remat.append(dict(original_value=original,original_block=setup,source_expression=source_defs[original],new_block=consumer,new_value=copy,raw=str(raw)))
 assert len(remat)==8 and {r['new_block'] for r in remat}=={'trace_pid_list_is_set.bb.4','trace_pid_list_is_set.bb.5','trace_pid_list_is_set.bb.6'}
 labels=['original list pointer','original PID bits','unused','unused','phase','result','captured list pointer','captured u32 PID','upper-slot address','second-level index','low-bit index','initial sequence','repeated sequence','upper chunk','lower chunk','bit result','even-sequence PHI','tentative Boolean PHI','return Boolean PHI','even-sequence cross-block reload']
 for word,label in enumerate(labels):saved.append(dict(original_word=word,rematerialized_word='' if word in (8,9,10) else word if word<8 else word-3,byte_offset_original=word*8,source_value=label,removed=int(word in (8,9,10)),raw=str(raw)))
 odd=table('compiled/permanent-odd.csv');assert len(odd)==2
 for x in odd:assert x['errors']=='0' and x['entries']=='64' and x['status']=='0' and x['phase']=='2' and x['result_untouched']=='1' and int(x['reads'])==65
 selection=json.loads(read('selection.json'));priority=[dict(function='trace_pid_list_is_set',wk_run=selection['wk_run'],busybox_paths=selection['row']['paths_blocked'],cause=selection['row']['cause'],original_admission_gain=0,new_operations=0)]
 # Inspect executable sections, excluding changed debug/BTF metadata.
 def sections(data):
  offset=struct.unpack_from('<Q',data,40)[0];size,count,names=struct.unpack_from('<HHH',data,58);hs=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*size) for i in range(count)];h=hs[names];strings=data[h[4]:h[4]+h[5]]
  return {strings[h[0]:].split(b'\0')[0].decode():data[h[4]:h[4]+h[5]] for h in hs if h[1]!=8}
 controls=[];befores=[raw.parent/'proto-pid-rematerialize-20261014-preflight',raw.parent/'proto-pid-rematerialize-20261014-preflight-02',raw.parent/'proto-pid-rematerialize-20261014-preflight-03']
 for before in befores:
  for name in ('0','1','2','native','traced'):
   prior=sections(gzip.decompress((before/(name+'.o.gz')).read_bytes()));current=sections(payload(name+'.o'))
   for section in ['.text']+(['syscall'] if name.isdigit() else []):
    assert prior[section]==current[section],(before,name,section);controls.append(dict(object=name,section=section,bytes=len(current[section]),equal=1,before_raw=str(before),after_raw=str(raw)))
 attempts=[dict(attempt='preflight',raw=str(befores[0]),outcome='First source extraction, pure setup rebuilding and all emission pass; no KVM'),dict(attempt='preflight-02',raw=str(befores[1]),outcome='Use fixed insertion anchors instead of generated-name ordering; executable sections unchanged; no KVM'),dict(attempt='01',raw=str(raw),outcome='Separate native/BPF KVM passes; same cuts/source effects with three fewer saved cells'),dict(attempt='preflight-03',raw=str(befores[2]),outcome='Narrow selector to deterministic integer operations/casts and GEP; all actual setup operations qualify; emitted sections match KVM inputs')]
 for name,data in [('measurements.csv',rows),('stack.csv',stacks),('record-accesses.csv',accesses),('record-stores.csv',stores),('saved-state.csv',saved),('boundaries.csv',boundaries),('rematerialized.csv',remat),('native-histories.csv',histories),('cases.csv',cases),('native.csv',native),('record-audit.csv',audit),('permanent-odd.csv',odd),('priority.csv',priority),('code-control.csv',controls),('attempts.csv',attempts)]:write(name,data)
 print(json.dumps(dict(native_histories=len(native),stable_original_calls=2*len(native),compiled_comparisons=len(cases),reads=sum(int(c['reads']) for c in cases),pending_records=sum(pending.values()),completed_records=sum(completed.values()),paired_records=paired,errors=0,measurements=rows),indent=2))
if __name__=='__main__':main()

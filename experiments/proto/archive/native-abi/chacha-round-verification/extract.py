#!/usr/bin/env python3
"""Report actual proof work, source writes and the repaired global boundary."""
import argparse,csv,gzip,io,json,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
FORMS=['uncut','outlined','step','group','outlined-group']
def executable(data):
 shoff=struct.unpack_from('<Q',data,40)[0];entry,n,strings=struct.unpack_from('<HHH',data,58);headers=[struct.unpack_from('<IIQQQQIIQQ',data,shoff+i*entry) for i in range(n)];h=headers[strings];names=data[h[4]:h[4]+h[5]]
 return {names[h[0]:].split(b'\0',1)[0].decode():data[h[4]:h[4]+h[5]] for h in headers if h[2]&4}
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--initial',type=Path,default=Path('results/proto-chacha-rounds-20261013'));a=p.parse_args();raw=a.raw;initial=a.initial
 def read(name,base=raw):return gzip.decompress((base/(name+'.gz')).read_bytes()).decode()
 def table(name,base=raw):return list(csv.DictReader(io.StringIO(read(name,base))))
 assert all(read(mode+'/control.rc',base).strip()=='0' for base in (initial,raw) for mode in ('native','compiled'))
 for name in ['native/cases.csv','native/oracle.txt','compiled/cases.csv','compiled/admission.csv','compiled/verdict.csv']:assert read(name,initial)==read(name)
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==608 and len(cases)==1824
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('model_errors','outlined_errors','trace_errors','access_errors','errors'))
  words=list(map(int,line.split()));identity,count=words[:2];assert identity==int(n['id']) and count==int(n['events']) and len(words)==2+count*3+64
  trace=[words[i:i+3] for i in range(2,2+count*3,3)];positive=int(n['rounds'])>0;assert count==(32 if positive else 0) and int(n['writes'])==(16 if positive else 0)
  if positive:
   assert all(64<=off<=124 and off%4==0 and flags==8 and value<=0xffffffff for off,flags,value in trace[:16])
   assert all(64<=off<=124 and off%4==0 and flags==264 and value<=0xffffffff for off,flags,value in trace[16:])
   assert len({off for off,_,_ in trace[:16]})==len({off for off,_,_ in trace[16:]})==16
  pairs=(int(n['rounds'])+1)//2 if positive else 0;assert pairs==int(n['pairs'])
  edges.append(dict(id=n['id'],rounds=n['rounds'],double_rounds=pairs,expected_taken_backedges=max(0,pairs-1),count_basis='source i32 increment by two; finite tested counts',events=count,writes=n['writes'],raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];assert c['events']==n['events'] and int(c['calls'])==int(c['pending'])+3 and c['pending']==c['phase1']
  assert int(c['pending'])==e['expected_taken_backedges']//int(c['quantum'])
 assert table('compiled/verdict.csv')==[{'cases':'1824','admitted':'3','errors':'0'}]
 def stats(form,base):
  log=read(f'compiled/{form}-verifier.log',base);work,limit,maximum,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  return log,work,maximum,total,peak
 measurements=[];boundaries=[];symbols=[];code=[];metadata=[]
 for x in table('compiled/admission.csv'):
  form=x['form'];q=int(x['quantum']);outlined=int(x['outlined']);log,work,maximum,total,peak=stats(form,raw);oldlog,oldwork,_,_,_=stats(form,initial)
  if q:
   assert x['rc']=='0' and "('chacha_step') is safe for any args" in log and "('chacha_step') is safe for any args" not in oldlog
   if q==16:assert "('parser_group_16') is safe for any args" in log
   if outlined:
    for bits in [7,8,12,16]:assert f"('rotate32_{bits}') is safe for any args" in log
   rejection=''
  else:assert x['rc']=='-7' and work==1000001;rejection=next(line.strip() for line in log.splitlines() if 'BPF program is too large' in line)
  lines=read(f'shape-{form}.log').splitlines();assert f'outlined_rotations,{32 if outlined else 0}' in lines and 'source_reads,16' in lines and 'source_writes,16' in lines
  k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0))
  if q:assert (slots,record,spills)==(89,712,83) and 'phase,1,source.bb.2' in lines
  parsed={}
  for base,label in [(initial,'inherited_hidden'),(raw,'corrected_default')]:
   rows=re.findall(r'^\s*\d+:\s+[0-9a-f]+\s+(\d+)\s+FUNC\s+(\w+)\s+(\w+)\s+\d+\s+(\S+)',read(f'symbols-{form}.log',base),re.M)
   for size,bind,visibility,name in rows:
    symbols.append(dict(attempt=label,form=form,function=name,bytes=int(size),slots=int(size)//8,binding=bind,visibility=visibility,raw=str(base)))
   parsed[label]={name:(int(size),bind,vis) for size,bind,vis,name in rows}
   assert parsed[label]['chacha_step'][1:]==('GLOBAL','HIDDEN' if base==initial else 'DEFAULT')
  old=executable(gzip.decompress((initial/(form+'.o.gz')).read_bytes()));new=executable(gzip.decompress((raw/(form+'.o.gz')).read_bytes()));assert old==new
  for name,data in new.items():code.append(dict(form=form,section=name,bytes=len(data),identical_after_visibility_repair=1,initial_raw=str(initial),corrected_raw=str(raw)))
  stack=re.findall(r'Functions: \[chacha_step\]\s+Size: (0x[0-9a-f]+)',read(f'stack-{form}.log'));assert len(stack)==1;local=int(stack[0],16)
  selected=[c for c in cases if c['form']==form]
  measurements.append(dict(form=form,quantum=q,outlined=outlined,load_rc=x['rc'],log_level=x['log_level'],emitted_function_slots=sum(v[0] for v in parsed['corrected_default'].values())//8,loaded_slots=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,local_stack_bytes=local,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=1000000,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),independently_verified_rotate_helpers=4 if outlined and q else 0,cases=len(selected),events=sum(int(c['events']) for c in selected),writes=sum(int(native[int(c['id'])]['writes']) for c in selected),calls=sum(int(c['calls']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw),execution_raw=str(raw) if q else 'unrun'))
  metadata.append(dict(form=form,initial_processed=oldwork,corrected_processed=work,initial_independent_step=0,corrected_independent_step=int(q>0),case_read_call_streams_identical=1,loaded_and_jit_sizes_identical=1,executable_sections_identical=1,initial_raw=str(initial),corrected_raw=str(raw)))
  if q:boundaries.append(dict(form=form,phase=1,latch='source.bb.2',header='source.bb.2',original_depth=1,source_operation='next double round after i += 2 and signed i < nrounds',pending=sum(int(c['pending']) for c in selected),maximum_pending=max(int(c['pending']) for c in selected),record_bytes=record,spills=spills,source_backedge_count=sum(e['expected_taken_backedges'] for e in edges),raw=str(raw)))
 assert 'source.bb.2<header><latch><exiting>' in read('source-loop-analysis.log')
 coverage=[]
 for label,predicate in [('normal_12_or_20',lambda n:int(n['rounds']) in (12,20)),('nonpositive_no_access',lambda n:int(n['rounds'])<=0),('odd_positive_diagnostic',lambda n:int(n['rounds'])>0 and int(n['rounds'])%2),('512_or_1024_diagnostic',lambda n:int(n['rounds']) in (512,1024)),('all_zero_state',lambda n:n['seed']=='0'),('all_ones_state',lambda n:n['seed']=='1'),('single_high_bit',lambda n:4<=int(n['seed'])<20),('random_words',lambda n:int(n['seed'])>=20)]:
  selected=[n for n in native if predicate(n)];assert selected;ids={n['id'] for n in selected};cmp=[c for c in cases if c['id'] in ids];coverage.append(dict(category=label,original_calls=len(selected),compiled_comparisons=len(cmp),native_accesses=sum(int(n['events']) for n in selected),native_writes=sum(int(n['writes']) for n in selected),pending=sum(int(c['pending']) for c in cmp),errors=0,raw=str(raw)))
 priority=json.loads(read('priority-context.json',initial));row=priority['row'];next_=priority['next'];assert row['callee']=='chacha_permute' and row['functions']==845
 priorities=[dict(function=row['callee'],completed_run=priority['completed_run'],busybox_paths=row['functions'],cause=row['cause'],owner=row['owner'],next_candidate=next_['callee'],next_busybox_paths=next_['functions'],next_cause=next_['cause'])]
 attempts=[dict(attempt='inherited_hidden',raw=str(initial),native_calls=608,compiled_comparisons=1824,load_only_forms=2,admitted_forms=3,independent_step=0,errors=0,outcome='successful caller-context execution; excluded from independent-step result'),dict(attempt='corrected_default',raw=str(raw),native_calls=608,compiled_comparisons=1824,load_only_forms=2,admitted_forms=3,independent_step=1,errors=0,outcome='same executable sections and streams; three named independent step checks')]
 for name,data in [('measurements.csv',measurements),('boundaries.csv',boundaries),('source-edges.csv',edges),('coverage.csv',coverage),('cases.csv',cases),('native.csv',native),('symbols.csv',symbols),('code.csv',code),('metadata.csv',metadata),('priority.csv',priorities),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original requests; {len(cases)} independently admitted-form comparisons; {sum(int(c["events"]) for c in cases)} ordered accesses; zero errors')
if __name__=='__main__':main()

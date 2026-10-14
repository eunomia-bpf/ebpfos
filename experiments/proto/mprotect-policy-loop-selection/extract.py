#!/usr/bin/env python3
"""Audit source PTE policy selection, every read, saved record and staging change."""
import argparse,csv,gzip,io,json,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
U64=(1<<64)-1;PFN=((1<<40)-1)<<12;DIRTY=64;SAVED=1<<58;WRITABLE=2;YOUNG=32

def stream(path):return gzip.GzipFile(fileobj=io.BytesIO(gzip.decompress(path.read_bytes())))
def advance(pte):return (pte+(-4096 if pte and not pte&1 else 4096))&U64
def normalize(pte,policy):
 if not policy&1:pte&=~(DIRTY|SAVED)
 if not policy&4:pte=(pte&~(DIRTY|WRITABLE|YOUNG))|((pte&DIRTY)<<52)
 return pte&~YOUNG
def initial(n):
 order,offset,start,maximum,pattern,kind,folio,pfn=map(lambda k:int(n[k]),('order','offset','start','maximum','pattern','kind','folio','pfn'))
 words=[0]*1024;words[0]=64 if folio==2 else 0;words[8]=order
 for i in range(512):words[512+i]=0x12345678abcdef00^i
 extent=min(maximum,(1<<order)-offset);stop=1+(extent-1)//2 if extent>1 else 1
 if folio==2:
  for i in range(max(extent,1)):
   page=(pfn+offset+i)<<12;value=((~page&PFN) if kind==2 else page)|(256|4 if kind==2 else 1|4)|WRITABLE|DIRTY|YOUNG
   if pattern==1 and i:value^=YOUNG
   if i==stop:
    if pattern in (2,3,4,5,6,7):value^={2:DIRTY,3:WRITABLE,4:SAVED,5:1<<12,6:4,7:1<<63}[pattern]
    if pattern==8:value=(value&~(WRITABLE|DIRTY))|SAVED
   words[512+start+i]=value
 return words,extent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(name,data):
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==2806 and len(cases)==5612
 assert rows('compiled/verdict.csv')==[dict(cases='5612',errors='0')]
 phase_map={int(k):int(v) for k,v in (line.split() for line in read('phases.txt').splitlines())};assert phase_map=={0:4,1:3,4:2,5:1}
 traces={};images={};pending_values={};edges=[]
 for n,line in zip(native,read('native/oracle.txt').splitlines(),strict=True):
  ident=int(n['id']);words=list(map(int,line.split()));oid,result,count=words[:3];trace=list(zip(words[3::3],words[4::3],words[5::3]));assert oid==ident and len(trace)==count==int(n['reads'])
  assert result==int(n['result'])==int(n['traced_result'])==int(n['expected']) and n['errors']==n['input_errors']=='0'
  data,extent=initial(n);folio=int(n['folio']);policy=int(n['flags'])&5;pfn=int(n['pfn']);start=int(n['start']);expected=[];pending=[]
  if folio==0:wanted=1
  elif folio==1:wanted=1;expected=[(0,8,0)]
  else:
   expected=[(0,8,64),(U64,776,(-pfn*64)&U64),(0,8,64),(64,8,int(n['order']))];target=normalize(advance(data[512+start]),policy);index=1
   while index<extent:
    value=data[512+start+index];expected.append((4096+8*(start+index),8,value))
    if normalize(value,policy)!=target:break
    current=target;target=advance(target);index+=1
    if index==extent:break
    pending.append((len(expected),index-1,current,target))
   wanted=min(index,extent)
  assert result==wanted and trace==expected,(ident,'source oracle differs')
  traces[ident]=trace;images[ident]=struct.pack('<1024Q',*data);pending_values[ident]={count:(index,current,next_target) for count,index,current,next_target in pending}
  edges.append(dict(id=ident,flags=n['flags'],used_policy=policy,folio=folio,extent=extent,result=result,source_reads=len(trace),backedges=len(pending),ignored_flag_bits=int(bool(int(n['flags'])&~5)),errors=0,raw=str(raw)))
 for c in cases:
  ident=int(c['id']);n=native[ident];assert all(c[k]==n[k] for k in ('order','offset','start','maximum','pattern','kind','pfn','flags','folio','result','reads')) and c['result']==c['oracle']
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  assert int(c['pending'])==len(pending_values[ident]) and int(c['calls'])==int(c['pending'])+3 and c['staging_changes']==c['pending']
 complete=set();reads=0
 with stream(raw/'compiled/histories.bin.z.gz') as inp:
  while header:=inp.read(32):
   q,ident,count,base=struct.unpack('<4Q',header);assert q in (1,2) and (q,ident) not in complete and base%4096==0
   assert count==len(traces[ident]) and inp.read(count*24)==b''.join(struct.pack('<3Q',*e) for e in traces[ident]) and inp.read(8192)==images[ident];complete.add((q,ident));reads+=count
 assert complete=={(q,i) for q in (1,2) for i in range(len(native))}
 saved=[];boundaries=[];measures=[];policy_rows=[]
 for row in rows('compiled/admission.csv'):
  q=int(row['variant']);text=read(f'shape-{q}.log');ir=read(f'{q}.ll');log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1];work,limit,maximum,total,peak=map(int,stats);assert limit==1000000
  match=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',text);cells,size,loops,remaining,cuts,spills=map(int,match.groups());assert (cells,loops,remaining,cuts)=={0:(6,1,1,0),1:(31,1,0,1),2:(80,4,0,4)}[q]
  if q:assert row['rc']=='0' and all("('"+name+"') is safe for any args" in log for name in ('lookup_step','probe_read','probe_vmemmap'));rejection=''
  else:assert int(row['rc'])<0;rejection=next(l.strip() for l in log.splitlines() if 'too complex' in l or 'infinite loop' in l)
  selected=[c for c in cases if int(c['variant'])==q]
  measures.append(dict(variant=q,load_rc=row['rc'],processed=work,limit=limit,total_states=total,peak_states=peak,BPF_slots=row['instructions'],JIT_bytes=row['jit_bytes'],map_bytes=row['map_bytes'],record_words=cells,record_bytes=size,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,cases=len(selected),reads=sum(int(c['reads']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),staging_changes=sum(int(c['staging_changes']) for c in selected),errors=0,rejection=rejection,raw=str(raw)))
  if q==2:
   assert 'used_policy_mask,5' in text and re.findall(r'^policy_version,(\d+)$',text,re.M)==['0','1','4','5']
   for policy,phase in sorted(phase_map.items()):
    policy_rows.append(dict(policy=policy,phase=phase,header=f'mprotect_folio_pte_batch.bb.6.policy.{policy}',cases=sum(int(n['flags'])&5==policy for n in native),pending=sum(len(pending_values[int(n['id'])]) for n in native if int(n['flags'])&5==policy),raw=str(raw)))
  if not q:continue
  pos=re.search(r'^define [^\n]*@lookup_step\(',ir,re.M).start();body=ir[pos:ir.index('\n}',pos)];fields={name:int(i) for name,i in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M));pre=text.split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];original=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
  def origin(v):
   if not v.startswith('%'):return v
   e=defs[v];cast=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',e)
   if cast:return origin(cast[1])
   reload=re.match(r'load i64, ptr (%state\.slot\w*)',e)
   return 'reload word '+str(fields[reload[1]]) if reload else v
  stores={i:set() for i in range(cells)}
  for v,f in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[f]].add(origin(v))
  saved.extend(dict(variant=q,word=i,byte_offset=i*8,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+original.get(v,'') for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(cells))
  for m in re.finditer(r'^(pending\w*):([^\n]*)\n((?:  [^\n]*\n)*)',body,re.M):
   phase=re.search(r'store i64 (\d+), ptr '+re.escape(next(f for f,i in fields.items() if i==4)),m[3])[1];pred=re.search(r'%([\w.]+)',m[2])[1];block=body.split(pred+':',1)[1].split('\n\n',1)[0];assignments=[str(fields[f])+' <- '+origin(v) for v,f in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',block)]
   boundaries.append(dict(variant=q,phase=phase,cut_predecessor=pred,resume_header=dict(re.findall(r'^phase,(\d+),(.+)$',text,re.M))[phase],assignments=';'.join(assignments),raw=str(raw)))
 seen=set();full=partial=0
 with stream(raw/'compiled/pending.bin.z.gz') as inp:
  while header:=inp.read(32):
   q,ident,count,base=struct.unpack('<4Q',header);assert (q,ident,count) not in seen;seen.add((q,ident,count));assert q in (1,2)
   frame=struct.unpack('<512Q',inp.read(4096));image=inp.read(8192);control=struct.unpack('<8Q',inp.read(64));assert image==images[ident]
   n=native[ident];policy=int(n['flags'])&5;data,extent=initial(n);pfn=int(n['pfn']);start=int(n['start']);maximum=int(n['maximum']);index,current,next_target=pending_values[ident][count];pte_base=base+4096+start*8;phase=1 if q==1 else phase_map[policy]
   initial_pte=data[512+start];assert frame[:6]==(base,base,pte_base,initial_pte,phase,U64)
   previous=index-1;change=0 if not previous else {1:1,2:4,0:5}[previous%3]
   assert control==(0,count,0,0,maximum,(base-pfn*64)&U64,data[512+start+index],int(n['flags'])^change)
   if q==2:
    state=[0]*512;state[:11]=[base,base,pte_base,initial_pte,phase,U64,base,base,pte_base,initial_pte,maximum];state[56]=1;j={0:0,1:1,4:2,5:3}[policy];g=11+10*j;h={0:51,1:57,4:62,5:67}[policy];reload=72+2*j
    state[g:g+10]=[maximum,pfn,1<<int(n['order']),int(bool(initial_pte and not initial_pte&1)),extent,normalize(advance(initial_pte),policy),pte_base+index*8,next_target,index+1,0]
    state[h:h+5]=[1<<int(n['order']),pte_base+index*8,next_target,index+1,extent];state[reload:reload+2]=[index,current]
    assert tuple(state)==frame,(ident,count,[(i,x,y) for i,(x,y) in enumerate(zip(frame,state)) if x!=y]);full+=1
   else:assert frame[31:]==(0,)*(512-31);partial+=1
 assert seen=={(q,i,count) for q in (1,2) for i in range(len(native)) for count in pending_values[i]}
 write('measurements.csv',measures);write('saved-state.csv',saved);write('boundaries.csv',boundaries);write('policies.csv',policy_rows);write('native.csv',native);write('native-edges.csv',edges);write('cases.csv',cases)
 write('audit.csv',[dict(original_cases=len(native),compiled_comparisons=len(cases),compiled_reads=reads,full_policy_records=full,words_per_policy_record=512,control_records_with_prefix_and_tail_checks=partial,input_bytes_per_record=8192,control_words_per_record=8,staging_changes=sum(int(c['staging_changes']) for c in cases),errors=0,raw=str(raw))])
 write('coverage.csv',[dict(category=label,original_cases=len(ns),compiled_comparisons=2*len(ns),pending=sum(len(pending_values[int(n['id'])]) for n in ns),reads=sum(len(traces[int(n['id'])]) for n in ns),errors=0) for label,pred in [('early_folio',lambda n:int(n['folio'])<2),('large_zero_extent',lambda n:int(n['folio'])==2 and int(n['maximum'])==0),('high_PFN',lambda n:int(n['pfn'])>1<<39),('PROT_NONE',lambda n:int(n['kind'])==2),('dirty_difference',lambda n:int(n['pattern']) in (2,4,8)),('write_difference',lambda n:int(n['pattern'])==3),('ignored_high_flags_active',lambda n:int(n['folio'])==2 and bool(int(n['flags'])&0xfffffff8)),('requested_512',lambda n:int(n['maximum'])==512),('returned_512',lambda n:int(n['result'])==512),('page_last_entry',lambda n:int(n['start'])==511)] if (ns:=[n for n in native if pred(n)])])
 selection=json.loads(read('selection.json'));write('priority.csv',[dict(function='mprotect_folio_pte_batch',wk_run=selection['wk_run'],paths=selection['row']['paths_blocked'],cause=selection['row']['cause'],original_admission_gain=0,new_operations=0)])
 write('attempts.csv',[dict(raw='results/proto-mprotect-policy-20261014-inspect/',result='Extract only selected source/global;no build or KVM'),dict(raw='results/proto-mprotect-policy-20261014-preflight/',result='Version clones omit global remapping;deleting source global leaves invalid load;no KVM'),dict(raw='results/proto-mprotect-policy-20261014-preflight-02/',result='Preserve global mapping;all code emits;no guest requested'),dict(raw='results/proto-mprotect-policy-20261014-01/',result='Native link refuses duplicate vmemmap_base definition;no KVM'),dict(raw=str(raw),result='Use selected original global definition;separate native/BPF KVM and complete policy-record audit')])
 print(json.dumps(dict(native=len(native),compiled=len(cases),reads=reads,full_policy_records=full,control_records=partial,errors=0,measurements=measures),indent=2))
if __name__=='__main__':main()

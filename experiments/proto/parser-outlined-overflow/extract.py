#!/usr/bin/env python3
"""Audit the parser arithmetic call, source reads, output timing and saved state."""
import argparse,csv,gzip,io,json,re,struct
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
BASE=0x100000000;MASK=(1<<64)-1;SENTINEL=0xa55a1234deadcafe

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def payload(name):
  path=raw/(name+'.gz')
  return gzip.decompress(path.read_bytes()) if path.exists() else gzip.decompress(gzip.decompress((raw/(name+'.gz.gz')).read_bytes()))
 def text(name):return payload(name).decode()
 def table(name):return list(csv.DictReader(io.StringIO(text(name))))
 def write(name,rows):
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 assert all(text(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 context=json.loads(text('context.json'));assert all(json.loads(text(mode+'-command.json'))['image_sha256']==context['image_sha256'] for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==1232 and len(cases)==2464
 assert table('compiled/verdict.csv')==[dict(cases='2464',admitted='2',errors='0')]
 traces=[];histories=[]
 for line,n in zip(text('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced_result']==n['model'] and n['value']==n['traced_value']==n['model_value'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,value,count=words[:4];assert identity==int(n['id'])==len(traces) and result==int(n['result']) and value==int(n['value']) and count==int(n['reads']) and len(words)==4+2*count
  trace=[words[i:i+2] for i in range(4,len(words),2)];traces.append(trace)
  data=bytes.fromhex(n['input_hex'])+b'\0';base,limit,start=(int(n[k]) for k in ('base','limit','start'));expected=[];accum=flags=parsed=helper_regions=overflow_events=sticky_updates=0;first_overflow=-1;reason='limit'
  for byte in data:
   if parsed>=limit:break
   expected.append([start+parsed,byte]);lower=byte|32
   if 48<=byte<=57:digit=byte-48
   elif 97<=lower<=102:digit=lower-87
   else:reason='nondigit';break
   if digit>=base:reason='digit_outside_base';break
   full=accum*base+digit;sticky_updates+=bool(flags&0x80000000)
   if accum>=1<<60:
    helper_regions+=1;assert base>0
    overflow=accum>(MASK-digit)//base;assert overflow==(full>MASK)
    if overflow:
     overflow_events+=1
     if first_overflow<0:first_overflow=parsed
     flags|=0x80000000
   else:assert full<=MASK
   accum=full&MASK;flags=(flags+1)&0xffffffff;parsed+=1
  assert expected==trace and accum==value and flags==result and parsed==(result&0x7fffffff)
  pending=parsed-int(parsed>0 and parsed==limit)
  histories.append(dict(id=identity,base=base,limit=limit,start=start,parsed=parsed,reads=count,result=result,value=value,exit=reason,source_overflow_regions=helper_regions,overflow_events=overflow_events,first_overflow=first_overflow,sticky_updates=sticky_updates,source_backedges=pending,raw=str(raw)))
 case_map={}
 for c in cases:
  variant,identity=int(c['variant']),int(c['id']);assert variant in (1,2) and all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[identity];h=histories[identity];assert c['result']==c['oracle']==n['result'] and c['value']==c['oracle_value']==n['value'] and c['reads']==n['reads']
  assert int(c['calls'])==int(c['pending'])+3 and int(c['pending'])==h['source_backedges'];case_map[variant,identity]=c
 # Explicit model of source stages and predecessor stores. It follows the
 # native byte history; it is not a bytecode or LLVM interpreter.
 def states(identity):
  n=native[identity];start,base,limit=(int(n[k]) for k in ('start','base','limit'));address=BASE+start
  frame=[0]*128;frame[:9]=[address,base,limit,SENTINEL,0,SENTINEL,address,base,limit];cursor=0
  def finish():frame[3]=frame[27];frame[5]=frame[28];frame[4]=2
  if not limit:
   finish();yield frame.copy(),[0,0],1;return
  frame[9]=base;frame[21:25]=[limit,0,0,address]
  while True:
   frame[29:32]=[frame[24],frame[23],frame[22]];frame[10]=(frame[21]-1)&MASK
   assert cursor<len(traces[identity]);off,byte=traces[identity][cursor];cursor+=1;assert off==frame[29]-BASE
   frame[11]=byte;frame[12]=frame[13]=byte|32
   if 48<=byte<=57:frame[14]=byte-48;frame[25]=frame[14]
   else:
    frame[27]=frame[30];frame[28]=frame[31]
    if not 97<=frame[12]<=102:
     finish();assert cursor==len(traces[identity]);yield frame.copy(),[0,cursor],1;return
    frame[15]=frame[13]-87;frame[25]=frame[15]
   frame[32]=frame[25];frame[27]=frame[30];frame[28]=frame[31]
   if frame[32]>=base:
    finish();assert cursor==len(traces[identity]);yield frame.copy(),[0,cursor],1;return
   frame[16]=frame[32];frame[26]=frame[31]
   if frame[30]>=1<<60:
    assert base>0;frame[17]=frame[31]|(0x80000000 if frame[30]>(MASK-frame[16])//base else 0);frame[26]=frame[17]
   frame[18]=(frame[30]*frame[9]+frame[16])&MASK;frame[19]=(frame[26]+1)&0xffffffff;frame[20]=frame[29]+1
   frame[21:25]=[frame[10],frame[19],frame[18],frame[20]];frame[27]=frame[18];frame[28]=frame[19]
   if frame[10]==0:
    finish();assert cursor==len(traces[identity]);yield frame.copy(),[0,cursor],1;return
   frame[4]=1;yield frame.copy(),[0,cursor],0
 blob=payload('compiled/records.bin');stride=134*8;assert len(blob)%stride==0
 models={};seen=Counter();pending=Counter();completed=Counter();pairs={};paired=0;audit=[]
 for pos in range(0,len(blob),stride):
  values=struct.unpack_from('<134Q',blob,pos);variant,identity,call,status=values[:4];frame=list(values[4:132]);ctrl=list(values[132:]);key=(variant,identity);assert key in case_map
  seen[key]+=1;assert call==seen[key] and status in (0,1)
  if key not in models:models[key]=states(identity)
  wanted,wanted_ctrl,wanted_status=next(models[key]);assert status==wanted_status and ctrl==wanted_ctrl
  assert frame==wanted,(key,call,[(i,x,y) for i,(x,y) in enumerate(zip(frame,wanted)) if x!=y])
  if status==0:pending[key]+=1
  else:
   completed[key]+=1
   try:next(models[key]);raise AssertionError('Unexpected model continuation')
   except StopIteration:pass
   del models[key]
  # All unused words are already independently zero-checked above.
  pair=(identity,call);data=struct.pack('<35Q',*frame[:33],*ctrl)
  if variant==1:pairs[pair]=(status,data)
  else:assert pairs.pop(pair)==(status,data);paired+=1
 assert not models and not pairs
 for key,c in case_map.items():
  assert pending[key]==int(c['pending']) and completed[key]==1 and seen[key]==pending[key]+1
  audit.append(dict(variant=key[0],id=key[1],pending=pending[key],completed=1,modeled_backing_words=128,active_words=33,modeled_control_words=2,errors=0,raw=str(raw)))
 measurements=[];stacks=[];stores=[];accesses=[];boundaries=[];saved=[];outline_inputs=[];outline_ops=[]
 for row in table('compiled/admission.csv'):
  q=int(row['variant']);log=text(f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert row['rc']=='0' and all("('"+name+"') is safe for any args" in log for name in ('parser_step','probe_read'));rejection=''
   if q==2:assert "('parser_overflow_count') is safe for any args" in log
  else:assert int(row['rc'])<0;rejection=next(l.strip() for l in log.splitlines() if 'too complex' in l or 'infinite loop' in l)
  shape=text(f'shape-{q}.log');match=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',shape);slots,size,loops,remaining,cuts,spills=map(int,match.groups());assert (slots,size,loops,remaining,cuts,spills)==((33,264,1,0,1,27) if q else (6,48,1,1,0,0))
  sizes=[(name,int(size,16)) for name,size in re.findall(r'Functions: \[([^\]]+)\]\n    Size: 0x([0-9A-Fa-f]+)',text(f'stack-{q}.log'))];assert sizes
  stacks.extend(dict(variant=q,function=name,backend_stack_bytes=size,raw=str(raw)) for name,size in sizes)
  selected=[c for c in cases if int(c['variant'])==q]
  measurements.append(dict(variant=q,load_rc=row['rc'],processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,bpf_slots=row['instructions'],jit_bytes=row['jit_bytes'],map_bytes=row['map_bytes'],backend_stack_bytes=sum(size for _,size in sizes),record_bytes=size,cuts=cuts,comparisons=len(selected),reads=sum(int(c['reads']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
  if not q:continue
  ir=text(f'{q}.ll');body=re.search(r'^define[^\n]*@parser_step\(.*?^}',ir,re.M|re.S).group();fields={v:int(i) for v,i in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M));blocks=dict(re.findall(r'^([\w.]+):[^\n]*\n(.*?)(?=^[\w.]+:|\Z)',body,re.M|re.S))
  def origin(v):
   if not v.startswith('%'):return v
   e=defs[v];m=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',e)
   if m:return origin(m[1])
   m=re.match(r'load i64, ptr (%state\.slot\w*)',e)
   return 'word '+str(fields[m[1]]) if m else v
  record_stores=[]
  for block,bb in blocks.items():
   for value,field in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',bb):stores.append(dict(variant=q,block=block,word=fields[field],value=origin(value),raw=str(raw)));record_stores.append((block,fields[field]))
  if q==1:control_stores=record_stores
  else:assert record_stores==control_stores
  loads=len(re.findall(r'load i64, ptr ',body));assert (loads,len(record_stores))==((51,42) if q==1 else (50,42)) # plus source output word 3
  accesses.append(dict(variant=q,record_load_sites=loads,record_store_sites=len(record_stores)+1,source_output_store_sites=1,source_reader_call_sites=len(re.findall(r'call i64 @probe_read',body)),overflow_call_sites=len(re.findall(r'call i32 @parser_overflow_count',body)),raw=str(raw)))
  source=shape.split('SOURCE_BEGIN\n')[1].split('SOURCE_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',source,re.M))
  for word in range(33):
   values=sorted({s['value'] for s in stores if s['variant']==q and s['word']==word});saved.append(dict(variant=q,word=word,byte_offset=8*word,stored_values='; '.join(values),source_expressions='; '.join(source_defs.get(v,'call result replacing '+source_defs.get('%_parse_integer_limit.bb.8.v4','') if v=='%outlined.overflow' else '') for v in values),raw=str(raw)))
  boundaries.append(dict(variant=q,latch='_parse_integer_limit.bb.9',header='_parse_integer_limit.bb.2',phase=1,predecessor_stored_words=';'.join(str(fields[f]) for _,f in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',blocks['_parse_integer_limit.bb.9'])),header_loaded_words=';'.join(str(fields[f]) for f in re.findall(r'load i64, ptr (%state\.slot\w*)',blocks['_parse_integer_limit.bb.2'])),source_backedges=sum(h['source_backedges'] for h in histories),raw=str(raw)))
  if q==2:
   assert 'outlined_block,_parse_integer_limit.bb.8,operations,5,inputs,4,output,_parse_integer_limit.bb.8.v4,output_bits,32' in shape
   for number,value,width in re.findall(r'^outline_input,(\d+),([^,]+),(\d+)$',shape,re.M):outline_inputs.append(dict(argument=int(number),source_value=value,bits=int(width),source_expression=source_defs['%'+value],raw=str(raw)))
   for value,opcode in re.findall(r'^outline_operation,([^,]+),([^\n]+)$',shape,re.M):outline_ops.append(dict(value=value,opcode=opcode,source_expression=source_defs['%'+value],raw=str(raw)))
   helper=re.search(r'^define[^\n]*@parser_overflow_count\(.*?^}',ir,re.M|re.S).group();assert not any(op in helper for op in ('load ','store ','call ')) and len(re.findall(r' = ',helper))==5
   assert re.search(r'@parser_overflow_count\(i64 %input0, i64 %input1, i64 %input2, i32 %input3\)',helper)
 coverage=[]
 for category,predicate in [('overflow',lambda h:h['result']&0x80000000),('safe_high_accumulator',lambda h:h['source_overflow_regions']>h['overflow_events']),('sticky_after_overflow',lambda h:h['sticky_updates']>0),('zero_limit',lambda h:h['limit']==0),('zero_base',lambda h:h['base']==0),('unary_base',lambda h:h['base']==1),('count_limit_exit',lambda h:h['exit']=='limit'),('nondigit_exit',lambda h:h['exit']=='nondigit'),('digit_outside_base',lambda h:h['exit']=='digit_outside_base'),('long_input',lambda h:h['reads']>=4095)]:
  group=[h for h in histories if predicate(h)];assert group;coverage.append(dict(category=category,cases=len(group),reads=sum(h['reads'] for h in group),source_overflow_regions=sum(h['source_overflow_regions'] for h in group),raw=str(raw)))
 selection=json.loads(text('selection.json'));priority=[dict(function='_parse_integer_limit',cohort='historical full-run priority',state=selection['row']['verifier_class'],count_kind='overlapping compiled callers',count=selection['row']['compiled_callers'],cause=selection['row']['diagnostic'],source=selection['wk_run']),dict(function='_parse_integer_limit',cohort='historical BusyBox coverage',state=selection['historical_busybox']['state'],count_kind='overlapping BusyBox paths',count=selection['historical_busybox']['value'],cause=selection['historical_busybox']['cause'],source='docs/history/wk-runs/wk-busybox-coverage-20261012.csv'),dict(function='_parse_integer_limit',cohort='later full worklist',state=selection['later_worklist']['own_body_state'],count_kind='missing BusyBox paths',count=selection['later_worklist']['paths_blocked'],cause=selection['later_worklist']['cause'],source='wk-20261013T184705Z'),dict(function='_parse_integer_limit',cohort='latest completed scoped caller',state=selection['latest_scoped']['state'],count_kind='overlapping BusyBox paths',count=selection['latest_scoped']['functions'],cause=selection['latest_scoped']['cause'],source='wk-busybox-open-scope-20261014T200028Z')]
 def sections(data):
  offset=struct.unpack_from('<Q',data,40)[0];size,count,names=struct.unpack_from('<HHH',data,58);hs=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*size) for i in range(count)];h=hs[names];strings=data[h[4]:h[4]+h[5]]
  return {strings[h[0]:].split(b'\0')[0].decode():data[h[4]:h[4]+h[5]] for h in hs if h[1]!=8}
 before=raw.parent/'proto-parser-overflow-20261014-preflight-02';controls=[]
 for name in ('0','1','2','native'):
  previous=sections(gzip.decompress((before/(name+'.o.gz')).read_bytes()));current=sections(payload(name+'.o'))
  for section in ['.text']+(['syscall'] if name!='native' else []):assert previous[section]==current[section];controls.append(dict(object=name,section=section,bytes=len(current[section]),equal=1,before_raw=str(before),after_raw=str(raw)))
 attempts=[dict(attempt='preflight',raw=str(raw.parent/'proto-parser-overflow-20261014-preflight'),outcome='Selection assertion stops before compiler/KVM: later worklist admits the historical parser blocker'),dict(attempt='preflight-02',raw=str(before),outcome='Retain historical rejection/later admission/latest unchecked caller separately; all forms emit; no KVM'),dict(attempt='01',raw=str(raw),outcome='Separate native/BPF KVM; same source outputs, reads, pending boundaries and full records')]
 for name,rows in [('native.csv',native),('cases.csv',cases),('source-histories.csv',histories),('coverage.csv',coverage),('record-audit.csv',audit),('measurements.csv',measurements),('stack.csv',stacks),('record-accesses.csv',accesses),('record-stores.csv',stores),('saved-state.csv',saved),('boundaries.csv',boundaries),('outline-inputs.csv',outline_inputs),('outline-operations.csv',outline_ops),('priority.csv',priority),('code-control.csv',controls),('attempts.csv',attempts)]:write(name,rows)
 print(json.dumps(dict(original_calls=len(native),compiled_comparisons=len(cases),reads=sum(int(c['reads']) for c in cases),pending_records=sum(pending.values()),completed_records=sum(completed.values()),paired_records=paired,source_overflow_regions_per_form=sum(h['source_overflow_regions'] for h in histories),overflow_cases=sum(bool(h['result']&0x80000000) for h in histories),errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()

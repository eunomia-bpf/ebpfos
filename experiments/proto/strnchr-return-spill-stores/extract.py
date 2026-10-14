#!/usr/bin/env python3
"""Audit unchanged returned records and sinking of return-PHI predecessor stores."""
import argparse,csv,gzip,io,json,re,struct,subprocess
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
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==1004 and len(cases)==2008
 assert table('compiled/verdict.csv')==[dict(cases='2008',admitted='2',errors='0')]
 exits=[];traces=[];images=[]
 for line,n in zip(text('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced_result']==n['model'] and n['errors']==n['input_errors']=='0'
  values=list(map(int,line.split()));identity,result,count=values[:3];assert identity==int(n['id'])==len(exits) and result==int(n['result']) and count==int(n['reads']) and len(values)==3+count*2
  trace=[values[i:i+2] for i in range(3,len(values),2)];traces.append(trace)
  limit,start,target,pattern,early=(int(n[k]) for k in ('count','start','target','pattern','early'));byte_target=target&255
  image=bytearray([1 if byte_target==255 else 255])*8192
  if pattern in (8,9):image[start+early]=0 if pattern==8 else byte_target
  else:
   assert limit+start<8192
   if limit:
    if pattern==1:image[start]=0
    if pattern==2:image[start+limit-1]=0
    if pattern==3:image[start]=byte_target
    if pattern==4:image[start+limit-1]=byte_target
    if pattern==5:image[start+limit//2]=byte_target;image[start+limit//4]=0
    if pattern==6:
     for i in range(limit):image[start+i]=1+i%255
   if pattern==7:image[start+limit]=byte_target
  images.append(bytes(image));expected=[];wanted=0;reason='count'
  for i in range(min(limit,8192-start)):
   byte=image[start+i];expected.append([start+i,byte])
   if byte==byte_target:wanted=BASE+start+i;reason='matching_nul' if byte==0 else 'match';break
   if byte==0:reason='nul_miss';break
  assert expected==trace and result==wanted
  if reason=='count':assert count==limit
  backedges=count if reason=='count' else count-1;changed=int(reason=='count' and count>0)
  exits.append(dict(id=identity,count=limit,start=start,target=target,target_byte=byte_target,reads=count,result=result,exit=reason,source_backedges=backedges,control_pending=backedges,publication_pending=backedges,positive_count_exit=changed,raw=str(raw)))
 case_map={}
 for c in cases:
  variant,identity=int(c['variant']),int(c['id']);assert variant in (1,2);assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  e=exits[identity];assert c['result']==c['oracle']==native[identity]['result'] and c['reads']==native[identity]['reads']
  assert int(c['calls'])==int(c['pending'])+3 and int(c['pending'])==e['control_pending' if variant==1 else 'publication_pending']
  case_map[variant,identity]=c
 assert len(case_map)==2008
 # Derive every physical cell from source reads and predecessor stores,
 # independently of the SSA representation and without an IR interpreter.
 def record(identity,reads,status):
  n=native[identity];e=exits[identity];limit,start,target=(int(n[k]) for k in ('count','start','target'));base=BASE+start;result=e['result'];frame=[0]*128
  frame[:6]=[base,limit,target&MASK,0,1 if status==0 else 2,SENTINEL if status==0 else result]
  frame[6:10]=[base,limit,target&0xffffffff,target&255]
  if status==0:
   assert reads>0 and reads<=e['reads'] and all(value and value!=(target&255) for _,value in traces[identity][:reads])
   frame[10:17]=[(limit-reads)&MASK,traces[identity][reads-1][1],base+reads,base+reads,(limit-reads)&MASK,0,base+reads-1]
  elif reads==0:
   assert limit==0 and result==0;frame[10]=MASK;frame[13]=base;frame[16]=base
  else:
   assert reads==e['reads'];last=traces[identity][-1][1];frame[10]=(limit-reads)&MASK;frame[11]=last;frame[16]=base+reads-1
   if e['exit'] in ('match','matching_nul'):
    frame[12]=base+reads-1 if reads>1 else 0;frame[13]=base+reads-1;frame[14]=(limit-reads+1)&MASK;frame[15]=result
   elif e['exit']=='nul_miss':
    frame[12]=base+reads;frame[13]=base+reads;frame[14]=(limit-reads)&MASK
   else:
    assert reads==limit;frame[12]=frame[13]=base+reads;frame[14]=0
    frame[10]=MASK;frame[16]=base+reads
  return frame
 blob=payload('compiled/records.bin');stride=(4+128+2)*8;assert len(blob)%stride==0
 seen=Counter();pending=Counter();completed=Counter();state_rows=[];prefixes={};completion_records={};empty_resume=Counter()
 for pos in range(0,len(blob),stride):
  values=struct.unpack_from('<134Q',blob,pos);variant,identity,call,status=values[:4];frame=list(values[4:132]);control=values[132:];assert (variant,identity) in case_map and status in (0,1)
  seen[variant,identity]+=1;assert call==seen[variant,identity];reads=control[1];assert control[0]==0 and reads==(call if status==0 else exits[identity]['reads']) and reads<=len(traces[identity])
  assert frame==record(identity,reads,status),(variant,identity,call,status,reads,[(i,x,y) for i,(x,y) in enumerate(zip(frame,record(identity,reads,status))) if x!=y])
  if status==0:
   pending[variant,identity]+=1;key=(identity,reads);assert key not in prefixes or variant==2
   if variant==1:prefixes[key]=frame
   else:assert prefixes[key]==frame
  else:
   completed[variant,identity]+=1;completion_records[variant,identity]=frame
   if reads>0 and reads==int(case_map[variant,identity]['pending']) and exits[identity]['exit']=='count':empty_resume[variant]+=1
 for key,c in case_map.items():
  assert pending[key]==int(c['pending']) and completed[key]==1 and seen[key]==pending[key]+1
  state_rows.append(dict(variant=key[0],id=key[1],pending=pending[key],completed=1,modeled_words=128,active_words=17,control_words=2,errors=0,raw=str(raw)))
 assert empty_resume[1]==empty_resume[2]==sum(e['positive_count_exit'] for e in exits)==120
 for identity in range(1004):assert completion_records[1,identity]==completion_records[2,identity]
 measurements=[];stacks=[];boundaries=[];saved=[];definitions=[];accesses=[];store_rows=[];incoming=[]
 for admission in table('compiled/admission.csv'):
  variant=int(admission['variant']);log=text(f'compiled/{variant}-verifier.log');work,limit,maximum,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if variant:
   assert admission['rc']=='0' and all("('"+name+"') is safe for any args" in log for name in ('search_step','probe_read'));rejection=''
  else:assert int(admission['rc'])<0;rejection=next(l.strip() for l in log.splitlines() if 'too complex' in l or 'infinite loop' in l)
  shape=text(f'shape-{variant}.log');m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',shape);assert m
  slots,size,loops,remaining,cuts,spills=map(int,m.groups());assert (slots,size,loops,remaining,cuts,spills)==((17,136,1,0,1,11) if variant else (6,48,1,1,0,0))
  sizes=[(name,int(size,16)) for name,size in re.findall(r'Functions: \[([^\]]+)\]\n    Size: 0x([0-9A-Fa-f]+)',text(f'stack-{variant}.log'))];assert sizes
  stacks.extend(dict(variant=variant,function=name,backend_stack_bytes=size,raw=str(raw)) for name,size in sizes)
  if variant:assert all(size==0 for _,size in sizes)
  selected=[c for c in cases if int(c['variant'])==variant]
  measurements.append(dict(variant=variant,load_rc=admission['rc'],processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,bpf_slots=admission['instructions'],jit_bytes=admission['jit_bytes'],map_bytes=admission['map_bytes'],backend_stack_bytes=sum(size for _,size in sizes),record_bytes=size,spills=spills,cuts=cuts,comparisons=len(selected),reads=sum(int(c['reads']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
  if not variant:continue
  ir=text(f'{variant}.ll');body=re.search(r'^define[^\n]*@search_step\(.*?^}',ir,re.M|re.S).group();fields={n:int(i) for n,i in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
  defs={n:expr.split(', !dbg')[0] for n,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
  pre=shape.split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M));definitions.extend(dict(variant=variant,value=n,instruction=expr,raw=str(raw)) for n,expr in source_defs.items())
  def origin(v):
   if not v.startswith('%'):return v
   expr=defs[v];cast=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
   if cast:return origin(cast[1])
   reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
   return 'reload word '+str(fields[reload[1]]) if reload else v
  stores={i:set() for i in range(slots)}
  for v,field in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(v))
  saved.extend(dict(variant=variant,word=i,byte_offset=8*i,stored_values='; '.join(sorted(stores[i])),source_expressions='; '.join(source_defs.get(v,'') for v in sorted(stores[i]) if v in source_defs),raw=str(raw)) for i in range(slots))
  edge=re.search(r'^source_edge,([^,]+),(.+)$',shape,re.M);assert edge
  latch,header=edge.groups();assert header=='strnchr.bb.1' and latch=='strnchr.bb.3'
  blocks=dict(re.findall(r'^([\w.]+):[^\n]*\n(.*?)(?=^[\w.]+:|\Z)',body,re.M|re.S))
  boundaries.append(dict(variant=variant,phase=1,latch=latch,header=header,latch_stores='; '.join(f'{fields[f]} <- {origin(v)}' for v,f in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',blocks[latch])),header_loaded_words='; '.join(str(fields[f]) for f in re.findall(r'load i64, ptr (%state\.slot\w*)',blocks[header])),pending=sum(int(c['pending']) for c in selected),zero_count_pending=sum(1 for (ident,reads),frame in prefixes.items() if frame[14]==0),raw=str(raw)))
  loads=len(re.findall(r'load i64, ptr ',body));record_stores=[]
  for block,block_body in blocks.items():
   for value,field in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',block_body):
    store_rows.append(dict(variant=variant,block=block,word=fields[field],stored_value=origin(value),raw=str(raw)));record_stores.append((block,fields[field]))
  if variant==1:control_stores=record_stores
  else:assert [(b,w) for b,w in record_stores if w!=15]==[(b,w) for b,w in control_stores if w!=15]
  assert (loads,len(record_stores))==((7,18) if variant==1 else (7,17))
  accesses.append(dict(variant=variant,record_load_sites=loads,record_store_sites=len(record_stores),saved_cell_load_sites=3,unchanged_other_store_positions=1,allocas=len(re.findall(r' = alloca ',body)),raw=str(raw)))
  if variant==2:
   assert 'local_values,original_record_reads,14,retained_record_stores,15,record_words,17' in shape
   selected_cells=[tuple(map(int,l.split(',')[1:])) for l in shape.splitlines() if l.startswith('incoming_cell,')];assert selected_cells==[(1,9),(1,13),(1,14)]
   for line in shape.splitlines():
    if line.startswith('local_cell,'):
     _,word,mask=line.split(',');incoming.append(dict(word=int(word),needed_phase_mask=int(mask),phase0_load=0,phase1_load=int(int(word) in (9,13,14)),phase2_load=0,record_store_retained=int(int(word)!=15),raw=str(raw)))
   assert len(incoming)==11 and all(r['needed_phase_mask']==(2 if r['phase1_load'] else 0) for r in incoming)
   reload_body=blocks['reload.phase.1'];assert not any(op in reload_body for op in ('call ','store ')) and len(re.findall(r'load i64',reload_body))==3
 publication=[];store_counts=[]
 shape=text('shape-2.log');assert 'publication_cell,15,3,2' in shape
 for action,word,block in re.findall(r'^(deferred_store|publication_store),(\d+),([^\n]+)$',shape,re.M):
  publication.append(dict(action=action,word=int(word),block=block,raw=str(raw)))
 assert {(r['action'],r['block'],r['word']) for r in publication}=={('deferred_store','strnchr.bb.1',15),('deferred_store','strnchr.bb.2',15),('deferred_store','strnchr.bb.3',15),('publication_store','strnchr.bb.4',15),('publication_store','pending',15)}
 for e in exits:
  control_writes=3*e['reads']-int(e['exit'] in ('match','matching_nul'))+int(e['exit']=='count')
  sunk_writes=e['source_backedges']+1;assert control_writes>=sunk_writes
  store_counts.append(dict(id=e['id'],exit=e['exit'],reads=e['reads'],active_entries=sunk_writes,original_word15_writes=control_writes,sunk_word15_writes=sunk_writes,avoided_writes=control_writes-sunk_writes,kind='derived from native exits and measured static store sites; no store-event instrumentation',raw=str(raw)))
 for measurement in measurements:
  variant=measurement['variant'];measurement['word15_stores_derived']=sum(r['original_word15_writes' if variant==1 else 'sunk_word15_writes'] for r in store_counts) if variant else 0
 write('publication-stores.csv',publication);write('store-counts.csv',store_counts)
 emitted=[]
 for variant in (1,2):
  command=['llvm-objdump-18','-dr','-'];r=subprocess.run(command,input=payload(f'{variant}.o'),capture_output=True)
  (raw/f'report-disassembly-{variant}.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));assert r.returncode==0
  body=r.stdout.decode().split('<search_step>:',1)[1].split('Disassembly of section syscall:',1)[0]
  sites=re.findall(r'^\s*(\d+):[^\n]*\t(\*\(u64 \*\)\(r1 \+ 0x78\) = r\d+)$',body,re.M);assert len(sites)==(3 if variant==1 else 2)
  emitted.extend(dict(variant=variant,instruction=int(index),word=15,byte_offset=120,operation=operation,raw=str(raw)) for index,operation in sites)
 write('emitted-spill-stores.csv',emitted);write('stack.csv',stacks)

 coverage=[]
 for category,predicate in [('match',lambda e:e['exit']=='match'),('matching_nul',lambda e:e['exit']=='matching_nul'),('nul_miss',lambda e:e['exit']=='nul_miss'),('count_exit',lambda e:e['exit']=='count'),('zero_count',lambda e:e['count']==0),('wide_count',lambda e:e['count']>0xffffffff),('negative_target',lambda e:e['target']<0),('target_above_byte',lambda e:e['target']>255),('count_exit_after_read',lambda e:e['exit']=='count' and e['reads']>0)]:
  subset=[e for e in exits if predicate(e)];assert subset;coverage.append(dict(category=category,cases=len(subset),reads=sum(e['reads'] for e in subset),positive_count_exits=sum(e['positive_count_exit'] for e in subset),raw=str(raw)))
 selection=json.loads(text('selection.json'));priority=[dict(function='strnchr',wk_run=selection['wk_run'],paths=selection['row']['paths_blocked'],cause=selection['row']['cause'],original_admission_gain=0,new_operations=0)]
 # Preparation and final KVM consume the same emitted executable sections.
 def sections(data):
  assert data[:6]==b'\x7fELF\x02\x01';offset=struct.unpack_from('<Q',data,40)[0];size,count,names=struct.unpack_from('<HHH',data,58);hs=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*size) for i in range(count)];h=hs[names];strings=data[h[4]:h[4]+h[5]]
  return {strings[h[0]:].split(b'\0')[0].decode():data[h[4]:h[4]+h[5]] for h in hs if h[1]!=8}
 controls=[];before=raw.parent/'proto-strnchr-return-stores-20261014-preflight'
 for name in ('0','1','2','native'):
  prior=sections(gzip.decompress((before/(name+'.o.gz')).read_bytes()));current=sections(payload(name+'.o'))
  for section in ['.text']+(['syscall'] if name!='native' else []):
   assert prior[section]==current[section];controls.append(dict(object=name,section=section,bytes=len(current[section]),equal=1,before_raw=str(before),after_raw=str(raw)))
 write('code-control.csv',controls)
 attempts=[dict(attempt='preflight',raw=str(before),outcome='Three predecessor stores become two publication stores; all forms emit; no KVM'),dict(attempt='01',raw=str(raw),outcome='Exclude publication-block definitions from eligibility; emitted code unchanged; separate native/BPF KVM passes')]
 write('record-accesses.csv',accesses);write('record-stores.csv',store_rows);write('incoming-cells.csv',incoming)
 for name,data in [('native.csv',native),('cases.csv',cases),('exits.csv',exits),('coverage.csv',coverage),('measurements.csv',measurements),('saved-state.csv',saved),('source-values.csv',definitions),('boundaries.csv',boundaries),('record-audit.csv',state_rows),('priority.csv',priority),('attempts.csv',attempts)]:write(name,data)
 print(json.dumps(dict(original_calls=1004,compiled_comparisons=2008,reads=sum(int(c['reads']) for c in cases),pending_records=sum(pending.values()),completed_records=sum(completed.values()),preserved_empty_resumes_per_form=sum(e['positive_count_exit'] for e in exits),errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()

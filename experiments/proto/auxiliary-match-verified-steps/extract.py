#!/usr/bin/env python3
"""Read the two captured KVM guests and recover exact loop/state boundaries."""
import argparse,csv,gzip,io,json,re
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000;TABLE=512;STRIDE=48;NAME=8192;OTHER=10240

def fixture(r):
 length,n,kind,path=(int(r[k]) for k in ('length','records','kind','path'))
 prefix=bytearray(128 if i%7==4 else 97+i%23 for i in range(length))
 if length>2 and kind!=6:prefix[1]=46;prefix[length//2]=46
 name=bytes(prefix)+(b'' if kind==6 else b'.5.9' if kind==7 else b'.7');dot=name.rfind(b'.');wanted=name if dot<0 else name[:dot];ids=[]
 for i in range(n):
  entry=bytearray(wanted[:39] or b'x')
  if i%3==0 and len(entry)<39:entry+=b'!'
  else:entry[-1]^=32
  selected=(kind==1 and i==0) or (kind==2 and i==n//2) or (kind==3 and i+1==n) or (kind==4 and (i==1 or i+1==n)) or (kind in (5,7) and i+1==n)
  if selected and wanted and len(wanted)<40:entry=bytearray(wanted)
  ids.append(bytes(entry))
 image=bytearray([165])*16384
 def put(off,value,width=8):image[off:off+width]=value.to_bytes(width,'little')
 put(0,BASE+(OTHER if path else NAME));put(80,BASE+NAME if path else 0)
 image[NAME:NAME+len(name)+1]=name+b'\0';image[OTHER:OTHER+20]=b'ignored.alternate.9\0'
 for i,entry in enumerate(ids):
  image[TABLE+i*STRIDE:TABLE+i*STRIDE+40]=entry+b'\0'*(40-len(entry));put(TABLE+i*STRIDE+40,0xbeef0000+i)
 put(TABLE+n*STRIDE,0,1)
 if kind==5:put(TABLE+(n//2)*STRIDE,0,1);ids[n//2:n//2+1]=[b''] if n else []
 visited=[];compared=[];result=0
 if dot>=0:
  for i,entry in enumerate(ids):
   if not entry:break
   visited.append(entry)
   if len(entry)==len(wanted):
    compared.append(entry)
    if entry==wanted:result=BASE+TABLE+i*STRIDE;break
 expected={1:len(name),2:max(0,len(visited)-1),3:sum(map(len,visited)),4:sum(len(wanted)-1 for entry in compared)}
 return image,name,wanted,ids,visited,compared,result,expected

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress(raw.joinpath(name+'.gz').read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,rows):
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert HERE.joinpath(name).stat().st_size<=1000000
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==656 and len(cases)==1312
 rows=[];inputs=[];orders=[];phases=Counter()
 for line,r in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(int(v)==0 for k,v in r.items() if k.endswith('errors')) and r['result']==r['expected']
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(r['id']) and result==int(r['result']) and count==int(r['events']) and len(words)==3+count*3
  image,name,prefix,ids,visited,compared,wanted,expected=fixture(r);assert result==wanted and len(visited)==int(r['visited']) and len(compared)==int(r['comparisons'])
  assert int(r['prefix'])==(len(prefix) if b'.' in name else 0)
  order=[];reads=init=kobj=0;table_reads=0
  for i in range(3,len(words),3):
   off,flags,value=words[i:i+3]
   if not flags:assert off in (1,2,3,4) and value==0;order.append(off);continue
   assert flags in (2,528);width=1 if flags==2 else 8;assert off+width<=len(image) and value==int.from_bytes(image[off:off+width],'little');reads+=1
   if flags==528:assert off in (0,80);init+=off==80;kobj+=off==0
   if TABLE<=off<TABLE+32*STRIDE:table_reads+=1
  assert init==1 and kobj==1-int(r['path'])
  assert Counter(order)==Counter({k:v for k,v in expected.items() if v}) and len(order)==int(r['backedges'])
  if b'.' not in name:assert not table_reads
  phases.update(order);orders.append(order)
  rows.append(dict(id=identity,records=r['records'],length=r['length'],kind=r['kind'],path=r['path'],prefix=r['prefix'],visited=r['visited'],comparisons=r['comparisons'],result=result,reads=reads,events=count,backedges=len(order),init_name_reads=init,kobject_name_reads=kobj,table_reads=table_reads,errors=0,raw=str(raw)))
  inputs.append(dict(id=identity,device_name_hex=name.hex(),parsed_prefix_hex=prefix.hex(),record_names_hex=';'.join(x.hex() for x in ids),raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('errors'))
  q,identity=int(c['quantum']),int(c['id']);assert q in (1,16);order=orders[identity]
  assert int(c['events'])==rows[identity]['events'] and int(c['calls'])==int(c['pending'])+3 and int(c['pending'])==len(order)//q
  counts=Counter(order[q-1::q]);assert all(int(c[f'phase{i}'])==counts[i] for i in range(1,65))
 assert table('compiled/verdict.csv')==[dict(cases='1312',admitted='2',errors='0')]
 measures=[]
 for x in table('compiled/admission.csv'):
  q=int(x['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==4 and size==slots*8 and 'actual_inlined_calls,3' in lines
  if q:
   assert x['rc']=='0' and "('aux_lookup_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   assert (slots,size,remaining,cuts,spills)==(35,280,0,4,29);rejection=''
  else:assert x['rc']=='-7' and 'The sequence of 8193 jumps is too complex.' in log and remaining==4 and cuts==0;rejection='The sequence of 8193 jumps is too complex.'
  selected=[c for c in cases if int(c['quantum'])==q]
  measures.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=size,source_loops=loops,remaining_loops=remaining,cuts=cuts,spills=spills,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),comparisons=len(selected),reads=sum(r['reads'] for r in rows) if q else 0,source_writes=0,events=sum(int(c['events']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));blocker=selection['blocker'];assert blocker['callee']=='auxiliary_match_id' and blocker['functions']==841 and blocker['cause'].startswith('verifier_limit:') and not selection['previous_measured_readmes']
 write('priority.csv',[dict(function=blocker['callee'],wk_run=selection['wk_run'],busybox_paths=blocker['functions'],cause=blocker['cause'],original_admission_gain=0,new_operations=0)])
 ir=read('1.ll');start=ir.index('define i64 @aux_lookup_step(');body=ir[start:ir.index('\n}',start)];fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  if reload:return 'reload word '+str(fields[reload[1]])
  return value
 stores={i:set() for i in range(35)}
 for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 meanings={0:'ID table argument',1:'auxiliary device argument',2:'unused',3:'unused',4:'phase 0 initial / 1..4 resume / 5 complete',5:'returned ID pointer or NULL',6:'captured table pointer',7:'captured device pointer',8:'initial init_name pointer read',9:'conditional kobject name read',10:'updated last-dot pointer',11:'next last-dot-search byte',12:'shifted source signed match_size conversion',13:'source signed match_size extended to i64',14:'next ID strlen byte',15:'current device comparison byte',16:'next remaining comparison count',17:'next ID comparison pointer',18:'next device comparison pointer',19:'next 48-byte ID record',20:'selected device name PHI',21:'last-dot-search cursor PHI',22:'last dot PHI (initially NULL)',23:'selected ID PHI across nested helpers',24:'ID strlen cursor PHI',25:'remaining comparison count PHI',26:'ID comparison cursor PHI',27:'device comparison cursor PHI',28:'returned ID or NULL PHI',29:'selected device name reload across helpers',30:'selected ID reload across helpers',31:'strlen cursor reload',32:'device comparison cursor reload',33:'ID comparison cursor reload',34:'comparison count reload'}
 write('saved-state.csv',[dict(word=i,byte_offset=i*8,meaning=meanings[i],stored_values='; '.join(sorted(stores[i])),stored_definitions='; '.join(v+' = '+definitions[v] for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(35)])
 edges=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];native_edges=[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')];assert edges==native_edges and len(edges)==4
 headers={int(n):h for n,h in re.findall(r'^phase,(\d+),([^\n]+)',read('shape-1.log'),re.M)};boundaries=[];purposes=['last-dot search','ID table scan','selected ID strlen','prefix strncmp']
 for n,latch,header in edges:
  phase=int(n);assert headers[phase]==header;block=body.split(header+':',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',block)]
  boundaries.append(dict(phase=phase,latch=latch,header=header,fixture_edge_block='source.edge.'+n,purpose=purposes[phase-1],header_loaded_words=';'.join(map(str,loaded)),native_edges=phases[phase],single_step_pending=sum(int(c[f'phase{phase}']) for c in cases if c['quantum']=='1'),resumption='reload saved header PHIs; retain device-name and selected ID; no replay of prefix parsing or completed helper',raw=str(raw)))
  assert boundaries[-1]['native_edges']==boundaries[-1]['single_step_pending'] and phases[phase]>0
 coverage=[]
 categories=[('init_name',lambda r:r['path']=='1'),('kobject_fallback',lambda r:r['path']=='0'),('no_dot',lambda r:r['kind']=='6'),('extra_dot_suffix',lambda r:r['kind']=='7'),('zero_records',lambda r:r['records']=='0'),('first_match',lambda r:r['kind']=='1'),('middle_match',lambda r:r['kind']=='2'),('last_match',lambda r:r['kind']=='3'),('duplicates',lambda r:r['kind']=='4' and int(r['records'])>=5),('early_terminator',lambda r:r['kind']=='5'),('prefix_too_long_for_ID',lambda r:int(r['prefix'])>=40),('long_device_name',lambda r:r['length']=='1023'),('positive_result',lambda r:r['result']!=0),('null_result',lambda r:r['result']==0)]
 for label,pred in categories:
  selected=[r for r in rows if pred(r)];assert selected
  coverage.append(dict(category=label,original_calls=len(selected),compiled_comparisons=len(selected)*2,reads=sum(r['reads'] for r in selected),backedges=sum(r['backedges'] for r in selected),positive_results=sum(bool(r['result']) for r in selected),errors=0,raw=str(raw)))
 write('boundaries.csv',boundaries);write('coverage.csv',coverage);write('native.csv',rows);write('inputs.csv',inputs);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]);write('measurements.csv',measures)
 write('attempts.csv',[dict(stage='focused preflight',raw='results/proto-auxiliary-match-20261014-preflight/',outcome='four-body extraction and canonical layouts; host LLVM diagnostics only; no KVM'),dict(stage='first separate KVM pair',raw=str(raw),outcome='656 original native calls and 1312 compiled comparisons pass; unsplit jump rejection; independently verified step/group; no earlier failed guest')])
 print(json.dumps(dict(original_calls=len(native),compiled_comparisons=len(cases),reads=sum(r['reads'] for r in rows)*2,source_backedges=sum(r['backedges'] for r in rows),phases=dict(phases),errors=0,measurements=measures),indent=2))
if __name__=='__main__':main()

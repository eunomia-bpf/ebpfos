#!/usr/bin/env python3
"""Audit captured KVM reads, short circuits and source edges independently."""
import argparse,csv,gzip,io,json,re
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent;BASE=0x100000000
FIELDS=[(7,0),(42,4),(23,8),(12,12),(11,16),(68,24),(69,32),(31,44),(33,48),(59,172),(60,176),(56,180),(57,184),(55,188),(54,192)]

def fixture(row):
 main,n,mode,hit,profile,query,reverse=(int(row[k]) for k in ('main_count','extensions','array_mode','hit','battery_profile','query','reversed'));image=bytearray([165])*65536
 def put(off,value,width=8):image[off:off+width]=(value%(1<<(8*width))).to_bytes(width,'little')
 def physical(order):return n-1-order if reverse else order
 def length(i):return 0 if mode==0 else 63 if mode==3 else (0,1,3,8,31,63)[i%6]
 put(0,BASE+1024);put(648,BASE+2048 if profile else 0);put(1056,main);put(1048,BASE+(16384 if main else 69632))
 for j in range(main):put(16384+j*4,0x70000000+j,4)
 if main and hit in (1,2,3,7):put(16384+4*(main//2 if hit==2 else main-1 if hit==3 else 0),query,4)
 for i,(q,off) in enumerate(FIELDS):
  value=0 if profile==1 else -1 if profile==2 else -2**31 if profile==3 else 2**31-1 if profile==4 else (0,-1,-2**31,2**31-1,1)[i%5];put(2048+off,value,4)
 put(688,BASE+4096+physical(0)*40 if n else BASE+688);put(696,BASE+4096+physical(n-1)*40 if n else BASE+688)
 eligible=[physical(order) for order in range(n) if length(physical(order))]
 for order in range(n):
  i=physical(order);node=4096+i*40;ext=8192+i*64
  put(node,BASE+4096+physical(order+1)*40 if order+1<n else BASE+688);put(node+8,BASE+4096+physical(order-1)*40 if order else BASE+688);put(node+16,BASE+ext);put(ext+16,BASE+(24576+i*512 if length(i) else 69632));put(ext+24,length(i))
  for j in range(length(i)):put(24576+i*512+j*4,0x71000000+i*131+j,4)
 if eligible and hit>=4:
  pick=0 if hit==4 else len(eligible)//2 if hit==5 else len(eligible)-1;i=eligible[pick];put(24576+i*512+4*(length(i)-1),query,4)
  if hit==7:i=eligible[0];put(24576+i*512,query,4)
 trace=[]
 def read(off,width=8,pointer=False):
  value=int.from_bytes(image[off:off+width],'little');trace.append((off,(width<<1)|(512 if pointer else 0),value));return value
 def edge(phase):trace.append((phase,0,0))
 d=read(0,pointer=True)-BASE;count=read(d+32);main_reads=visited=extension_reads=battery_reads=0;array_counts=[]
 if count:
  array=read(d+24,pointer=True)-BASE
  for j in range(count):
   main_reads+=1
   if read(array+j*4,4)==query%2**32:return image,trace,1,1,main_reads,visited,extension_reads,battery_reads,array_counts
   if j+1<count:edge(1)
 info=read(648,pointer=True)
 if info and query in dict(FIELDS):
  battery_reads=1;off=dict(FIELDS)[query];value=read(info-BASE+off,4);signed=value if value<2**31 else value-2**32
  allows=value!=0 if query==7 else signed>-2**31 if query in (59,56,55) else signed<2**31-1 if query in (60,57,54) else signed>=0
  if allows:return image,trace,1,2,main_reads,visited,extension_reads,battery_reads,array_counts
 node=read(688,pointer=True)-BASE
 while node!=688:
  visited+=1;ext=read(node+16,pointer=True)-BASE;count=read(ext+24);scanned=0
  if count:
   array=read(ext+16,pointer=True)-BASE
   for j in range(count):
    extension_reads+=1;scanned+=1
    if read(array+j*4,4)==query%2**32:
     array_counts.append(scanned);return image,trace,1,3,main_reads,visited,extension_reads,battery_reads,array_counts
    if j+1<count:edge(3)
  array_counts.append(scanned);node=read(node,pointer=True)-BASE
  if node!=688:edge(2)
 return image,trace,0,0,main_reads,visited,extension_reads,battery_reads,array_counts

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress(raw.joinpath(name+'.gz').read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,rows):
  with HERE.joinpath(name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert HERE.joinpath(name).stat().st_size<=1000000
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==1102 and len(cases)==2204
 rows=[];orders=[];phases=Counter()
 for line,row in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(int(v)==0 for k,v in row.items() if k.endswith('errors')) and row['result']==row['expected']
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(row['id']) and result==int(row['result']) and count==int(row['events']) and len(words)==3+count*3
  image,expected,wanted,stage,main_reads,visited,extension_reads,battery_reads,scans=fixture(row);trace=[tuple(words[i:i+3]) for i in range(3,len(words),3)]
  assert trace==expected and result==wanted and stage==int(row['stage'])
  assert (main_reads,visited,extension_reads,battery_reads)==tuple(int(row[k]) for k in ('main_reads','visited','extension_reads','battery_reads'))
  order=[off for off,flags,value in trace if not flags];counts=Counter(order);assert len(order)==int(row['backedges'])
  assert counts==Counter({k:v for k,v in {1:max(0,main_reads-1),2:max(0,visited-1),3:sum(max(0,v-1) for v in scans)}.items() if v})
  for off,flags,value in trace:
   if flags:assert flags in (8,16,528) and off+(4 if flags==8 else 8)<=len(image) and value==int.from_bytes(image[off:off+(4 if flags==8 else 8)],'little')
  phases.update(order);orders.append(order);reads=count-len(order)
  rows.append(dict(id=identity,main_count=row['main_count'],extensions=row['extensions'],array_mode=row['array_mode'],hit=row['hit'],battery_profile=row['battery_profile'],query=row['query'],reversed=row['reversed'],stage=stage,main_reads=main_reads,visited_extensions=visited,extension_reads=extension_reads,battery_reads=battery_reads,extension_scan_reads=';'.join(map(str,scans)),result=result,reads=reads,events=count,backedges=len(order),errors=0,raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('errors'))
  q,identity=int(c['quantum']),int(c['id']);assert q in (1,16);order=orders[identity];assert int(c['events'])==rows[identity]['events'] and int(c['calls'])==int(c['pending'])+3 and int(c['pending'])==len(order)//q
  counts=Counter(order[q-1::q]);assert all(int(c[f'phase{i}'])==counts[i] for i in range(1,65))
 assert table('compiled/verdict.csv')==[dict(cases='2204',admitted='2',errors='0')]
 measures=[]
 for x in table('compiled/admission.csv'):
  q=int(x['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==3 and size==slots*8 and 'actual_inlined_calls,1' in lines
  if q:
   assert x['rc']=='0' and "('power_property_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   assert (slots,size,remaining,cuts,spills)==(47,376,0,3,41);rejection=''
  else:assert x['rc']=='-7' and 'The sequence of 8193 jumps is too complex.' in log and remaining==3 and cuts==0;rejection='The sequence of 8193 jumps is too complex.'
  selected=[c for c in cases if int(c['quantum'])==q]
  measures.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=size,source_loops=loops,remaining_loops=remaining,cuts=cuts,spills=spills,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),comparisons=len(selected),reads=sum(r['reads'] for r in rows) if q else 0,source_writes=0,events=sum(int(c['events']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));blocker=selection['blocker'];assert blocker['callee']=='power_supply_has_property' and blocker['functions']==841 and blocker['cause'].startswith('verifier_limit:') and not selection['previous_measured_readmes']
 write('priority.csv',[dict(function=blocker['callee'],wk_run=selection['wk_run'],busybox_paths=blocker['functions'],cause=blocker['cause'],original_admission_gain=0,new_operations=0)])
 ir=read('1.ll');a=ir.index('define i64 @power_property_step(');body=ir[a:ir.index('\n}',a)];fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 def origin(v):
  if not v.startswith('%'):return v
  d=definitions[v];m=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',d)
  if m:return origin(m[1])
  m=re.match(r'load i64, ptr (%state\.slot\w*)',d)
  return 'reload word '+str(fields[m[1]]) if m else v
 stores={i:set() for i in range(47)}
 for v,f in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[f]].add(origin(v))
 meanings={0:'power-supply argument',1:'query property argument bits',2:'unused',3:'unused',4:'phase 0 initial / 1..3 resume / 4 complete',5:'source boolean result',6:'captured power-supply pointer',7:'captured i32 query bits',8:'selected descriptor',9:'sampled i64 descriptor count',10:'sampled descriptor array pointer',11:'incremented i32 main index',12:'sign-extended next main index',13:'source battery-info pointer',29:'extension-list head address',30:'initial extension link',31:'selected extension pointer read at outer header',32:'sampled i64 extension count',33:'sampled extension array pointer',34:'incremented i32 extension-array index',35:'sign-extended next extension-array index',36:'next registration link',37:'main signed i64 address-index PHI',38:'main i32 loop-counter PHI',39:'battery predicate return PHI',40:'registration cursor PHI',41:'extension signed i64 address-index PHI',42:'extension i32 loop-counter PHI',43:'source boolean return PHI',44:'main i32 counter reload',45:'selected registration reload preserved across inner cuts',46:'extension i32 counter reload'}
 for i,(q,off) in enumerate(FIELDS):meanings[14+i]=f'battery predicate for property {q}, source field offset {off}'
 write('saved-state.csv',[dict(word=i,byte_offset=i*8,meaning=meanings[i],stored_values='; '.join(sorted(stores[i])),stored_definitions='; '.join(v+' = '+definitions[v] for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(47)])
 edges=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];assert edges==[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')] and len(edges)==3
 headers={int(n):h for n,h in re.findall(r'^phase,(\d+),([^\n]+)',read('shape-1.log'),re.M)};boundaries=[];purposes=['main property array','extension registration list','selected extension property array']
 for n,latch,header in edges:
  phase=int(n);assert headers[phase]==header;block=body.split(header+':',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',block)]
  pending=sum(int(c[f'phase{phase}']) for c in cases if c['quantum']=='1');assert pending==phases[phase] and pending>0
  boundaries.append(dict(phase=phase,latch=latch,header=header,fixture_edge_block='source.edge.'+n,purpose=purposes[phase-1],header_loaded_words=';'.join(map(str,loaded)),native_edges=phases[phase],single_step_pending=pending,resumption='reload header PHIs and sampled array/count; retain current registration across inner cuts; preserve stage priority',raw=str(raw)))
 coverage=[]
 for label,pred in [('main_match',lambda r:r['stage']==1),('battery_match',lambda r:r['stage']==2),('extension_match',lambda r:r['stage']==3),('no_match',lambda r:r['stage']==0),('empty_main',lambda r:r['main_count']=='0'),('empty_extension_list',lambda r:r['extensions']=='0'),('empty_extension_arrays',lambda r:r['array_mode']=='0'),('mixed_array_sizes',lambda r:r['array_mode']=='2'),('reversed_extension_list',lambda r:r['reversed']=='1'),('duplicate_stage_matches',lambda r:r['hit']=='7'),('null_battery',lambda r:r['battery_profile']=='0'),('zero_battery_fields',lambda r:r['battery_profile']=='1'),('negative_battery_fields',lambda r:r['battery_profile']=='2'),('minimum_battery_fields',lambda r:r['battery_profile']=='3'),('maximum_battery_fields',lambda r:r['battery_profile']=='4'),('mixed_battery_fields',lambda r:r['battery_profile']=='5'),('negative_query',lambda r:int(r['query'])<0),('large_main',lambda r:r['main_count']=='255')]:
  subset=[r for r in rows if pred(r)];assert subset
  coverage.append(dict(category=label,original_calls=len(subset),compiled_comparisons=len(subset)*2,reads=sum(r['reads'] for r in subset),backedges=sum(r['backedges'] for r in subset),errors=0,raw=str(raw)))
 battery=[]
 for q,off in FIELDS:
  subset=[r for r in rows if int(r['query'])==q and r['battery_reads']];assert len(subset)==10 and {r['battery_profile'] for r in subset}==set(map(str,range(1,6)))
  battery.append(dict(property=q,field_offset=off,predicate='nonzero unsigned' if q==7 else 'signed greater than INT_MIN' if q in (59,56,55) else 'signed less than INT_MAX' if q in (60,57,54) else 'signed nonnegative',observed_reads=len(subset),battery_matches=sum(r['stage']==2 for r in subset),source_defined_profiles=5,errors=0,raw=str(raw)))
 write('boundaries.csv',boundaries);write('battery.csv',battery);write('coverage.csv',coverage);write('native.csv',rows);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]);write('measurements.csv',measures)
 write('attempts.csv',[dict(stage='focused preflight',raw='results/proto-power-property-20261014-preflight/',outcome='three-name selection reduced to actual two-body closure; extension checker already inlined; host layout diagnostics only; no KVM'),dict(stage='first separate KVM pair',raw=str(raw),outcome='1102 original native calls and 2204 compiled comparisons pass; unsplit jump rejection; independently verified step/group; no earlier failed guest')])
 print(json.dumps(dict(original_calls=len(native),compiled_comparisons=len(cases),reads=sum(r['reads'] for r in rows)*2,source_backedges=sum(r['backedges'] for r in rows),phases=dict(phases),errors=0,measurements=measures),indent=2))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Audit source literals, prioritized classification and all ordered KVM events."""
import argparse,csv,gzip,io,json,re
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
CORE=[b'',b'int',b'char',b'notchar',b'char *',b'const char *',b'char **',b' const char *',b'const char * ',b'char[16]',b'int[16]',b'char[]',b'unsigned char[3]',b'__data_loc char[]',b'__data_loc cpumask_t',b'__data_loc int',b'__data_loc char cpumask_t',b'__rel_loc char[]',b'__rel_loc cpumask_t',b'__data_loc __rel_loc char',b'__rel_loc __data_loc cpumask_t',b'__data_loc int __rel_loc long',b'__data_lod char[]',b'__rel_lod char[]',b'__data_loX __rel_loX cpumask_X[',b'__data_loc z __rel_loc z[',b'const char * suffix',b'prefix char *',b'CHAR[16]',b'char[cpumask_t]',b'__data_loccpumask_t',b'__rel_locchar']
SITES=[(1,'data marker','__data_loc'),(6,'character after data marker','char'),(11,'CPU mask after data marker','cpumask_t'),(16,'relative marker','__rel_loc'),(21,'character after relative marker','char'),(27,'character after bracket','char')]
WORD_PHASES={4,9,14,19,24,30}

def fixture(row,literals):
 kind,pad,repeats=(int(row[k]) for k in ('kind','padding','repeats'))
 if kind<32:
  padding=bytes(128 if i%5==3 else 126 for i in range(pad));value=padding+CORE[kind]+padding
 else:
  value=[b'__data_loX',b'__rel_loX',b'cpumask_X',b'chaX'][kind-32]*repeats+[b' __data_loc char',b' __rel_loc char',b' __data_loc cpumask_t',b' char[3]'][kind-32]
 assert len(value)==int(row['length']);image=bytearray([165])*16384
 for off,data in literals:image[off:off+len(data)]=data
 image[4096:4096+len(value)+1]=value+b'\0';trace=[];calls=[];word_equal=word_fallback=0
 locations={data[:-1].decode():off for off,data in literals}
 def read(off,width=1):
  v=int.from_bytes(image[off:off+width],'little');trace.append((off,width<<1,v));return v
 def edge(phase):trace.append((phase,0,0))
 def length(off,phase):
  n=0
  while read(off+n):n+=1;edge(phase)
  return n
 def compare(a,b,n,phase):
  nonlocal word_equal,word_fallback
  while n>7:
   x,y=read(a,8),read(b,8)
   if x!=y:word_fallback+=1;break
   word_equal+=1;a+=8;b+=8;n-=8
   if n>7:edge(phase+3)
  while n:
   x,y=read(a),read(b)
   if x!=y:return False
   a+=1;b+=1;n-=1
   if n:edge(phase+4)
  return True
 def search(token,phase):
  off=locations[token];calls.append(token+'@'+str(phase));needle=length(off,phase);hay=length(4096,phase+1);window=4096
  while hay>=needle:
   if compare(window,off,needle,phase):return True
   hay-=1;window+=1
   if hay>=needle:edge(phase+2)
  return False
 def bracket():
  calls.append('[@26');off=4096;v=read(off)
  if v==91:return True
  while v:
   off+=1;v=read(off)
   if v==91:return True
   edge(26)
  return False
 def exact(token,phase):
  calls.append(token+'@'+str(phase));a=4096;b=locations[token]
  while True:
   x,y=read(a),read(b)
   if x!=y:return False
   if not x:return True
   a+=1;b+=1;edge(phase)
 if search('__data_loc',1):
  if search('char',6):return image,trace,2,value,calls,word_equal,word_fallback
  if search('cpumask_t',11):return image,trace,6,value,calls,word_equal,word_fallback
 if search('__rel_loc',16) and search('char',21):return image,trace,3,value,calls,word_equal,word_fallback
 if bracket() and search('char',27):return image,trace,1,value,calls,word_equal,word_fallback
 if exact('char *',32) or exact('const char *',33):return image,trace,4,value,calls,word_equal,word_fallback
 return image,trace,0,value,calls,word_equal,word_fallback

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress(raw.joinpath(name+'.gz').read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,rows):
  with HERE.joinpath(name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert HERE.joinpath(name).stat().st_size<=1000000
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 literal_rows=[l.split(',') for l in read('literals.csv').splitlines()];assert len(literal_rows)==6
 literals=[(int(l[2]),bytes.fromhex(l[3])) for l in literal_rows];assert {data for off,data in literals}=={x+b'\0' for x in (b'__data_loc',b'cpumask_t',b'__rel_loc',b'char *',b'char',b'const char *')}
 for q in (0,1,16):assert [l for l in read(f'shape-{q}.log').splitlines() if l.startswith('literal,')]==read('literals.csv').splitlines()
 write('literals.csv',[dict(global_name=l[1],input_offset=int(l[2]),bytes_including_nul=len(bytes.fromhex(l[3])),bytes_hex=l[3],immutable_during_source_call=1,raw=str(raw)) for l in literal_rows])
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==212 and len(cases)==424
 rows=[];orders=[];phases=Counter();inputs=[]
 for line,row in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(int(v)==0 for k,v in row.items() if k.endswith('errors')) and row['result']==row['expected']
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(row['id']) and result==int(row['result']) and count==int(row['events']) and len(words)==3+count*3
  image,expected,wanted,value,calls,equal,fallback=fixture(row,literals);trace=[tuple(words[i:i+3]) for i in range(3,len(words),3)];assert trace==expected and result==wanted
  order=[off for off,flags,v in trace if not flags];assert len(order)==int(row['backedges']) and all(p not in WORD_PHASES for p in order)
  for off,flags,v in trace:
   if flags:assert flags in (2,16) and off+(flags>>1)<=len(image) and v==int.from_bytes(image[off:off+(flags>>1)],'little')
  phases.update(order);orders.append(order)
  rows.append(dict(id=identity,kind=row['kind'],padding=row['padding'],repeats=row['repeats'],length=row['length'],result=result,search_sequence=';'.join(calls),equal_word_prefixes=equal,unequal_word_fallbacks=fallback,reads=count-len(order),word_reads=sum(flags==16 for off,flags,v in trace),events=count,backedges=len(order),errors=0,raw=str(raw)))
  inputs.append(dict(id=identity,type_bytes_hex=value.hex(),raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('errors'))
  q,identity=int(c['quantum']),int(c['id']);assert q in (1,16);order=orders[identity];assert int(c['events'])==rows[identity]['events'] and int(c['calls'])==int(c['pending'])+3 and int(c['pending'])==len(order)//q
  counts=Counter(order[q-1::q]);assert all(int(c[f'phase{i}'])==counts[i] for i in range(1,65))
 assert table('compiled/verdict.csv')==[dict(cases='424',admitted='2',errors='0')]
 measures=[]
 for x in table('compiled/admission.csv'):
  q=int(x['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==33 and size==slots*8 and 'actual_inlined_calls,15' in lines
  if q:
   assert x['rc']=='0' and "('filter_type_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   assert (slots,size,remaining,cuts,spills)==(284,2272,0,33,278);rejection=''
  else:assert x['rc']=='-7' and 'The sequence of 8193 jumps is too complex.' in log and remaining==33 and cuts==0;rejection='The sequence of 8193 jumps is too complex.'
  selected=[c for c in cases if int(c['quantum'])==q]
  measures.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=size,source_loops=loops,remaining_loops=remaining,cuts=cuts,spills=spills,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),comparisons=len(selected),reads=sum(r['reads'] for r in rows) if q else 0,source_writes=0,events=sum(int(c['events']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));blocker=selection['blocker'];assert blocker['callee']=='filter_assign_type' and blocker['functions']==841 and blocker['state']=='not_checked' and blocker['cause'].startswith('verifier_limit:') and not selection['previous_measured_readmes']
 write('priority.csv',[dict(function=blocker['callee'],wk_run=selection['wk_run'],busybox_paths=blocker['functions'],wk_state=blocker['state'],cause=blocker['cause'],original_admission_gain=0,new_operations=0)])
 ir=read('1.ll');a=ir.index('define i64 @filter_type_step(');body=ir[a:ir.index('\n}',a)];fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 def origin(v):
  if not v.startswith('%'):return v
  d=definitions[v];m=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',d)
  if m:return origin(m[1])
  m=re.match(r'load i64, ptr (%state\.slot\w*)',d)
  return 'reload word '+str(fields[m[1]]) if m else v
 stores={i:set() for i in range(284)}
 for v,f in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[f]].add(origin(v))
 meanings={0:'type-string argument',1:'unused',2:'unused',3:'unused',4:'phase 0 initial / 1..33 resume / 34 complete',5:'source classification enum',6:'captured type-string pointer'}
 for site,needle_len,needle_cursor,type_cursor,outer,word,byte in [('data marker',9,109,110,111,113,122),('character after data',24,126,127,128,130,139),('CPU mask after data',39,143,144,145,147,156),('relative marker',54,160,161,162,164,173),('character after relative',69,177,178,179,181,190),('character after bracket',87,197,198,199,201,210)]:
  meanings.update({needle_len:site+' captured literal length',needle_cursor:site+' literal length cursor PHI',type_cursor:site+' type length cursor PHI',outer:site+' remaining candidate length PHI',outer+1:site+' selected candidate window PHI',word:site+' wide comparison type cursor PHI',word+1:site+' wide comparison literal cursor PHI',word+2:site+' wide comparison remaining bytes PHI',byte:site+' byte comparison remaining count PHI',byte+1:site+' byte comparison type cursor PHI',byte+2:site+' byte comparison literal cursor PHI'})
 meanings.update({194:'bracket scan prefetched byte PHI',195:'bracket scan cursor PHI',214:'exact char-pointer type cursor PHI',215:'exact char-pointer literal cursor PHI',216:'exact const-char-pointer type cursor PHI',217:'exact const-char-pointer literal cursor PHI'})
 write('saved-state.csv',[dict(word=i,byte_offset=i*8,meaning=meanings.get(i,'source SSA/PHI or duplicate reload; exact definitions below'),stored_values='; '.join(sorted(stores[i])),stored_definitions='; '.join(v+' = '+definitions[v] for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(284)])
 edges=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];assert edges==[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')] and len(edges)==33
 headers={int(n):h for n,h in re.findall(r'^phase,(\d+),([^\n]+)',read('shape-1.log'),re.M)};boundaries=[]
 for n,latch,header in edges:
  phase=int(n);assert headers[phase]==header;block=body.split(header+':',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',block)];pending=sum(int(c[f'phase{phase}']) for c in cases if c['quantum']=='1');assert pending==phases[phase]
  if phase==26:site,loop='bracket test','character scan'
  elif phase in (32,33):site,loop=('exact char pointer' if phase==32 else 'exact const char pointer'),'string comparison'
  else:
   base,site,token=next(x for x in SITES if x[0]<=phase<x[0]+5);loop=['literal length','type length','candidate windows','equal 8-byte chunks','byte comparison'][phase-base]
  boundaries.append(dict(phase=phase,site=site,loop=loop,latch=latch,header=header,fixture_edge_block='source.edge.'+n,header_loaded_words=';'.join(map(str,loaded)),native_edges=phases[phase],single_step_pending=pending,resumption='reload saved header PHIs; keep needle length and candidate window across nested comparisons; do not replay earlier classification tests',raw=str(raw)))
 assert {r['phase'] for r in boundaries if not r['native_edges']}==WORD_PHASES
 write('boundaries.csv',boundaries)
 coverage=[]
 for label,pred in [('other',lambda r:r['result']==0),('static_string',lambda r:r['result']==1),('dynamic_string',lambda r:r['result']==2),('relative_dynamic_string',lambda r:r['result']==3),('pointer_string',lambda r:r['result']==4),('cpu_mask',lambda r:r['result']==6),('padded',lambda r:int(r['padding'])>0),('long_padding',lambda r:r['padding']=='255'),('repeated_near_matches',lambda r:int(r['repeats'])>0),('equal_word_then_tail',lambda r:r['equal_word_prefixes']>0),('unequal_word_then_bytes',lambda r:r['unequal_word_fallbacks']>0)]:
  subset=[r for r in rows if pred(r)];assert subset;coverage.append(dict(category=label,original_calls=len(subset),compiled_comparisons=len(subset)*2,reads=sum(r['reads'] for r in subset),backedges=sum(r['backedges'] for r in subset),errors=0,raw=str(raw)))
 write('coverage.csv',coverage);write('native.csv',rows);write('inputs.csv',inputs);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]);write('measurements.csv',measures)
 attempts=[dict(stage='preflight',raw='results/proto-filter-type-20261014-preflight/',outcome='six names narrowed to five actual bodies; strlen already inlined; literals and 33 source edges extracted; host diagnostics only'),dict(stage='host build refusal',raw='results/proto-filter-type-20261014-01/',outcome='unused controller getter rejected by -Werror; no guest; getter removed'),dict(stage='native trace overflow',raw='results/proto-filter-type-20261014-02/',outcome='212 original results agree; one observed clone exceeds 16384 events by 771; native rc3; compiled guest not run; no complete-trace credit'),dict(stage='complete separate pair',raw=str(raw),outcome='20000 diagnostic events hold maximum 17155; 212 original and 424 compiled comparisons pass; unchanged checker limits')]
 if raw.joinpath('extract-failure.log.gz').exists():attempts.append(dict(stage='initial report',raw=str(raw),outcome='report places bracket marker before prefetched read; actual IR carries that read through header PHI; corrected report audits same complete outputs; no executable or guest change'))
 write('attempts.csv',attempts)
 print(json.dumps(dict(original_calls=len(native),compiled_comparisons=len(cases),reads=sum(r['reads'] for r in rows)*2,source_backedges=sum(r['backedges'] for r in rows),phases=dict(phases),equal_word_prefixes=sum(r['equal_word_prefixes'] for r in rows),unequal_word_fallbacks=sum(r['unequal_word_fallbacks'] for r in rows),errors=0,measurements=measures),indent=2))
if __name__=='__main__':main()

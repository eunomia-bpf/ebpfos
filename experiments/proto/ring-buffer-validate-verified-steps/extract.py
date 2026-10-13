#!/usr/bin/env python3
"""Audit the two KVM streams; report source edges without changing IR."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000
HEAD=608

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==2304 and len(cases)==4608
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('model_errors','trace_errors','access_errors','errors')) and n['result']==n['expected']
  words=list(map(int,line.split()));identity,result,count=words[:3]
  assert identity==int(n['id']) and result==int(n['result']) and count==int(n['events']) and len(words)==3+count*3
  trace=[words[i:i+3] for i in range(3,len(words),3)];cursor=0
  def take(off,flags):
   nonlocal cursor
   x=trace[cursor];cursor+=1;assert x[:2]==[off,flags],(identity,cursor,x,off,flags);return x[2]
  mask=(1<<64)-1;commit=take(264,16);assert commit==int(n['commit']);tail=commit&0xffffffff
  if tail&0x80000000:tail-=1<<32
  records=backedges=data=padding=extend=absolute=restored=rollover=length_reads=0;stop=0;events=0;offset=0;ts=0;answer=0
  if tail>0:ts=take(256,16);assert ts==int(n['initial_time'])
  while offset<tail:
   off=272+offset;header=take(off,8);kind=header&31
   if kind==29:
    if header==29:length=0xffffffff
    else:length=(take(off+4,8)+4)&0xffffffff;length_reads+=1
   elif kind>=30:length=8
   elif not kind:length=(take(off+4,8)+4)&0xffffffff;length_reads+=1
   else:length=4*kind+4
   if length&0x80000000:length-=1<<32
   if length<=0 or length>tail-offset:answer=0xffffffff;stop=1 if length<=0 else 2;break
   assert take(off,8)==header;records+=1;delta=header>>5
   if kind==30:
    extend+=1;ts=(ts+(take(off+4,8)<<27)+delta)&mask
   elif kind==31:
    absolute+=1;value=(take(off+4,8)<<27)|delta
    if ts&0xf800000000000000:
     restored+=1;value|=ts&0xf800000000000000
     if value<ts:value=(value+(1<<59))&mask;rollover+=1
    if value<ts:answer=0xffffffff;stop=3;break
    ts=value
   elif kind==29 and delta==1:padding+=1
   else:data+=1;events+=1;ts=(ts+delta)&mask
   offset+=length
   if offset<tail:backedges+=1
   else:answer=events
  assert cursor==count and answer==result and backedges==int(n['backedges']) and records==int(n['accepted_records']) and stop==int(n['stop'])
  assert not any(x[1]&256 for x in trace)
  edges.append(dict(id=identity,records=n['records'],pattern=n['pattern'],tail_mode=n['tail_mode'],seed=n['seed'],commit=commit,
   initial_time=n['initial_time'],parsed_records=records,backedges=backedges,data=data,padding=padding,time_extend=extend,time_stamp=absolute,
   high_bits_restored=restored,time_rollover=rollover,length_reads=length_reads,stop=stop,result=result,events=count,raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])]
  assert c['events']==n['events'] and int(c['calls'])==int(c['pending'])+3
  assert int(c['pending'])==e['backedges']//int(c['quantum']) and c['phase1']==c['pending']
  assert all(c[f'phase{i}']=='0' for i in range(2,9))
 assert table('compiled/verdict.csv')==[{'cases':'4608','admitted':'2','errors':'0'}]
 measurements=[]
 for x in table('compiled/admission.csv'):
  q=int(x['quantum']);log=read(f'compiled/{q}-verifier.log')
  work,limit,maximum,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('rb_validate_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(x['rc'])<0;rejection=next(line.strip() for line in log.splitlines() if 'too complex' in line or 'infinite loop detected' in line)
  lines=read(f'shape-{q}.log').splitlines();assert 'source_edge,rb_validate_buffer.bb.12,rb_validate_buffer.bb.2' in lines
  k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','))
  assert loops==1 and record==slots*8 and (remaining,cuts)==((0,1) if q else (1,0))
  if q:assert (slots,record,spills)==(39,312,33) and 'phase,1,rb_validate_buffer.bb.2' in lines
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(2304 if q else 0)
  measurements.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],
   record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,
   peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),
   cases=len(selected),events=sum(int(c['events']) for c in selected),writes=0,pending=sum(int(c['pending']) for c in selected),
   maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));blocker=selection['blocker']
 assert blocker['callee']=='rb_validate_buffer' and blocker['functions']==841 and not selection['previous_measured_readmes']
 assert blocker['cause'].startswith('loop_bound:') and not selection['per_function']['admitted']
 priority=[dict(function=blocker['callee'],wk_run=selection['wk_run'],busybox_paths=blocker['functions'],cause=blocker['cause'],
  original_admission_gain=0,new_operations=0)]
 boundaries=[dict(phase=1,latch='rb_validate_buffer.bb.12',header='rb_validate_buffer.bb.2',condition='next offset is less than sampled signed tail',
  saved_tail_word=7,saved_data_word=9,saved_offset_word=26,saved_count_word=27,saved_timestamp_word=28,conservative_words=39,record_bytes=312,
  native_backedges=sum(e['backedges'] for e in edges),compiled_pending=sum(int(c['pending']) for c in cases if c['quantum']=='1'),
  resumption='read length helper header at saved data base plus saved offset; keep sampled tail and timestamp state',raw=str(raw))]
 ir=read('1.ll');start=ir.index('define i64 @rb_validate_step(');body=ir[start:ir.index('\n}',start)]
 fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
 definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  if reload:return 'reload word '+str(fields[reload[1]])
  return value
 stores={i:set() for i in range(39)}
 for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 meanings={0:'page argument',1:'unused',2:'unused',3:'unused',4:'phase 0 initial / 1 saved loop header / 2 complete',5:'source i32 result zero extended; 0xffffffff means -1',
  6:'captured page pointer',7:'sampled commit truncated to 32-bit signed tail',8:'initial page timestamp',9:'page data base address',10:'current record address',
  11:'header sampled by length helper',12:'length helper type_len',13:'padding length',14:'small data payload length',15:'variable data payload length',16:'data total length',
  17:'second header read after length checks',18:'timestamp after time extension',19:'absolute low 59 bits',20:'previous timestamp high 5 bits',21:'absolute timestamp with restored high bits',
  22:'absolute timestamp after high-bit rollover',23:'data event count increment',24:'timestamp after data delta',25:'next record offset',26:'record offset PHI',27:'event count PHI',
  28:'full timestamp PHI',29:'length helper payload PHI',30:'length helper result PHI',31:'corrected absolute timestamp PHI',32:'timestamp after record PHI',33:'event count after record PHI',
  34:'source result PHI',35:'cross-block timestamp PHI reload',36:'cross-block count PHI reload',37:'cross-block offset PHI reload',38:'cross-block length PHI reload'}
 saved=[dict(word=i,byte_offset=i*8,meaning=meanings[i],stored_values='; '.join(sorted(stores[i])),raw=str(raw)) for i in range(39)]
 assert 'reload word 25' in stores[26] and 'reload word 33' in stores[27] and 'reload word 32' in stores[28]
 coverage=[]
 for pattern in range(16):
  subset=[e for e in edges if int(e['pattern'])==pattern]
  coverage.append(dict(pattern=pattern,original_calls=len(subset),compiled_comparisons=len(subset)*2,
   parsed_records=sum(e['parsed_records'] for e in subset),backedges=sum(e['backedges'] for e in subset),data=sum(e['data'] for e in subset),padding=sum(e['padding'] for e in subset),
   time_extend=sum(e['time_extend'] for e in subset),time_stamp=sum(e['time_stamp'] for e in subset),high_bits_restored=sum(e['high_bits_restored'] for e in subset),time_rollover=sum(e['time_rollover'] for e in subset),
   invalid_length=sum(e['stop']==1 for e in subset),overlong_record=sum(e['stop']==2 for e in subset),backward_time=sum(e['stop']==3 for e in subset),errors=0,raw=str(raw)))
 attempts=[dict(stage='source member guess',raw='results/proto-ring-buffer-validate-20261013-preflight/extraction.log.gz',outcome='rb_read_data_buffer definition absent because inlined; no source or guest'),
  dict(stage='root-only source inspection',raw='results/proto-ring-buffer-validate-20261013-preflight/extraction-retry.log.gz',outcome='real rb_event_length call found; unused CPU argument absent; no guest'),
  dict(stage='actual closure preparation',raw='results/proto-ring-buffer-validate-20261013-preflight/extraction-closure.log.gz',outcome='root and real length helper retained; no guest'),
  dict(stage='native KVM',raw=str(raw)+'/native/',outcome='2304 originals and observed clones agree on results, input bytes and source read order'),
  dict(stage='compiled KVM',raw=str(raw)+'/compiled/',outcome='4608 comparisons; step/group independently admit; unsplit complexity rejection')]
 compact=[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]
 for name,data in [('measurements.csv',measurements),('boundaries.csv',boundaries),('saved-state.csv',saved),('coverage.csv',coverage),('priority.csv',priority),
  ('attempts.csv',attempts),('native-edges.csv',edges),('cases.csv',compact)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(json.dumps(dict(original_calls=len(native),compiled_comparisons=len(cases),events=sum(int(c['events']) for c in cases),
  writes=0,backedges=sum(e['backedges'] for e in edges),errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()

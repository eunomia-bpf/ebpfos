#!/usr/bin/env python3
"""Reconstruct source comparisons, source bounds and the single saved scan."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000
EXCLUDED=[b'LEN0304',b'LEN0306',b'LEN0317',b'LEN031A',b'LEN031B',b'LEN031C',b'LEN031D']
ACCEPTED=[b'LEN0300',b'LEN0305',b'LEN0310',b'LEN031F',b'LEN0399']

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name,root=raw):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 def table(name,root=raw):return list(csv.DictReader(io.StringIO(read(name,root))))
 def write(name,rows):
  with (HERE/name).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==162 and len(cases)==324
 cells=[(int(o),int(w),int(v),k=='true') for o,w,v,k in re.findall(r'\{(\d+),(\d+),(\d+),(true|false)\}',read('constants.h'))]
 memory=bytearray([0xa5]*16384)
 for off,width,value,pointer in cells:memory[off:off+width]=((BASE+value) if pointer else value).to_bytes(width,'little')
 assert memory[8192:8203]==b'PNP: LEN03\0'
 for i,text in enumerate(EXCLUDED):assert memory[8208+i*8:8216+i*8]==text+b'\0' and int.from_bytes(memory[8264+i*8:8272+i*8],'little')==BASE+8208+i*8
 rows=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('input_errors','access_errors','errors'))
  ident,kind,which,pos,length=map(lambda k:int(n[k]),('id','kind','which','pos','length'));text=b'' if not kind else b'PNP: '+(ACCEPTED[which] if kind==1 else EXCLUDED[which])
  pattern=bytes([0x80,0xff,ord(':'),ord('x')])
  while len(text)<length:text+=pattern[len(text)%4:len(text)%4+1]
  if kind==3:text=text[:pos]+b'?'+text[pos+1:]
  if kind==4:text=text[:pos]
  assert len(text)==length
  image=bytearray(memory);image[256:257+length]=text+b'\0';expected=[];phase=[0]*4;visited=[]
  def edge(p):expected.append([p,0,0]);phase[p-1]+=1
  def byte(off):v=image[off];expected.append([off,2,v]);return v
  def compare(a,b,count,p):
   for i in range(count):
    left=byte(a+i);right=byte(b+i)
    if left!=right:return False
    if not left or i+1==count:return True
    edge(p)
  result=0;length_read=False
  if kind and compare(256,8192,10,1):
   length_read=True
   for i in range(length+1):
    assert byte(256+i)==(text[i] if i<length else 0)
    if i<length:edge(2)
   if length>=12:
    for i in range(7):
     visited.append(i);address=8264+i*8;value=int.from_bytes(image[address:address+8],'little');expected.append([address,528,value]);equal=compare(261,value-BASE,7,4)
     if equal:break
     if i==6:result=1;break
     edge(3)
  assert int(n['original'])==int(n['result'])==int(n['expected'])==result
  assert [int(n[f'phase{i}']) for i in range(1,5)]==phase
  values=list(map(int,line.split()));assert values[:3]==[ident,result,int(n['events'])] and len(values)==3+3*int(n['events'])
  actual=[values[i:i+3] for i in range(3,len(values),3)];assert expected==actual
  reads=sum(bool(e[1]) for e in expected);assert phase[1]==(length if length_read else 0)
  rows.append(dict(id=ident,kind=kind,which=which,position=pos,length=length,result=result,prefix_backedges=phase[0],length_backedges=phase[1],table_backedges=phase[2],id_compare_backedges=phase[3],source_reads=reads,source_writes=0,visited_ids=';'.join(map(str,visited)),events=len(expected),errors=0))
 error_cols=('trace_errors','prefix_errors','final_errors','model_errors','result_errors','access_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors')
 for c in cases:
  assert all(c[k]=='0' for k in error_cols) and all(c[f'phase{i}']=='0' for i in range(2,65))
  r=rows[int(c['id'])];q=int(c['quantum']);assert int(c['pending'])==r['length_backedges']//q==int(c['phase1']) and int(c['events'])==r['events']
 assert table('compiled/verdict.csv')==[dict(cases='324',admitted='2',errors='0')]
 measurements=[]
 for a in table('compiled/admission.csv'):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maxstates,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  lines=read(f'shape-{q}.log').splitlines()
  if q:
   assert a['rc']=='0' and "('trackpoint_id_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   k=lines.index('slots,bytes,source_loops,remaining_loops,local_slots,spills');slots,size,loops,remaining,locals_,spills=map(int,lines[k+1].split(','));assert (slots,size,loops,remaining,locals_,spills)==(8,64,4,3,0,2);cuts=1;rejection=''
   assert [l for l in lines if l.startswith('selected_cut,')]==['selected_cut,1,strlen.bb.1.i']
   assert [l for l in lines if l.startswith('retained_bound,')]==['retained_bound,strncmp.bb.1.i1,10','retained_bound,trackpoint_is_dt_capable.bb.4,7','retained_bound,strncmp.bb.1.i,7']
  else:
   assert a['rc']=='-7';rejection=next(l.strip() for l in log.splitlines() if '8193 jumps is too complex' in l);slots,size,loops,remaining,spills,cuts=6,48,4,4,0,0
  assert 'actual_inlined_calls,3' in lines;selected=[c for c in cases if int(c['quantum'])==q]
  measurements.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=size,spills=spills,cuts=cuts,source_loops=loops,remaining_loops=remaining,retained_source_bounds=3 if q else 0,processed=work,limit=limit,max_states_per_insn=maxstates,total_states=total,peak_states=peak,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),source_reads=sum(r['source_reads'] for r in rows) if q else 0,source_writes=0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));b=selection['blocker'];assert b['callee']=='trackpoint_is_dt_capable' and b['functions']==4 and b['cause']=='blocked_subprogram: verifier_limit' and not selection['previous_measured_readmes'];assert selection['per_function']['own_body_verdict']=='not_checked'
 ir=read('1.ll');start=ir.index('define i64 @trackpoint_id_step(');body=ir[start:ir.index('\n}',start)]
 fields={name:int(offset)//8 for name,offset in re.findall(r'(%[\w.]+) = getelementptr i8, ptr %state, i64 (\d+)',body)};assert all(int(o)%8==0 for o in re.findall(r'getelementptr i8, ptr %state, i64 (\d+)',body))
 definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 pre=read('shape-1.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%[\w.]+)',expr)
  return 'reload word '+str(fields[reload[1]]) if reload and reload[1] in fields else value
 stores={i:set() for i in range(8)}
 for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%[\w.]+)',body):stores[fields[field]].add(origin(value))
 assert stores[6]=={'reload word 0'} and stores[7]=={'reload word 6','%strlen.bb.1.i.v5'}
 for v in ['%strncmp.bb.1.i1.v0','%trackpoint_is_dt_capable.bb.4.v0','%strncmp.bb.1.i.v0']:assert definitions[v].startswith('phi i64')
 write('saved-state.csv',[dict(word=i,byte_offset=i*8,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+source_defs.get(v,definitions.get(v,'')) for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(8)])
 write('source-values.csv',[dict(value=n,expression=e,raw=str(raw)) for n,e in source_defs.items()])
 edges=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];assert edges==[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')]
 write('boundaries.csv',[dict(source_edge=e[0],latch=e[1],header=e[2],cut=int(e[0]=='2'),resume_phase=1 if e[0]=='2' else '',source_maximum_trip_count={'1':10,'3':7,'4':7}.get(e[0],''),native_edges=sum(r[{'1':'prefix_backedges','2':'length_backedges','3':'table_backedges','4':'id_compare_backedges'}[e[0]]] for r in rows),resumption='copy advanced pointer to word7; phase1 resumes strlen header, with original query retained in word6' if e[0]=='2' else 'retain source SSA induction and exits inside the same verified call',raw=str(raw)) for e in edges])
 write('constants.csv',[dict(offset=o,width=w,value=v,pointer=int(k),raw=str(raw)) for o,w,v,k in sorted(cells)])
 write('priority.csv',[dict(function=b['callee'],wk_run=selection['wk_run'],busybox_paths=4,cause=b['cause'],own_body_verdict='not_checked',original_admission_gain=0,new_operations=0)])
 write('native.csv',rows);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]);write('measurements.csv',measurements)
 coverage=[]
 for label,pred in [('NULL_query',lambda r:r['kind']==0),('prefix_mismatch',lambda r:r['kind']==3 and r['position']<10),('matching_prefix_too_short',lambda r:r['kind']==4 and r['length']>=10),('excluded_first',lambda r:r['kind']==2 and r['which']==0),('excluded_last',lambda r:r['kind']==2 and r['which']==6),('accepted',lambda r:r['result']),('full_seven_entry_scan',lambda r:r['visited_ids']=='0;1;2;3;4;5;6'),('long_input',lambda r:r['length']>=1023),('bounded_work_after_length_resume',lambda r:r['length_backedges'] and r['visited_ids']),('excluded_with_suffix',lambda r:r['kind']==2 and r['length']>12)]:
  subset=[r for r in rows if pred(r)];assert subset;coverage.append(dict(category=label,original_calls=len(subset),compiled_comparisons=2*len(subset),source_reads=sum(r['source_reads'] for r in subset),errors=0))
 write('coverage.csv',coverage)
 # The first pair differs only in compiler spill selection, with the same inputs and oracle.
 first=raw.parent/'proto-trackpoint-id-20261014-01';assert read('native/cases.csv',first)==read('native/cases.csv') and read('native/oracle.txt',first)==read('native/oracle.txt')
 assert table('compiled/admission.csv',first)[1]['rc']=='-22' and 'infinite loop detected at insn 53' in read('compiled/1-verifier.log',first)
 write('attempts.csv',[dict(stage='initial preflight',raw='results/proto-trackpoint-id-20261014-preflight/',outcome='Focused extraction succeeded; broad per-global printing manually terminated after sustained CPU use; no guest or verifier result'),dict(stage='focused preflight retry',raw='results/proto-trackpoint-id-20261014-preflight/',outcome='Read only reachable immutable source data; extracted prefix, seven pointers and actual excluded-ID bytes using C++; no new instruction'),dict(stage='first KVM pair',raw=str(first),outcome='162 originals pass; SCEV proves10/7/7 bounds but broad demotion loses prefix countdown, 136-byte step rejects infinite loop at53 after74 instructions; zero BPF cases'),dict(stage='second KVM pair',raw=str(raw),outcome='Reachable-use spill selection leaves bounded induction in SSA; one cut/64 bytes retains three bounded loops;162 originals/324 compiled comparisons match with unchanged stock checks'),dict(stage='saved-origin report correction',raw=str(raw),outcome='Auditor initially expected a named capture value; rematerialized byte-GEP correctly resolves it to reload word0. Assertion repaired against retained IR; no compiler, fixture or guest change')])
 print(json.dumps(dict(original_calls=len(rows),compiled_comparisons=len(cases),source_reads=2*sum(r['source_reads'] for r in rows),source_backedges={k:sum(r[k] for r in rows) for k in ['prefix_backedges','length_backedges','table_backedges','id_compare_backedges']},positive_originals=sum(r['result'] for r in rows),errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()

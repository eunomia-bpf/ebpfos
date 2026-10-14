#!/usr/bin/env python3
"""Read measured KVM output and independently count the source page edges."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==960 and len(cases)==1920
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('model_errors','trace_errors','access_errors','errors')) and n['result']==n['expected']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(n['id']) and result==0 and count==int(n['events']) and len(words)==3+count*3
  trace=[words[i:i+3] for i in range(3,len(words),3)];cursor=0
  def take(off,flags,value):
   nonlocal cursor
   x=trace[cursor];cursor+=1;assert x==[off,flags,value],(identity,cursor,x,off,flags,value)
  pages,start,offset,order,length=map(lambda k:int(n[k]),('pages','start','offset','order','length'))
  def data(i):return BASE+4096+4096*(pages-1-i if order else i)
  size=4096-offset;addr=data(start)+offset;page=start;left=length;backedges=turns=visits=0
  take(24,16,size);take(40,528,addr)
  while True:
   visits+=1;written=min(size,left);left-=written;addr+=written;size-=written;take(40,784,addr);take(24,272,size)
   if not size:
    turns+=1;take(8,528,BASE+256);take(48,8,page);page=(page+1)&0xffffffff;take(48,264,page);take(280,8,pages);page&=pages-1;take(48,264,page);addr=data(page);take(528+8*page,528,addr);size=4096;take(40,784,addr);take(24,272,size)
   if not left:break
   backedges+=1
  assert cursor==count and backedges==int(n['backedges']) and visits==backedges+1
  writes=sum(bool(x[1]&256) for x in trace);assert writes==visits*2+turns*4
  edges.append(dict(id=identity,pages=pages,start=start,offset=offset,order=order,length=length,visits=visits,page_turns=turns,backedges=backedges,events=count,writes=writes,final_page=page,final_addr=addr,final_size=size,errors=0))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  e=edges[int(c['id'])];assert int(c['events'])==e['events'] and int(c['calls'])==int(c['pending'])+3
  assert int(c['pending'])==e['backedges']//int(c['quantum']) and c['phase1']==c['pending']
  assert all(c[f'phase{i}']=='0' for i in range(2,9))
 assert table('compiled/verdict.csv')==[{'cases':'1920','admitted':'2','errors':'0'}]
 measurements=[]
 for x in table('compiled/admission.csv'):
  q=int(x['quantum']);log=read(f'compiled/{q}-verifier.log')
  work,limit,maximum,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('perf_skip_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert x['rc']=='-7' or x['rc']=='-22';rejection=next(line.strip() for line in log.splitlines() if any(t in line for t in ('infinite loop detected','too complex','program is too large')))
  lines=read(f'shape-{q}.log').splitlines();assert 'source_edge,perf_output_skip.bb.3,perf_output_skip.bb.1' in lines
  k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==1 and record==slots*8 and (remaining,cuts)==((0,1) if q else (1,0))
  if q:assert (slots,record,spills)==(24,192,18) and 'phase,1,perf_output_skip.bb.1' in lines
  selected=[c for c in cases if int(c['quantum'])==q]
  measurements.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),writes=sum(e['writes'] for e in edges) if q else 0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));blocker=selection['blocker'];assert blocker['callee']=='perf_output_skip' and blocker['functions']==841 and not selection['previous_measured_readmes']
 assert blocker['cause'].startswith('verifier_limit:') and not selection['per_function']['admitted']
 priority=[dict(function=blocker['callee'],wk_run=selection['wk_run'],busybox_paths=blocker['functions'],cause=blocker['cause'],original_admission_gain=0,new_operations=0)]
 boundaries=[dict(phase=1,latch='perf_output_skip.bb.3',header='perf_output_skip.bb.1',condition='remaining bytes after this iteration are nonzero',saved_addr_word=19,saved_size_word=20,saved_length_word=21,conservative_words=24,record_bytes=192,native_backedges=sum(e['backedges'] for e in edges),compiled_pending=sum(int(c['pending']) for c in cases if c['quantum']=='1'),resumption='use saved address size remaining length; initial handle loads not repeated; page reload and source handle writes stay in each iteration',raw=str(raw))]
 ir=read('1.ll');start=ir.index('define i64 @perf_skip_step(');body=ir[start:ir.index('\n}',start)]
 fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
 definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  if reload:return 'reload word '+str(fields[reload[1]])
  return value
 stores={i:set() for i in range(24)}
 for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 meanings=['handle argument','requested unsigned 32-bit length','unused','unused','phase 0 initial / 1 saved loop header / 2 complete','source unsigned return','captured handle','captured length','zero-extended original length','handle size field address','handle addr field address','initial available size','initial data address','handle rb field address','handle page field address','remaining bytes after subtraction','advanced data address before optional page turn','reduced available size','selected next-page address','loop current address PHI','loop available size PHI','loop remaining length PHI','latch selected address PHI','latch selected size PHI']
 assert stores[19]=={'reload word 12','reload word 22'} and stores[20]=={'reload word 11','reload word 23'} and stores[21]=={'reload word 8','reload word 15'}
 saved=[dict(word=i,byte_offset=i*8,meaning=meanings[i],stored_values='; '.join(sorted(stores[i])),raw=str(raw)) for i in range(24)]
 coverage=[]
 for label,pred in [('zero_length',lambda e:e['length']==0),('empty_initial_page',lambda e:e['offset']==4096),('zero_length_empty_page',lambda e:e['length']==0 and e['offset']==4096),('exact_current_page',lambda e:e['length']==4096-e['offset']),('multiple_ring_wraps',lambda e:e['length']>e['pages']*4096),('one_page_ring',lambda e:e['pages']==1),('reverse_page_table',lambda e:e['order']==1),('start_last_page',lambda e:e['start']==e['pages']-1)]:
  subset=[e for e in edges if pred(e)];assert subset
  coverage.append(dict(category=label,original_calls=len(subset),compiled_comparisons=len(subset)*2,events=sum(e['events'] for e in subset),writes=sum(e['writes'] for e in subset),page_turns=sum(e['page_turns'] for e in subset),backedges=sum(e['backedges'] for e in subset),errors=0,raw=str(raw)))
 attempts=[dict(stage='preflight build',raw='results/proto-perf-skip-20261013-preflight/shape-build.log.gz',outcome='missing prototype fixture header during setup; added before extraction; no guest'),dict(stage='focused extraction',raw='results/proto-perf-skip-20261013-preflight/',outcome='one actual root; layout checked; original helper already eliminated'),dict(stage='first KVM pair',raw='results/proto-perf-skip-20261014-01/',outcome='960 originals and 1920 compiled comparisons match; negative log saturates 64 MiB and returns ENOSPC; accepted logs complete'),dict(stage='report audit',raw=str(raw)+'/report-scope-correction.json.gz',outcome='whole-bitcode equality assertion failed on diagnostic paths; actual ELF code and relocations match; stale context free-text annotation separately corrected'),dict(stage='native KVM',raw=str(raw)+'/native/',outcome='960 originals and observed clones agree'),dict(stage='compiled KVM',raw=str(raw)+'/compiled/',outcome='1920 comparisons; unsplit rejection and two independent admissions')]
 compact=[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]
 for name,data in [('measurements.csv',measurements),('boundaries.csv',boundaries),('saved-state.csv',saved),('coverage.csv',coverage),('priority.csv',priority),('attempts.csv',attempts),('native-edges.csv',edges),('cases.csv',compact)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(json.dumps(dict(original_calls=len(native),compiled_comparisons=len(cases),events=sum(int(c['events']) for c in cases),writes=sum(e['writes'] for e in edges)*2,backedges=sum(e['backedges'] for e in edges),errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()

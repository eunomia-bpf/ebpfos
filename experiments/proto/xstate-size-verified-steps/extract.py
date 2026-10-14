#!/usr/bin/env python3
"""Audit ordered table searches, compacted offsets and exact saved loop state."""
import argparse,csv,gzip,io,json,re,collections,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,rows):
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==2280 and len(cases)==4560
 rows=[];edges_by_case=[];totals=collections.Counter()
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('globals_errors','model_errors','trace_errors','access_errors','errors')) and n['result']==n['expected']
  values=list(map(int,line.split()));ident,result,count=values[:3];assert ident==int(n['id']) and result==int(n['result']) and count==int(n['events']) and len(values)==3+3*count
  mask,order,profile,compacted=map(lambda k:int(n[k]),('mask','order','profile','compacted'));assert mask and mask<1<<20
  sizes=[];offsets=[];flags=[]
  for i in range(20):
   sizes.append((i*37+1 if profile==0 else (64 if i%3 else 0) if profile==1 else 0xffffffd0+i*19 if profile==2 else (i*17+63)&511)&0xffffffff)
   offsets.append((576+(20-i)*211 if profile==0 else 0xfffffff0+i*13 if profile==1 else 0xfffffff0-i*71 if profile==2 else 0)&0xffffffff)
   flags.append(((2 if i&1 else 0)|128) if profile==0 else 2 if profile==1 else ((2 if i%3==0 else 0)|0x80000000) if profile==2 else 0)
  rounding_fixture='size=0xfffffdb0u' in read('control.cpp')
  if profile==2 and rounding_fixture:sizes[2]=0xfffffdb0
  entries=list(range(2,20)) if order==0 else list(range(19,1,-1)) if order==1 else [2+(i*5)%18 for i in range(18)] if order==2 else [2,5,9,14,19] if order==3 else []
  entries=entries+[-1]*(20-len(entries));highest=mask.bit_length()-1;selected=highest;expected=[];edges=[];addwrap=alignwrap=aligned=0;answer=576
  def access(base,i,value):expected.append([base+4*i,8,value&0xffffffff])
  def edge(phase):expected.append([phase,0,0]);edges.append(phase)
  if highest>1:
   if compacted:
    offset=576;present=[i for i in range(2,highest+1) if mask>>i&1]
    for i in present:
     access(256,i,flags[i])
     if flags[i]&2:
      aligned+=1;new=(offset+63)&0xffffffff;alignwrap+=new<offset;offset=new&0xffffffc0
     if i==highest:break
     access(128,i,sizes[i]);new=(offset+sizes[i])&0xffffffff;addwrap+=new<offset;offset=new;edge(3)
   else:
    access(384,0,entries[0])
    for i,feature in enumerate(entries):
     if feature==-1:break
     hit=bool(mask>>feature&1);access(384,i+1,entries[i+1])
     if hit:selected=feature
     if entries[i+1]!=-1:edge(1 if hit else 2)
    offset=offsets[selected];access(0,selected,offset)
   access(128,selected,sizes[selected]);answer=(offset+sizes[selected])&0xffffffff;addwrap+=answer<offset
  assert expected==[values[i:i+3] for i in range(3,len(values),3)] and answer==result
  assert int(n['highest'])==highest and int(n['selected'])==selected and int(n['selection_changed'])==int(selected!=highest)
  assert (int(n['add_overflows']),int(n['alignment_overflows']),int(n['aligned_visits']))==(addwrap,alignwrap,aligned)
  assert int(n['backedges'])==len(edges);edges_by_case.append(edges);reads=count-len(edges);totals['source_reads']+=reads;totals['events']+=count
  for phase in range(1,4):totals['phase'+str(phase)]+=edges.count(phase)
  rows.append(dict(id=ident,mask=mask,order=order,arithmetic_profile=profile,compacted=compacted,result=result,highest=highest,selected=selected,selection_changed=int(selected!=highest),addition_overflows=addwrap,alignment_overflows=alignwrap,aligned_visits=aligned,source_reads=reads,source_writes=0,events=count,selected_backedges=edges.count(1),skipped_backedges=edges.count(2),compacted_backedges=edges.count(3),errors=0))
 error_cols=('trace_errors','prefix_errors','final_errors','model_errors','result_errors','access_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors')
 for c in cases:
  assert all(c[k]=='0' for k in error_cols) and all(c[f'phase{i}']=='0' for i in range(4,65))
  ident=int(c['id']);q=int(c['quantum']);sampled=edges_by_case[ident][q-1::q];assert int(c['pending'])==len(sampled) and int(c['events'])==rows[ident]['events']
  for phase in range(1,4):assert int(c[f'phase{phase}'])==sampled.count(phase)
 assert table('compiled/verdict.csv')==[dict(cases='4560',admitted='2',errors='0')]
 measurements=[]
 for a in table('compiled/admission.csv'):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maxstates,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert a['rc']=='0' and "('xstate_size_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:assert a['rc']=='-7';rejection=next(l.strip() for l in log.splitlines() if 'too complex' in l)
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==3 and (remaining,cuts)==((0,3) if q else (3,0))
  if q:assert (slots,size,spills)==(42,336,36)
  assert 'actual_inlined_calls,1' in lines;selected_cases=[c for c in cases if int(c['quantum'])==q]
  measurements.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=size,spills=spills,cuts=cuts,remaining_loops=remaining,processed=work,limit=limit,max_states_per_insn=maxstates,total_states=total,peak_states=peak,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected_cases),source_reads=totals['source_reads'] if q else 0,source_writes=0,pending=sum(int(c['pending']) for c in selected_cases),maximum_pending=max([int(c['pending']) for c in selected_cases] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));b=selection['blocker'];assert b['callee']=='xstate_calculate_size' and b['functions']==1 and not selection['previous_measured_readmes'] and b['cause'].startswith('verifier_limit:')
 assert 'P_X86_LOWER changed=2 unmapped=0' in read('existing-machine-lowering.log') and read('features.tsv')=='117\t1\talways\n234\t1\txcompacted\n'
 source=read('source.ll');assert '[20 x i32]' in source
 ir=read('1.ll');start=ir.index('define i64 @xstate_size_step(');body=ir[start:ir.index('\n}',start)];fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 pre=read('shape-1.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  return 'reload word '+str(fields[reload[1]]) if reload else value
 stores={i:set() for i in range(42)}
 for value,field in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 assert stores[4]=={'1','2','3','4'}
 write('saved-state.csv',[dict(word=i,byte_offset=8*i,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+source_defs.get(v,definitions.get(v,'')) for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(42)])
 write('source-values.csv',[dict(value=name,expression=expr,raw=str(raw)) for name,expr in source_defs.items()])
 original=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];native_edges=[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')];assert original==native_edges==[['1','xstate_calculate_size.bb.7','xstate_calculate_size.bb.4'],['2','xstate_calculate_size.bb.6','xstate_calculate_size.bb.5'],['3','xfeature_get_offset.bb.6.i','xfeature_get_offset.bb.3.i']]
 boundaries=[]
 for phase,latch,header in original:
  block=body.split(header+':',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',block)]
  edgeblock=body.split('source.edge.'+phase+':',1)[1].split('\n\n',1)[0];moves=[]
  for value,field in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',edgeblock):moves.append(origin(value)+' -> word '+str(fields[field]))
  boundaries.append(dict(phase=phase,latch=latch,cut_edge='source.edge.'+phase,header=header,header_loaded_words=';'.join(map(str,loaded)),stores_before_pending=';'.join(moves),native_edges=totals['phase'+phase],resumption='retain prefetched next feature and index; update previous selection only on selected path' if phase in ('1','2') else 'retain next bit cursor and wrapped u32 offset; do not repeat previous alignment/addition',raw=str(raw)))
 write('boundaries.csv',boundaries)
 write('priority.csv',[dict(function=b['callee'],wk_run=selection['wk_run'],busybox_paths=b['functions'],cause=b['cause'],original_admission_gain=0,new_operations=0,configured_compacted_capability=1)])
 write('native.csv',rows);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],phase1=c['phase1'],phase2=c['phase2'],phase3=c['phase3'],errors=0) for c in cases]);write('measurements.csv',measurements)
 coverage=[]
 for label,pred in [('legacy_no_table_reads',lambda r:r['highest']<=1),('noncompacted_order_search',lambda r:r['highest']>1 and not r['compacted']),('last_in_order_differs_from_highest',lambda r:r['selection_changed']),('empty_order_fallback',lambda r:r['highest']>1 and not r['compacted'] and r['order']==4),('compacted_offset_scan',lambda r:r['highest']>1 and r['compacted']),('alignment_applied',lambda r:r['aligned_visits']),('u32_addition_wrap',lambda r:r['addition_overflows']),('u32_alignment_wrap',lambda r:r['alignment_overflows']),('selected_cut_resumed',lambda r:r['selected_backedges']),('skipped_cut_resumed',lambda r:r['skipped_backedges']),('compacted_cut_resumed',lambda r:r['compacted_backedges'])]:
  subset=[r for r in rows if pred(r)];assert subset or (label=='u32_alignment_wrap' and not rounding_fixture);coverage.append(dict(category=label,original_calls=len(subset),compiled_comparisons=2*len(subset),errors=0))
 write('coverage.csv',coverage)
 write('attempts.csv',[dict(stage='root and closure preflight',raw='results/proto-xstate-size-20261014-preflight/',outcome='Root-only extraction finds actual xfeature_get_offset helper; both bodies retained; four 20-word tables and 336-byte CPU record, capability byte77 bit2'),dict(stage='instruction-only preflight',raw='results/proto-xstate-size-20261014-preflight/',outcome='Existing MC changed2/unmapped1, auxiliary feature alternative remains; this is not a missing operation and runs no guest'),dict(stage='first KVM pair and coverage gap',raw='results/proto-xstate-size-20261014-01/',outcome='2280 originals/4560 compiled comparisons pass; initial report assertion correctly finds zero rounding-overflow cases; failed report retained, existing read/edge traces remain exact'),dict(stage='targeted rounding case and second KVM pair',raw='results/proto-xstate-size-20261014-02/',outcome='One arithmetic fixture size changes to carry fffffff0 across a cut and overflow on resumed alignment; same compiler/step/reader, 2280 originals/4560 compiled comparisons pass; capability234=1 agrees with native auxiliary test')])
 print(json.dumps(dict(original_calls=len(rows),compiled_comparisons=len(cases),masks=len({r['mask'] for r in rows}),per_compiled_form=dict(totals),errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()

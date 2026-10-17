#!/usr/bin/env python3
"""Audit a fixed SEEK_DATA call site, two-copy selection and delayed publication."""
import argparse,csv,gzip,io,json,re,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000
MASK=(1<<64)-1
SENTINEL=0x55aaaa55dead1234

def sample(stage,slot,profile):
 if profile==1:return (MASK-stage*17-slot*11)&MASK
 if profile==2:return stage*2+slot
 return 0x0123456789abcdef^(stage<<20)^(slot<<56)

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name,root=raw):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 def table(name,root=raw):return list(csv.DictReader(io.StringIO(read(name,root))))
 def write(name,rows):
  with (HERE/name).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==330 and len(cases)==660
 rows=[];attempts=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('publication_errors','ptrace_errors','model_errors','trace_errors','access_errors','errors'))
  ident,initial,failures,step,profile,offset=map(lambda k:int(n[k]),('id','initial','failures','step','profile','offset'))
  expected=[[24,528,BASE+512]];counter=initial;sequence=SENTINEL;result=(-29)&MASK if offset else 0;tries=0
  if not offset:
   for stage in range(failures+1):
    selected=counter&1;value=sample(stage,selected,profile);expected.extend([[16384,9,counter],[16392+selected*8,16,value]])
    end=counter
    if stage<failures:
     for slot in range(2):expected.append([16392+slot*8,1296,sample(stage+1,slot,profile)])
     end=(counter+step)&0xffffffff;expected.append([16384,1288,end]);assert end!=counter
    expected.append([16384,9,end]);tries+=1
    attempts.append(dict(id=ident,attempt=stage,first_counter=counter,selected_copy=selected,sampled_value=value,validation_counter=end,accepted=int(stage==failures),destination_unwritten_before_validation=1))
    if stage<failures:expected.append([1,0,0]);counter=end
    else:sequence=value;expected.append([512,273,value])
  assert int(n['result'])==int(n['expected'])==result and int(n['sequence'])==int(n['expected_sequence'])==sequence
  assert int(n['attempts'])==int(n['observed_attempts'])==tries and int(n['backedges'])==(0 if offset else failures)
  values=list(map(int,line.split()));assert values[:3]==[ident,result,int(n['events'])] and len(values)==3+3*int(n['events'])
  actual=[values[i:i+3] for i in range(3,len(values),3)];assert actual==expected
  source_reads=sum(bool(e[1]) and not(e[1]&256) for e in expected);writes=sum(bool(e[1]&256) and not(e[1]&1024) for e in expected)
  assert writes==(0 if offset else 1) and sum(bool(e[1]&1024) for e in expected)==(0 if offset else 3*failures)
  rows.append(dict(id=ident,initial_counter=initial,forced_failures=failures,counter_step=step,value_profile=profile,offset_raw=offset,result_raw_i64=result,published_sequence=sequence,winning_counter=counter,winning_copy=counter&1,original_attempts=tries,original_instruction_steps=n['steps'],source_reads=source_reads,source_writes=writes,actor_writes=0 if offset else 3*failures,backedges=0 if offset else failures,events=len(expected),counter_wraps=int(not offset and initial+failures*step>0xffffffff),errors=0))
 error_cols=('trace_errors','prefix_errors','final_errors','model_errors','result_errors','access_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors')
 for c in cases:
  assert all(c[k]=='0' for k in error_cols) and all(c[f'phase{i}']=='0' for i in range(2,65))
  r=rows[int(c['id'])];q=int(c['quantum']);assert int(c['pending'])==r['backedges']//q==int(c['phase1']) and int(c['events'])==r['events']
 assert table('compiled/verdict.csv')==[dict(cases='660',admitted='2',errors='0')]
 measurements=[]
 for a in table('compiled/admission.csv'):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maxstates,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert a['rc']=='0' and all(f"('{f}') is safe for any args" in log for f in ['seek_data_step','probe_before_check','load32','load64','store32','store64','probe_write'])
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:assert a['rc']=='-22';rejection=next(l.strip() for l in log.splitlines() if 'infinite loop detected' in l)
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0))
  if q:assert (slots,size,spills)==(11,88,5)
  assert 'validation_load_sites,2' in lines and 'actual_inlined_calls,0' in lines;selected=[c for c in cases if int(c['quantum'])==q]
  measurements.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=size,spills=spills,cuts=cuts,remaining_loops=remaining,processed=work,limit=limit,max_states_per_insn=maxstates,total_states=total,peak_states=peak,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),source_reads=sum(r['source_reads'] for r in rows) if q else 0,source_writes=sum(r['source_writes'] for r in rows) if q else 0,actor_writes=sum(r['actor_writes'] for r in rows) if q else 0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,scope='whence3 call site only',raw=str(raw)))
 selection=json.loads(read('selection.json'));b=selection['blocker'];assert b['callee']=='devkmsg_llseek' and b['functions']==1 and b['cause'].startswith('loop_bound:') and not selection['previous_measured_readmes']
 scoped=read('scoped.ll');assert 'switch i32' not in scoped and 'call fastcc zeroext i1 @_prb_read_valid' not in scoped and 'call i64 @prb_next_seq' not in scoped and 'store volatile i64' in scoped and 'and i32' in scoped
 assert '@prb =' not in scoped and 'unused_scoped_global,prb' in read('source-scope.log')
 ir=read('1.ll');start=ir.index('define i64 @seek_data_step(');body=ir[start:ir.index('\n}',start)]
 assert '@prb =' not in ir and '@clear_seq =' not in ir
 fields={n:int(i) for n,i in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={n:e.split(', !dbg')[0] for n,e in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 pre=read('shape-1.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
 def origin(v):
  if not v.startswith('%'):return v
  expr=definitions[v];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  return 'reload word '+str(fields[reload[1]]) if reload else v
 stores={i:set() for i in range(11)}
 for v,f in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[f]].add(origin(v))
 assert stores[9]=={'%devkmsg_llseek.bb.1.v6'} and stores[10]=={'-29','0'}
 write('saved-state.csv',[dict(word=i,byte_offset=i*8,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+source_defs.get(v,definitions.get(v,'')) for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(11)])
 write('source-values.csv',[dict(value=n,expression=e,raw=str(raw)) for n,e in source_defs.items()])
 edge=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];assert edge==[['1','devkmsg_llseek.bb.1','devkmsg_llseek.bb.1']]==[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')]
 write('boundaries.csv',[dict(phase=1,original_full_root_header='devkmsg_llseek.bb.3',scoped_header='devkmsg_llseek.bb.1',latch='devkmsg_llseek.bb.1',cut_edge='source.edge.1',native_edges=sum(r['backedges'] for r in rows),resumption='resample32-bit counter, select copy by low bit, overwrite discarded sample word9, validate full32-bit equality; retain captured user pointer word8; publish only after success',raw=str(raw))])
 # Inspect the real widths and validation marker rather than inferring a JIT operation from a C spelling.
 for leaf in ['1.o','native.o']:
  target=raw/(leaf+'.inspect');target.write_bytes(gzip.decompress((raw/(leaf+'.gz')).read_bytes()))
  try:
   args=['llvm-objdump-18','--disassemble',*(['--mcpu=v3'] if leaf=='1.o' else []),str(target)];out=subprocess.check_output(args);(raw/(leaf+'-disassembly.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=0)).encode()+b'\n'+out));assert (b'store64' in out and b'load32' in out if leaf=='1.o' else b'seek_data_check_site' in out)
  finally:target.unlink()
 assert re.search(r'store volatile i64 .*',ir) and re.search(r'load volatile i32,',ir) and re.search(r'load volatile i64,',ir)
 write('priority.csv',[dict(function=b['callee'],wk_run=selection['wk_run'],busybox_paths=1,cause=b['cause'],measured_scope='SEEK_DATA call site; no other whence',original_admission_gain=0,new_operations=0)])
 write('native.csv',rows);write('validation-attempts.csv',attempts);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]);write('measurements.csv',measurements)
 coverage=[]
 for label,pred in [('stable_even',lambda r:not r['offset_raw'] and not r['forced_failures'] and not(r['initial_counter']&1)),('stable_odd_selects_copy1',lambda r:not r['offset_raw'] and not r['forced_failures'] and r['initial_counter']&1),('counter_changed_and_retry',lambda r:r['backedges']),('parity_flips',lambda r:r['backedges'] and r['counter_step']&1),('same_parity_new_counter',lambda r:r['backedges'] and r['counter_step']==2),('counter_wraps32',lambda r:r['counter_wraps']),('nonzero_offset_preserves_output',lambda r:r['offset_raw']),('published_zero',lambda r:not r['offset_raw'] and r['published_sequence']==0),('published_bit63',lambda r:not r['offset_raw'] and r['published_sequence']>>63),('group_returns_pending',lambda r:r['backedges']>=16)]:
  subset=[r for r in rows if pred(r)];assert subset;coverage.append(dict(category=label,original_calls=len(subset),compiled_comparisons=2*len(subset),original_validation_attempts=sum(r['original_attempts'] for r in subset),errors=0))
 write('coverage.csv',coverage)
 first=raw.parent/'proto-devkmsg-latch-20261014-02';assert read('native/cases.csv',first)==read('native/cases.csv') and read('native/oracle.txt',first)==read('native/oracle.txt')
 assert "('seek_data_step') is safe for any args" in read('compiled/1-verifier.log',first) and read('compiled/control.rc',first).strip()=='4'
 write('attempts.csv',[dict(stage='preflight',raw='results/proto-devkmsg-latch-20261014-preflight/',outcome='Actual full root and layouts extracted; one latch retry and separate seek modes; no guest'),dict(stage='first host build',raw='results/proto-devkmsg-latch-20261014-01/',outcome='Scope fold succeeds; shared fixture header uses C++ cast spelling that C reader rejects; no KVM'),dict(stage='first KVM pair',raw=str(first),outcome='330 original/observed calls pass; step independently verifies but unused ringbuffer data changes expected map extent, controller exits4 before BPF execution'),dict(stage='host session resumption',raw=str(raw),outcome='Host session unavailable without matching process after native-codegen receipt; resume controller build and KVM from frozen existing objects, no cause assigned or compiler change'),dict(stage='second KVM pair',raw=str(raw),outcome='Unused scoped globals internalized and GlobalDCE removes unreachable data;330 originals/660 BPF comparisons match all staged reads/writes with stock limits unchanged')])
 print(json.dumps(dict(original_calls=len(rows),compiled_comparisons=len(cases),source_reads=2*sum(r['source_reads'] for r in rows),source_writes=2*sum(r['source_writes'] for r in rows),actor_writes=2*sum(r['actor_writes'] for r in rows),original_validation_attempts=len(attempts),source_backedges=sum(r['backedges'] for r in rows),errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()

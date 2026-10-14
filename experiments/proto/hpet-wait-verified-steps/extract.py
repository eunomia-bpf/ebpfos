#!/usr/bin/env python3
"""Audit the actual outlined wait, same-snapshot decisions and unchanged checks."""
import argparse,csv,gzip,io,json,re,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
LOCAL=0xffff0000

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def rows(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,data):
  with (HERE/name).open('w') as f:
   w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==450 and len(cases)==900
 totals=dict(polls=0,local_stores=0,local_reads=0,actor_writes=0,backedges=0,events=0);summaries=[];polls=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('ptrace_errors','model_errors','trace_errors','access_errors','errors'))
  old,failures,mode,lock=(int(n[k]) for k in ('old','failures','mode','lock'));words=list(map(int,line.split()));ident,result,count=words[:3];assert ident==int(n['id']) and len(words)==3+3*count
  expected=[];local_reads=0
  for stage in range(failures+1):
   high=old if stage<failures or mode==0 else old^0x80000001
   low=lock if stage<failures or mode==1 else 0;sample=(high<<32)|low
   pending=high==old and low!=0
   post=((old^0x80000001)<<32) if pending else (old<<32)|lock
   assert pending==(stage<failures) and ((post>>32)==old and (post&0xffffffff)!=0)!=pending
   expected.extend([[128,1296,sample],[128,17,sample],[128,1296,post],[LOCAL,264,low]])
   if high==old:expected.append([LOCAL,9,low]);local_reads+=1
   if pending:expected.append([1,0,0])
   polls.append(dict(id=ident,poll=stage,saved_old_value=old,sampled_word=sample,sampled_lock=low,sampled_value=high,post_read_word=post,pending=int(pending),live_word_would_disagree=1,source_local_read=int(high==old),errors=0))
  actual=[words[i:i+3] for i in range(3,len(words),3)];assert actual==expected and result==int(n['result'])==int(n['expected'])==high
  assert int(n['attempts'])==int(n['observed_attempts'])==int(n['post_attempts'])==failures+1 and int(n['backedges'])==failures
  for k,v in dict(polls=failures+1,local_stores=failures+1,local_reads=local_reads,actor_writes=2*(failures+1),backedges=failures,events=count).items():totals[k]+=v
  summaries.append(dict(id=ident,old_value=old,failed_polls=failures,completion_mode=mode,lock_word=lock,result=result,final_shared_word=post,source_polls=failures+1,local_stores=failures+1,local_reads=local_reads,backedges=failures,post_read_writes=failures+1,events=count,native_instruction_steps=n['steps'],upper_scratch_half_preserved=1,errors=0))
 assert rows('compiled/verdict.csv')==[dict(cases='900',admitted='2',errors='0')]
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors')) and all(c[f'phase{i}']=='0' for i in range(2,65))
  n=summaries[int(c['id'])];assert int(c['pending'])==int(c['phase1'])==n['failed_polls']//int(c['quantum']) and int(c['events'])==n['events']
 measurements=[]
 for admission in rows('compiled/admission.csv'):
  q=int(admission['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maxstates,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  shape=read(f'shape-{q}.log');m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',shape);slots,size,loops,left,cuts,spills=map(int,m.groups());assert loops==1 and (left,cuts)==((0,1) if q else (1,0))
  if q:
   assert admission['rc']=='0' and (slots,size,spills)==(10,80,4)
   assert all(f"('{f}') is safe for any args" in log for f in ('hpet_wait_step','probe_before_poll','probe_after_poll','probe_read','load64','store64','probe_event'))
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:assert admission['rc']=='-22';rejection=next(l.strip() for l in log.splitlines() if 'infinite loop detected' in l)
  selected=[c for c in cases if int(c['quantum'])==q]
  measurements.append(dict(quantum=q,load_rc=admission['rc'],processed=work,limit=limit,max_states_per_insn=maxstates,total_states=total,peak_states=peak,bpf_slots=admission['instructions'],jit_bytes=admission['jit_bytes'],map_bytes=admission['map_bytes'],record_words=slots,record_bytes=size,spills=spills,cuts=cuts,remaining_loops=left,cases=len(selected),source_polls=totals['polls'] if q else 0,source_local_stores=totals['local_stores'] if q else 0,source_local_reads=totals['local_reads'] if q else 0,actor_writes=totals['actor_writes'] if q else 0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 assert 'P_X86_LOWER changed=1 unmapped=0' in read('existing-pause-lowering.log')
 region=read('region.ll');start=region.index('define i64 @hpet_wait_region');region=region[start:region.index('\n}',start)+2]
 assert 'load volatile i64, ptr @hpet, align 64' in region and 'load volatile i32,' in region and 'store i32 ' in region and 'asm sideeffect "pause"' in region
 assert not any(s in region for s in ('cli','sti','__preempt_count','hpet_virt_address'))
 ir=read('1.ll');start=ir.index('define i64 @hpet_wait_step');body=ir[start:ir.index('\n}',start)+2];fields={n:int(i) for n,i in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
 definitions=dict(re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M));definitions={n:s.split(', !dbg')[0] for n,s in definitions.items()};pre=read('shape-1.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
 def origin(v):
  if not v.startswith('%'):return v
  expr=definitions[v];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  return 'reload word '+str(fields[reload[1]]) if reload else v
 saved={i:set() for i in range(10)}
 for value,field in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',body):saved[fields[field]].add(origin(value))
 assert saved[4]=={'1','2'} and saved[9]=={'reload word 6','reload word 7'} and saved[8]=={'reload word 9'} and saved[5]=={'reload word 8'}
 assert 'store i32 ' in body and 'load volatile i32,' in body and body.count('getelementptr i64, ptr %state, i64 3,')>=2
 write('saved-state.csv',[dict(word=i,byte_offset=8*i,definitions=';'.join(sorted(saved[i])),source_expressions=';'.join(v+' = '+source_defs.get(v,definitions.get(v,'')) for v in sorted(saved[i]) if v.startswith('%')),role='source local i32 lock copy in low four bytes; high four bytes unchanged' if i==3 else '',raw=str(raw)) for i in range(10)])
 write('source-values.csv',[dict(value=v,instruction=s,raw=str(raw)) for v,s in source_defs.items()])
 assert 'original_edge,1,read_hpet.bb.11,read_hpet.bb.10' in read('shape-1.log') and 'original_edge,1,read_hpet.bb.11,read_hpet.bb.10' in read('native-shape.log')
 write('boundaries.csv',[dict(phase=1,full_source_latch='41',full_source_header='36',latch='read_hpet.bb.11',header='read_hpet.bb.10',cut_edge='source.edge.1',saved_old_word=6,local_lock_word=3,condition='sampled upper32 equals saved old value and sampled low32 lock is nonzero',resumption='repeat pause/barrier and one volatile64 poll; overwrite local32 lock copy from that sample; retain old value; never reread the live global lock for this sample',raw=str(raw))])
 selection=json.loads(read('selection.json'));assert selection['blocker']['functions']==841 and selection['blocker']['cause'].startswith('loop_bound:')
 write('priority.csv',[dict(function='read_hpet',wk_run=selection['wk_run'],busybox_paths=841,cause=selection['blocker']['cause'],scope='outlined contended region only',original_admission_gain=0,new_operations=0)])
 write('native.csv',summaries);write('polls.csv',polls);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]);write('measurements.csv',measurements)
 coverage=[]
 for name,predicate in [('lock_release_same_value',lambda n:n['completion_mode']==0),('changed_value_still_locked',lambda n:n['completion_mode']==1),('changed_value_and_released_lock',lambda n:n['completion_mode']==2),('lock_low_byte_zero_but_waits',lambda n:n['failed_polls'] and n['lock_word']&255==0),('zero_result_completes',lambda n:n['result']==0),('result_bit31_zero_extended',lambda n:n['result']&0x80000000),('no_backedge',lambda n:n['failed_polls']==0),('group_returns_pending',lambda n:n['failed_polls']>=16)]:
  subset=[n for n in summaries if predicate(n)];assert subset;coverage.append(dict(category=name,original_calls=len(subset),compiled_comparisons=2*len(subset),original_polls=sum(n['source_polls'] for n in subset),errors=0))
 write('coverage.csv',coverage)
 first=raw.parent/'proto-hpet-wait-20261014-01';assert gzip.decompress((first/'region.bc.gz').read_bytes())==gzip.decompress((raw/'region.bc.gz').read_bytes())
 assert all(gzip.decompress((first/mode/'control.rc.gz').read_bytes()).strip()==b'0' for mode in ('native','compiled'))
 assert rows('compiled/verdict.csv')==[dict(cases='900',admitted='2',errors='0')]
 first_verdict=list(csv.DictReader(io.StringIO(gzip.decompress((first/'compiled/verdict.csv.gz').read_bytes()).decode())))
 assert first_verdict==[dict(cases='900',admitted='2',errors='0')]
 first_measurements=[]
 for d in csv.DictReader(io.StringIO(gzip.decompress((first/'compiled/admission.csv.gz').read_bytes()).decode())):
  q=int(d['quantum']);text=gzip.decompress((first/f'compiled/{q}-verifier.log.gz').read_bytes()).decode();work,limit=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\)',text)[-1]);assert limit==1000000
  first_measurements.append(dict(quantum=q,load_rc=d['rc'],processed=work,limit=limit,bpf_slots=d['instructions'],jit_bytes=d['jit_bytes'],map_bytes=d['map_bytes'],original_cases=450,compiled_cases=450 if q else 0,staged_writes='before poll only',errors=0,raw=str(first)))
 write('first-run.csv',first_measurements)
 context=json.loads(read('context.json'));write('context.csv',[dict(compiler='LLVM 18.1.3',bpf_cpu='v3',image=context['image'],image_sha256=context['image_sha256'],native_guest=read('native/version').strip(),compiled_guest=read('compiled/version').strip(),scope=context['scope'],native_set='docs/native-set.md; no new native entry or KOperation')])
 write('attempts.csv',[dict(stage='focused outline preflight',raw='results/proto-hpet-wait-20261014-preflight/',outcome='Actual loop plus result exit cloned with old upper32 live-in and one private i32 temporary; parent hardware/IRQ/NMI paths excluded; no guest'),dict(stage='before-read staged writer',raw=str(first),outcome='450 original/900 BPF comparisons pass; source region is byte-identical to final measurement; later strengthened for post-read interference'),dict(stage='before-and-after-read staged writers',raw=str(raw),outcome='450 original/900 BPF comparisons pass with every live word changed after the poll to imply the opposite readiness; source uses its original local snapshot; no semantic/budget changes')])
 for leaf in ('native.o','1.o'):
  path=raw/(leaf+'.inspect');path.write_bytes(gzip.decompress((raw/(leaf+'.gz')).read_bytes()))
  try:
   out=subprocess.check_output(['llvm-objdump-18','--disassemble',*(['--mcpu=v3'] if leaf=='1.o' else []),str(path)]);(raw/(leaf+'-disassembly.log.gz')).write_bytes(gzip.compress(out))
   if leaf=='native.o':assert b'pause' in out and b'hpet_poll_site' in out and b'hpet_after_poll_site' in out
   else:assert b'<load64>:' in out
  finally:path.unlink()
 for name in ('run.py','shape.cpp','control.cpp','reader.bpf.c','fixture.h'):assert (HERE/name).read_bytes()==gzip.decompress((raw/(name+'.gz')).read_bytes())
 print(json.dumps(dict(original_calls=450,compiled_comparisons=900,original_totals=totals,compiled_totals={k:2*v for k,v in totals.items()},measurements=measurements,errors=0),indent=2))
if __name__=='__main__':main()

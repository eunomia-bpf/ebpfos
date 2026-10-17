#!/usr/bin/env python3
"""Check retained separate-guest records and extract the compiler answer."""
import argparse,csv,gzip,io,json,re,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 assert all(read(x+'/control.rc').strip()=='0' for x in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');odd=rows('compiled/permanent-odd.csv')
 assert len(native)==120 and len(cases)==240 and len(odd)==2
 assert all(n['errors']=='0' and n['result']==n['expected']==n['final_original'] for n in native)
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];q=int(c['quantum']);assert q in (1,16)
  assert (c['result'],c['reads'])==(n['result'],n['reads'])
  retry,wait=int(n['retries']),int(n['odd']);outer=retry;inner=(retry+1)*max(0,wait-1)
  assert int(c['pending'])==(outer+inner)//q and int(c['calls'])==int(c['pending'])+3
  assert int(c['phase1'])+int(c['phase2'])==int(c['pending'])
  if q==1:assert (int(c['phase1']),int(c['phase2']))==(outer,inner)
 for o in odd:assert o['errors']=='0' and o['status']=='0' and o['phase']=='2' and o['result_untouched']=='1' and int(o['reads'])==64*int(o['quantum'])+1
 assert rows('compiled/verdict.csv')==[{'cases':'240','errors':'0'}]
 admission=rows('compiled/admission.csv');measured=[]
 for r in admission:
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  processed,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  shape=read(f'shape-{q}.log');m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',shape);assert m
  slots,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==2 and (remaining,cuts)==((0,2) if q else (2,0))
  selected=[c for c in cases if int(c['quantum'])==q]
  if q:
   assert r['rc']=='0' and "('hres_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection='';assert 'phase,1,hres.bb.1' in shape and 'phase,2,hres.bb.2' in shape
  else:
   assert r['rc']=='-22' and 'infinite loop detected at insn' in log
   rejection=re.search(r'infinite loop detected at insn \d+',log).group()
  measured.append(dict(quantum=q,load_rc=r['rc'],rejection=rejection,instructions=r['instructions'],jit_bytes=r['jit_bytes'],record_bytes=size,spills=spills,loops=loops,cuts=cuts,processed=processed,limit=limit,total_states=total,peak_states=peak,independent_step=int(q!=0),independent_group=int(q==16),cases=len(selected),reads=sum(int(c['reads']) for c in selected),pending=sum(int(c['pending']) for c in selected),errors=0,raw=str(raw)))
 selection=json.loads(read('selection.json'));context=json.loads(read('context.json'))
 priority=[dict(function='timekeeping_valid_for_hres',wk_run=selection['wk_run'],busybox_paths=selection['blocker']['functions'],cause=selection['blocker']['cause'],wk_image_scope=context['wk_image_scope'] if 'wk_image_scope' in context else 'different diagnostic image; no WK admission gain')]
 # Reuse the highest relevant core answers; this is a current-ranking readback,
 # never a new execution claim or a reason to repeat their measured questions.
 directory=ROOT/'experiments/proto/archive/loops/core-verifier-loop-cuts'
 aggregate=[]
 with tarfile.open(ROOT/'results/wk-history/wk-20261013T025513Z.tar.gz') as archive:
  summary=json.loads(gzip.decompress(archive.extractfile('summary.json.gz').read()))
 current={r['callee']:r for r in summary['busybox']['blocking_callees']}
 for area,function,experiment in [('scheduler','__dequeue_entity','fair-dequeue-verified-steps'),('timekeeping','ktime_get_coarse_real_ts64_mg','coarse-clock-verified-steps'),('allocator','pcpu_chunk_refresh_hint','percpu-hint-verified-steps'),('list/tree','__radix_tree_lookup','radix-lookup-verified-steps')]:
  with (HERE.parent/experiment/'measurements.csv').open() as f: prior=list(csv.DictReader(f))
  for r in prior:
   if r['quantum']=='0':continue
   assert r['load_rc']=='0' and r['limit']=='1000000' and r['errors']=='0'
   aggregate.append(dict(area=area,function=function,wk_run='wk-20261013T025513Z',busybox_paths=current[function]['functions'],cause=current[function]['cause'],form=r['quantum'],processed=r['processed'],comparisons=r['cases'],errors=0,evidence=f'../{experiment}/README.md'))
 runtime=[r for r in csv.DictReader(io.StringIO(gzip.decompress((raw/'readback/handoff.csv.gz').read_bytes()).decode())) if r['kind']=='runtime']
 assert len(runtime)==24 and all(r['errors']=='0' for r in runtime)
 readback=json.loads(gzip.decompress((raw/'readback/readback.json.gz').read_bytes()))
 assert readback['runtime_observations']==13635 and readback['new_KVM_runs']==0
 attempts=[dict(attempt='preflight',stage='single canonical function extraction',native='unrun',compiled='unrun',raw='results/proto-timekeeping-hres-20261013-preflight'),dict(attempt='01',stage='C++ mixed auto declaration fails before KVM',native='unrun',compiled='unrun',raw='results/proto-timekeeping-hres-20261013-01'),dict(attempt='02',stage='separate native and JIT completed',native=0,compiled=0,raw=str(raw))]
 for name,data in [('measurements.csv',measured),('native.csv',native),('cases.csv',cases),('permanent-odd.csv',odd),('priority.csv',priority),('core-answers.csv',aggregate),('runtime-answers.csv',runtime),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(json.dumps(dict(native_plans=len(native),original_native_calls=2*len(native),compiled_comparisons=len(cases),ordered_reads=sum(int(c['reads']) for c in cases),pending=sum(int(c['pending']) for c in cases),initial_final_differences=sum(int(n['changed_result']) for n in native),errors=0,measurements=measured)))
if __name__=='__main__':main()

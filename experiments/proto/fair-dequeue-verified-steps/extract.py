#!/usr/bin/env python3
"""Extract the two real KVM verdicts and the six unchanged cuts."""
import argparse,csv,gzip,io,re,json,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==867 and len(cases)==1734
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('model_errors','trace_errors','access_errors','errors'))
  words=list(map(int,line.split()));identity,count=words[:2];assert identity==int(n['id']) and count==int(n['events']) and len(words)==2+count*3+4352
  trace=[words[i:i+3] for i in range(2,2+count*3,3)];assert sum(bool(x[1]&256) for x in trace)==int(n['writes'])
  for off,flags,value in trace:assert off<=4352*4-8 and not off%4 and (flags&255)>>1 in (4,8) and flags>>9 in (0,1,2)
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  assert c['events']==native[int(c['id'])]['events'] and int(c['calls'])==int(c['pending'])+3
  assert sum(int(c[f'phase{i}']) for i in range(1,9))==int(c['pending']) and all(c[f'phase{i}']=='0' for i in (1,2,7,8))
  if c['quantum']=='16':assert c['pending']=='0'
 assert table('compiled/verdict.csv')==[{'cases':'1734','admitted':'2','errors':'0'}]
 measurements=[];headers=None
 for x in table('compiled/admission.csv'):
  q=int(x['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('fair_dequeue_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:assert x['rc']=='-22';rejection=next(line.strip() for line in log.splitlines() if 'infinite loop detected' in line)
  lines=read(f'shape-{q}.log').splitlines();assert all(v in lines for v in ('inlined_calls,7','promoted_locals,0','layout,sched_entity,256','layout,cfs_rq,256'))
  k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==6 and (remaining,cuts)==((0,6) if q else (6,0)) and record==slots*8
  if q:
   assert (slots,record,spills)==(294,2352,288);h={int(n):name for n,name in re.findall(r'^phase,(\d+),(.+)$','\n'.join(lines),re.M)}
   if headers:assert headers==h
   headers=h
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(867 if q else 0)
  measurements.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),writes=sum(int(native[int(c['id'])]['writes']) for c in selected),calls=sum(int(c['calls']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,log_bytes=len(log.encode()),raw=str(raw),execution_raw=str(raw) if q else 'unrun'))
 loops=read('source-loop-analysis.log').split("Loop info for function 'fair_dequeue_step':\n",1)[1].split('Loop info for function',1)[0]
 assert {h:int(d) for d,h in re.findall(r'Loop at depth (\d+) containing: %([^,<]+)<header>',loops)}=={h:1 for h in headers.values()}
 boundaries=[]
 labels=['cached_successor_left','cached_successor_parent','removal_successor_left','propagate_to_successor','propagate_to_root','repair_black_height']
 latches=['__dequeue_entity.bb.3','__dequeue_entity.bb.5','__dequeue_entity.bb.19','__dequeue_entity.bb.40','__dequeue_entity.bb.67','__rb_erase_color.bb.13.i']
 for phase in range(1,7):
  selected=[c for c in cases if c['quantum']=='1'];boundaries.append(dict(phase=phase,source_loop=labels[phase-1],header=headers[phase],latch=latches[phase-1],original_loop_depth=1,executed_pending_returns=sum(int(c[f'phase{phase}']) for c in selected),cases=sum(int(c[f'phase{phase}'])>0 for c in selected),native_edge_recovery='not separately instrumented',raw=str(raw)))
 coverage=[]
 for label,predicate in [('complete_all_black',lambda n:n['shape']=='0'),('ascending_insertions',lambda n:n['shape']=='1'),('descending_insertions',lambda n:n['shape']=='2'),('alternating_insertions',lambda n:n['shape']=='3'),('balanced_insertions',lambda n:n['shape']=='4'),('weight_unshifted',lambda n:n['pattern']=='0'),('weight_shift_10',lambda n:n['pattern']=='1'),('weight_shift_63',lambda n:n['pattern']=='2'),('single_node',lambda n:n['nodes']=='1'),('63_nodes',lambda n:n['nodes']=='63'),('cached_first',lambda n:n['target']=='0')]:
  selected=[n for n in native if predicate(n)];assert selected
  ids={n['id'] for n in selected};cmp=[c for c in cases if c['id'] in ids];coverage.append(dict(category=label,original_calls=len(selected),compiled_comparisons=len(cmp),events=sum(int(n['events']) for n in selected),writes=sum(int(n['writes']) for n in selected),pending=sum(int(c['pending']) for c in cmp),errors=0,raw=str(raw)))
 archive=Path('results/wk-history/wk-20261012T212637Z.tar.gz')
 with tarfile.open(archive,'r:gz') as t:summary=json.loads(gzip.decompress(t.extractfile('summary.json.gz').read()))
 ranking={x['callee']:x for x in summary['busybox']['blocking_callees']};current=ranking['__dequeue_entity'];next_=ranking['chacha_permute'];assert current['functions']==844 and 'loop_bound' in current['cause']
 priority=[dict(function=current['callee'],completed_run='wk-20261012T212637Z',busybox_paths=current['functions'],cause=current['cause'],owner=current['owner'],next_candidate=next_['callee'],next_busybox_paths=next_['functions'],next_cause=next_['cause'])]
 (raw/'priority-context.json.gz').write_bytes(gzip.compress(json.dumps(dict(archive=str(archive),current=current,next=next_,pending_run='wk-20261013T025513Z remains incomplete')).encode()))
 attempts=[dict(stage='selected closure extraction',raw='results/proto-fair-dequeue-20261013-preflight/complete-extract.log.gz',outcome='three actual definitions; rotation callback explicitly included',execution='unrun'),dict(stage='first preflight link',raw='results/proto-fair-dequeue-20261013-preflight/reader-preflight-link.log.gz',outcome='rc 1; wchar_size mismatch',execution='unrun'),dict(stage='corrected preflight',raw='results/proto-fair-dequeue-20261013-preflight/construction-preflight.log.gz',outcome='rc 0; matching -fshort-wchar; 2352-byte record',execution='unrun'),dict(stage='native KVM',raw=str(raw)+'/native/control.rc.gz',outcome='rc 0; 867 originals and 867 observations',execution='completed'),dict(stage='compiled KVM',raw=str(raw)+'/compiled/control.rc.gz',outcome='rc 0; 1734 admitted-form comparisons',execution='completed')]
 for name,data in [('measurements.csv',measurements),('boundaries.csv',boundaries),('coverage.csv',coverage),('cases.csv',cases),('native.csv',native),('priority.csv',priority),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original calls; {len(cases)} compiled comparisons; {sum(int(c["events"]) for c in cases)} accesses; zero errors')
if __name__=='__main__':main()

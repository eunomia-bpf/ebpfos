#!/usr/bin/env python3
"""Audit separate KVM results, source edges and deferred count decisions."""
import argparse,csv,gzip,io,json,re
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000

def expected(row):
 n,topo,st,cpu,hm,mode=map(lambda k:int(row[k]),('parents','topology','style','cpu','hash','root_mode'));busy=int(row['busy']);new=int(row['new_at'])
 if mode in (1,2):return 1,[]
 if mode==3:return 0,[]
 order=[]
 if topo==0:order=list(range(1,n))
 else:
  def visit(i):
   if i:order.append(i)
   if i==new:return
   if topo==1:
    if i+1<n:visit(i+1)
   elif topo==2:
    if not i:
     for j in range(1,n):visit(j)
   else:
    if 2*i+1<n:visit(2*i+1)
    if 2*i+2<n:visit(2*i+2)
  visit(0)
 selected=[]
 for i in order:
  selected.append(i);style=i%4 if st==4 else st
  if (hm!=1 or not i%2) and style<2 and i==busy:return 1,selected
 return 0,selected

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,rows):
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==428 and len(cases)==856
 rows=[];orders=[];phase_counts=Counter();phase_pending=Counter();groups=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('model_errors','trace_errors','access_errors','errors')) and n['result']==n['expected']
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(n['id']) and result==int(n['result']) and count==int(n['events']) and len(words)==3+count*3
  wanted,visited=expected(n);assert result==wanted
  parents=int(n['parents']);cpu=int(n['cpu']);mask=(1,0x81,0x55,0xff)[cpu%4];root=2048+320*parents;trace=[words[i:i+3] for i in range(3,len(words),3)];order=[];reads=volatile=queries=0;calls=[];active=None
  for off,flags,value in trace:
   if not flags:assert 1<=off<=6 and value==0;order.append(off);continue
   width=(flags&255)>>1;assert width in (4,8) and off+width<=49152 and not flags&256;reads+=1;volatile+=bool(flags&1)
   if off==root+24:assert flags==528 and value==BASE+512;queries+=1
   if off==128:
    assert flags==16 and value==mask;active={'nodes':[],'cpus':[],'values':[],'prefix':[]};calls.append(active)
   if 30000<=off<30000+8192 and flags==8:
    assert active is not None;rel=off-30000;physical=rel//1024;node=(rel%1024)//8;assert not rel%8 and physical<8;logical=7-physical if cpu>=4 else physical;assert mask&(1<<logical)
    signed=value if value<2**31 else value-2**32;active['nodes'].append(node);active['cpus'].append(logical);active['values'].append(signed);active['prefix'].append(sum(active['values']))
  assert queries==len(visited) and len(order)==int(n['backedges'])
  eligible=[i for i in visited if (int(n['hash'])!=1 or not i%2) and (i%4 if int(n['style'])==4 else int(n['style']))<2]
  targets=[] if int(n['root_mode'])==1 else [(parents,3 if int(n['root_mode'])==2 else 2,2)]
  targets += [(parents+i,3 if i==int(n['busy']) else 1,1) for i in eligible]
  assert len(calls)==len(targets)
  crossed=0
  for index,(call,(node,total,threshold)) in enumerate(zip(calls,targets,strict=True)):
   assert call['nodes']==[node]*mask.bit_count() and call['cpus']==[i for i in range(8) if mask&(1<<i)] and sum(call['values'])==total
   excess=any(x>threshold for x in call['prefix'][:-1]);safe_final=total<=threshold;crossed+=excess and safe_final
   groups.append(dict(id=identity,call=index,node=node,cpu_mask=mask,cpu_order=';'.join(map(str,call['cpus'])),components=';'.join(map(str,call['values'])),partial_sums=';'.join(map(str,call['prefix'])),sum=total,threshold=threshold,partial_exceeds_but_final_allows=int(excess and safe_final),raw=str(raw)))
  phase_counts.update(order);orders.append(order);rows.append(dict(id=identity,parents=parents,topology=n['topology'],style=n['style'],cpu=cpu,hash=n['hash'],root_mode=n['root_mode'],busy=n['busy'],new_at=n['new_at'],result=result,queries=queries,count_calls=len(calls),deferred_decisions=crossed,reads=reads,volatile_reads=volatile,backedges=len(order),events=count,errors=0))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  identity=int(c['id']);q=int(c['quantum']);order=orders[identity];assert int(c['events'])==rows[identity]['events'] and int(c['calls'])==int(c['pending'])+3 and int(c['pending'])==len(order)//q
  counts=Counter(order[q-1::q]);assert all(int(c[f'phase{i}'])==counts[i] for i in range(1,65))
  if q==1:phase_pending.update(counts)
 assert phase_counts==phase_pending and phase_counts[2]==0
 assert table('compiled/verdict.csv')==[{'cases':'856','admitted':'2','errors':'0'}]
 measurements=[]
 for x in table('compiled/admission.csv'):
  q=int(x['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('mount_busy_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:assert x['rc']=='-22';rejection=next(l.strip() for l in log.splitlines() if 'infinite loop detected' in l)
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==6 and record==slots*8 and (remaining,cuts)==((0,6) if q else (6,0))
  if q:assert (slots,record,spills)==(69,552,63)
  assert 'actual_inlined_calls,3' in lines
  selected=[c for c in cases if int(c['quantum'])==q]
  measurements.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),reads=sum(r['reads'] for r in rows) if q else 0,volatile_reads=sum(r['volatile_reads'] for r in rows) if q else 0,source_writes=0,events=sum(int(c['events']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));blocker=selection['blocker'];assert blocker['callee']=='propagate_mount_busy' and blocker['functions']==841 and not selection['previous_measured_readmes'];assert blocker['cause'].startswith('loop_bound:') and not selection['per_function']['admitted']
 write('priority.csv',[dict(function=blocker['callee'],wk_run=selection['wk_run'],busybox_paths=blocker['functions'],cause=blocker['cause'],original_admission_gain=0,new_operations=0)])
 assert 'P_X86_LOWER changed=1 unmapped=0' in read('existing-machine-lowering.log');assert 'CTTZ_LOWERING lowered=1 ctlz=0' in read('existing-count-lowering.log') and 'bitmap_scan_bound mnt_get_count iterations<=8' in read('existing-count-lowering.log')
 ir=read('1.ll');start=ir.index('define i64 @mount_busy_step(');body=ir[start:ir.index('\n}',start)];fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  if reload:return 'reload word '+str(fields[reload[1]])
  return value
 stores={i:set() for i in range(69)}
 for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 meanings={0:'mount argument',1:'signed reference threshold argument',2:'unused',3:'unused',4:'phase 0 initial / 1..6 resume / 7 complete',5:'source busy boolean',6:'captured mount pointer',7:'captured signed threshold',8:'captured parent pointer',9:'initial count sampled possible-CPU mask',17:'initial climb sampled origin master',29:'child count sampled possible-CPU mask',37:'later climb sampled origin master',42:'initial count existing eight-visit proof counter',43:'initial count next CPU index',44:'initial count partial signed sum',46:'initial master-climb current mount',48:'outer selected propagation mount',49:'selected hash-chain node',51:'child count existing eight-visit proof counter',52:'child count next CPU index',53:'child count partial signed sum',55:'later master-climb current mount',62:'outer current mount reload across nested helper cuts'}
 meanings.update({10:'root per-CPU pointer field address',11:'initial count filtered bitmap word; recomputed at header',18:'initial climb newly read master',22:'root mountpoint field address',23:'origin master field address for later walker invocations',24:'lookup key sampled at outer header',25:'first hash node read at outer header',30:'matched child per-CPU pointer field address',31:'child count filtered bitmap word; recomputed at header',38:'later climb newly read master',50:'lookup returned child or NULL',64:'lookup returned child reload across count cuts'})
 write('saved-state.csv',[dict(word=i,byte_offset=i*8,meaning=meanings.get(i,'cross-block SSA or PHI; exact source definitions below'),stored_values='; '.join(sorted(stores[i])),stored_definitions='; '.join(v+' = '+definitions[v] for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(69)])
 original=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];native_original=[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')];assert len(original)==len(native_original)==6
 # The existing bitmap proof counter changes one inlined block suffix.
 # Preserve both actual labels; marker/order and full read traces above
 # establish the measured correspondence, rather than label identity.
 for compiled_edge,native_edge in zip(original,native_original,strict=True):
  assert compiled_edge[::2]==native_edge[::2]
  assert compiled_edge[1]==native_edge[1] or (compiled_edge,native_edge)==(['1','mnt_get_count.bb.3.i4','mnt_get_count.bb.1.i1'],['1','mnt_get_count.bb.3.i3','mnt_get_count.bb.1.i1'])
 phases={int(n):h for n,h in re.findall(r'^phase,(\d+),([^\n]+)',read('shape-1.log'),re.M)};boundaries=[]
 purposes=['initial mount reference-count scan','initial propagation master climb','outer propagation iterator','child lookup hash-chain walk','child reference-count scan','later propagation master climb']
 for n,latch,header in original:
  phase=int(n);assert phases[phase]==header;block=body.split(header+':',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',block)]
  boundaries.append(dict(phase=phase,latch=latch,native_latch=native_original[phase-1][1],header=header,fixture_edge_block='source.edge.'+n,purpose=purposes[phase-1],header_loaded_words=';'.join(map(str,loaded)),native_edges=phase_counts[phase],single_step_pending=phase_pending[phase],resumption='reload saved PHIs at this header; keep sampled mask/master and suspended caller; no prefix replay or early count decision',raw=str(raw)))
 write('boundaries.csv',boundaries)
 coverage=[]
 for label,pred in [('peer_ring',lambda r:r['topology']=='0'),('slave_chain',lambda r:r['topology']=='1'),('slave_star',lambda r:r['topology']=='2'),('branching_slave_tree',lambda r:r['topology']=='3'),('single_covering_child',lambda r:r['style']=='1'),('single_noncovering_child',lambda r:r['style']=='2'),('multiple_children',lambda r:r['style']=='3'),('mixed_child_lists',lambda r:r['style']=='4'),('missing_odd_lookup',lambda r:r['hash']=='1'),('wrong_mountpoint_decoys',lambda r:r['hash']=='2'),('root_with_children',lambda r:r['root_mode']=='1'),('root_excess_references',lambda r:r['root_mode']=='2'),('self_parent',lambda r:r['root_mode']=='3'),('namespace_null_skip',lambda r:int(r['new_at'])>=0),('reverse_cpu_offsets',lambda r:r['cpu']>=4),('partial_sum_exceeds_final_allows',lambda r:r['deferred_decisions']>0)]:
  subset=[r for r in rows if pred(r)];assert subset;coverage.append(dict(category=label,original_calls=len(subset),compiled_comparisons=len(subset)*2,reads=sum(r['reads'] for r in subset),volatile_reads=sum(r['volatile_reads'] for r in subset),backedges=sum(r['backedges'] for r in subset),deferred_decisions=sum(r['deferred_decisions'] for r in subset),positive_results=sum(r['result'] for r in subset),errors=0,raw=str(raw)))
 write('coverage.csv',coverage);write('native-edges.csv',rows);write('counts.csv',groups);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]);write('measurements.csv',measurements)
 attempts=[dict(stage='preflight',raw='results/proto-mount-busy-20261014-preflight/',outcome='four-name scope narrowed to actual three-body closure; bitmap search already inlined; source layouts and observed-clone IR checked; no KVM'),dict(stage='first separate KVM pair',raw=str(raw),outcome='428 native originals and 856 compiled comparisons match; unsplit loop rejection; step and group independently verified')]
 if (raw/'extract-failure.log.gz').exists():attempts.append(dict(stage='first report',raw=str(raw),outcome='host report rejects different first count latch suffixes i4/i3 after all execution audits; corrected report preserves both labels; no executable or guest change'))
 write('attempts.csv',attempts)
 print(json.dumps(dict(original_calls=428,compiled_comparisons=856,events=sum(r['events'] for r in rows)*2,reads=sum(r['reads'] for r in rows)*2,volatile_reads=sum(r['volatile_reads'] for r in rows)*2,source_backedges=sum(r['backedges'] for r in rows),deferred_count_decisions=sum(r['deferred_decisions'] for r in rows),errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()

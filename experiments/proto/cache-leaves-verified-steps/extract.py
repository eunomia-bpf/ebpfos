#!/usr/bin/env python3
"""Rebuild every enumeration, hardware query and saved index from retained data."""
import argparse,csv,gzip,io,json,re,struct
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
SENTINEL=0xa55a1234deadcafe;EDGE=0xffffffff

def executable(data):
 off=struct.unpack_from('<Q',data,40)[0];size,n=struct.unpack_from('<HH',data,58);sections=[struct.unpack_from('<IIQQQQIIQQ',data,off+i*size) for i in range(n)];return [data[r[4]:r[4]+r[5]] for r in sections if r[2]&4]
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--baseline',type=Path);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def read(name,base=a.raw):return gzip.decompress((base/name).read_bytes()).decode()
 def rows(name,base=a.raw):return list(csv.DictReader(io.StringIO(read(name,base))))
 def write(name,fields,data):
  with (a.out/name).open('w') as f:
   w=csv.writer(f,lineterminator='\n');w.writerow(fields);w.writerows(data)
 for name in ('control.cpp','reader.bpf.c','fixture.h','run.py'):assert (HERE/name).read_bytes()==gzip.decompress((a.raw/(name+'.gz')).read_bytes()),name
 for name in (('shape.cpp','load.cpp') if a.baseline else ('shape.cpp',)):assert (HERE/name).read_bytes()==gzip.decompress(((a.baseline or a.raw)/(name+'.gz')).read_bytes()),name
 assert read('native/control.rc.gz').strip()==read('compiled/control.rc.gz').strip()=='0'
 if a.baseline:assert read('baseline/control.rc.gz',a.baseline).strip()=='0'
 native=rows('native/cases.csv.gz');compiled=rows('compiled/cases.csv.gz');assert len(native)==606 and len(compiled)==1212
 assert rows('compiled/verdict.csv.gz')==[{'cases':'1212','admitted':'2','errors':'0'}]
 plans=[]
 for repeat in range(32):
  for leaf in (4,0x8000001d):plans.append((1,0,0,leaf,0))
 for leaf in (4,0x8000001d):
  for count in (0,1,2,7,15,16,17,31,63,127):
   for kind in (1,2,3,4,16,31):
    for upper in (0,0x80000000,0xffffffe0,0x40):plans.append((0,count,kind,leaf,upper))
 for leaf in (4,0x8000001d):
  for kind in range(1,32):plans.append((0,3,kind,leaf,0xffffffe0))
 models=[];coverage=Counter();inputs=read('native/oracle.txt.gz').splitlines();assert len(inputs)==len(plans)
 for index,(line,r,plan) in enumerate(zip(inputs,native,plans)):
  v=list(map(int,line.split()));identity,result,count=v[:3];samples=v[3:];assert identity==index and count==len(samples) and count>0
  hardware,wanted_count,kind,leaf,upper=plan;assert all(int(r[k])==x for k,x in [('id',index),('hardware',hardware),('leaf',leaf),('planned_count',wanted_count),('type',kind),('upper',upper)])
  if not hardware:
   wanted=[((upper^((n*0x9e3779b9)&0xffffffff))&~31)|((kind+n-1)%31+1) for n in range(wanted_count)]+[upper&~31];assert samples==wanted,(index,'scripted input differs')
  assert all(value<=0xffffffff and value&31 for value in samples[:-1]) and samples[-1]&31==0 and result==((count-2)&0xffffffff)
  trace=[]
  for n,value in enumerate(samples):
   trace.extend([leaf,n,value])
   if n+1<count:trace.extend([EDGE,1,0])
  for key,value in [('queries',count),('backedges',count-1),('result',result),('terminating_eax',samples[-1])]:assert int(r[key])==value,(index,key)
  assert all(int(r[k])==0 for k in ('ptrace_errors','trace_errors','provider_errors','result_errors','errors'))
  if hardware:assert int(r['original_queries'])==int(r['original_afters'])==count and int(r['steps'])>0
  models.append(dict(trace=trace,samples=samples,result=result,leaf=leaf,count=count))
  coverage['hardware_originals' if hardware else 'scripted_native_replays']+=1;coverage['hardware_queries' if hardware else 'scripted_queries']+=count
  coverage['all_native_replay_queries']+=count;coverage['all_native_replay_backedges']+=count-1;coverage['all_native_replay_events']+=len(trace)//3
  coverage['empty_enumerations']+=count==1;coverage['zero_result_streams']+=result==0;coverage['nonzero_word_null_type_exits']+=samples[-1]!=0;coverage['poisoned_high_argument_bits']+=bool(index&1)
  for value in samples[:-1]:coverage[f'valid_type_{value&31}']+=1
 hardware=rows('native/hardware.csv.gz');seen=Counter()
 for r in hardware:
  identity=int(r['id']);m=models[identity];n=seen[identity];assert plans[identity][0] and int(r['leaf'])==m['leaf'] and int(r['subleaf'])==n and int(r['eax'])==m['samples'][n];assert all(0<=int(r[k])<=0xffffffff for k in ('eax','ebx','ecx','edx'));seen[identity]+=1
 for identity in range(64):assert seen[identity]==models[identity]['count']
 pending_rows=rows('compiled/pending.csv.gz');pending_by={}
 for r in pending_rows:
  q=int(r['quantum']);identity=int(r['id']);entry=int(r['entry']);m=models[identity];assert q in (1,16);queries=q*entry;assert queries<m['count'] and int(r['events'])==2*queries
  wanted=[m['leaf']|(0xabcdef0100000000 if identity&1 else 0),0,0,0,1,SENTINEL,m['leaf'],queries-1,queries-1,(queries-2)&0xffffffff]+[0]*6
  assert [int(r[f'word{i}']) for i in range(16)]==wanted,(q,identity,entry)
  key=(q,identity);assert entry==pending_by.get(key,0)+1;pending_by[key]=entry
 for r in compiled:
  q=int(r['quantum']);identity=int(r['id']);m=models[identity];wanted=(m['count']-1)//q
  assert q in (1,16) and int(r['hardware'])==plans[identity][0] and int(r['events'])==len(m['trace'])//3 and int(r['queries'])==m['count'] and int(r['result'])==m['result']
  assert int(r['pending'])==wanted==pending_by.get((q,identity),0) and int(r['calls'])==wanted+3
  assert all(int(v)==0 for k,v in r.items() if k.endswith('_errors'))
  coverage[f'compiled_q{q}_pending']+=wanted;coverage[f'compiled_q{q}_events']+=len(m['trace'])//3;coverage[f'compiled_q{q}_pending_max']=max(coverage[f'compiled_q{q}_pending_max'],wanted)
 outline=read('outline-region.log.gz');assert 'outlined_block,cache.bb.7' in outline and 'outlined_live_out,' in outline and 'phi i32 [ -1, %cache.bb.6 ]' in outline
 scope=read('scope.ll.gz');body=scope[scope.index('define i32 @cache_leaf_region'):];body=body[:body.index('\n}')+2];assert body.count('asm sideeffect "cpuid"')==1 and re.search(r'add i32 %\d+, 1',body) and re.search(r'and i32 %\d+, 31',body)
 shape=read('shape-1.log.gz');assert '10,80,1,0,1,4' in shape and 'original_edge,1,cache.bb.7,cache.bb.7' in shape
 ir=read('1.ll.gz');step=ir[ir.index('define i64 @cache_step'):];step=step[:step.index('\n}')+2]
 assert 'i64 1, label %cache.bb.7' in step and 'store i64 4294967295, ptr %state.slot10' in step and 'store i64 %17, ptr %state.slot10' in step and '%3 = load i64, ptr %state.slot11' in step
 disasm=read('native-disassembly.log.gz');assert disasm.count('\tcpuid')==1
 for label in ('cache_query_site','cache_after_query_site','cache_edge_site'):assert f'<{label}>:' in disasm
 if a.baseline:
  comparisons=json.loads(read('executable-comparison.json.gz',a.baseline));assert comparisons['equal']=={'0':False,'1':True,'16':True,'native':True}
  for name in ('0.o.gz','1.o.gz','16.o.gz','native.o.gz'):
   equal=executable(gzip.decompress((a.raw/name).read_bytes()))==executable(gzip.decompress((a.baseline/name).read_bytes()));assert equal==(name!='0.o.gz')
 selection=json.loads(read('selection.json.gz'));assert selection['blocker']['functions']==841 and selection['blocker']['cause'].startswith('verifier_limit:') and selection['original_admission_gain']==0 and selection['new_operations']==0
 measurements=[]
 for r in rows('compiled/admission.csv.gz'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log.gz');match=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert match and int(match[2])==1000000
  if q:assert int(r['rc'])==0 and "('cache_step') is safe for any args that match its prototype" in log
  else:assert (int(r['rc'])==-13 and "invalid mem access 'mem_or_null'" in log) or (int(r['rc'])==-7 and 'The sequence of 8193 jumps is too complex.' in log)
  measurements.append(['01',q,'split' if q else 'uncut missing NULL guard' if int(r['rc'])==-13 else 'uncut guarded',r['rc'],match[1],match[2],r['instructions'],r['jit_bytes'],r['map_bytes'],606 if q else 0,coverage[f'compiled_q{q}_pending'] if q else 0])
 if a.baseline:
  log=read('baseline/verifier.log.gz',a.baseline);match=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);r=rows('baseline/admission.csv.gz',a.baseline)[0];assert match and int(match[2])==1000000 and r['rc']=='-7' and 'The sequence of 8193 jumps is too complex.' in log
  measurements.append(['02',0,'uncut guarded',r['rc'],match[1],match[2],0,0,0,0,0])
 write('measurements.csv',['attempt','calls_per_entry','form','load_rc','processed','limit','bpf_slots','jit_bytes','map_bytes','comparisons','pending_returns'],measurements)
 write('native.csv',list(native[0]),([r[k] for k in native[0]] for r in native));write('hardware.csv',list(hardware[0]),([r[k] for k in hardware[0]] for r in hardware));write('cases.csv',list(compiled[0]),([r[k] for k in compiled[0]] for r in compiled));write('coverage.csv',['fact','count'],sorted(coverage.items()))
 write('saved-state.csv',['word','bytes','definition'],[[0,8,'operation argument transport word;low32 captured once'],[1,8,'unused'],[2,8,'unused'],[3,8,'unused'],[4,8,'phase:0 initial;1 retry;2 complete'],[5,8,'zero-extended i32 pre-increment live-out;sentinel pending'],[6,8,'captured operation truncated to i32 then zero-extended'],[7,8,'cache.bb.7.v1=current queried subleaf;zero-extended i32'],[8,8,'cache.bb.7.v0 header PHI;initial 0xffffffff;word7 on taken edge'],[9,8,'header PHI reload before increment;retained for outline exit']])
 write('boundaries.csv',['phase','original_block','cut_edge','condition','edge_copy','resume','live_out'],[[1,'31 / cache.bb.7','source.edge.1 -> cache.bb.7','CPUID EAX &31 is nonzero','word7 -> word8 through i32;then phase1','header loads word8;refreshes word9;increments;fresh CPUID using word6','word9 pre-increment index;not word7 terminating-query index']])
 write('priority.csv',['wk_run','function','cause','overlapping_busybox_paths','scope','original_admission_gain'],[['wk-20261013T221458Z','cacheinfo_amd_init_llc_id',selection['blocker']['cause'],841,'outlined enumeration only;parent and live BPF CPUID unexecuted',0],['wk-20261013T184705Z-busybox-worklist','cacheinfo_amd_init_llc_id','verifier_limit: BPF program is too large. Processed # insn',841,'recorded shared closure;not direct trace executions',0]])
 write('attempts.csv',['raw','stage','result'],[[str(a.raw.parent/'proto-cache-leaves-20261014-preflight'),'focused canonical extraction','success;no KVM'],[str(a.raw),'separate native and compiled KVM','64 originals;606 native replays;1212 split comparisons;zero errors;uncut control stops early on nullable record'],[str(a.baseline) if a.baseline else str(a.raw),'guarded uncut admission','8193-jump rejection;retained split/native functional evidence;see actual work in measurements']])
 context=json.loads(read('context.json.gz'));write('context.csv',['key','value'],sorted(context.items()))
 for f in a.out.glob('*.csv'):assert f.stat().st_size<=1000000,f
 print(json.dumps(dict(originals=64,native_replay_streams=606,compiled_comparisons=1212,pending_records=len(pending_rows),coverage=dict(coverage),csv_bytes=sum(f.stat().st_size for f in a.out.glob('*.csv'))),sort_keys=True))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Reconstruct every byte, read, back edge and saved prefix cursor."""
import argparse,csv,gzip,io,json,re,struct
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000;RESULT=0xa55a1234deadcafe;CURSOR=0x55aa7799badcafe0;EDGE=0xffffffff

def is_prefix(v):return v in (0x67,0xf0) or v&0xf0==0x40
def plans():
 out=[]
 for length in (0,1,2,7,15,16,17,31,63,127,255):
  for pattern in range(8):
   for terminal in (0,15,0xd6,0x70,0x7f,0x90,0xff):out.append((length,pattern,terminal))
 for terminal in range(256):
  if not is_prefix(terminal):
   for length in (0,17):out.append((length,terminal%8,terminal))
 for pattern in range(8):
  for terminal in (0,15):out.append((1024,pattern,terminal))
 return out

def prefix_byte(identity,pattern,n):
 if pattern==0:return 0x67
 if pattern==1:return 0xf0
 if pattern==2:return 0x40+(n&15)
 if pattern==3:return 0xf0 if n&1 else 0x67
 if pattern==4:return 0x40+((n*5)&15) if n%3 else 0x67
 if pattern==5:return 0x40+((n*7)&15) if n%3 else 0xf0
 if pattern==6:
  x=(n+identity)%18;return 0x40+x if x<16 else 0x67 if x==16 else 0xf0
 return (0x4f,0x40,0x67,0xf0,0x41,0x48)[n%6]

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def read(name):return gzip.decompress((a.raw/name).read_bytes()).decode()
 def rows(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,fields,data):
  with (a.out/name).open('w') as f:
   w=csv.writer(f,lineterminator='\n');w.writerow(fields);w.writerows(data)
 for name in ('shape.cpp','control.cpp','reader.bpf.c','fixture.h','run.py'):assert (HERE/name).read_bytes()==gzip.decompress((a.raw/(name+'.gz')).read_bytes()),name
 assert read('native/control.rc.gz').strip()==read('compiled/control.rc.gz').strip()=='0'
 native=rows('native/cases.csv.gz');compiled=rows('compiled/cases.csv.gz');cases=plans();assert len(cases)==len(native)==1108 and len(compiled)==2216
 assert rows('compiled/verdict.csv.gz')==[{'cases':'2216','admitted':'2','errors':'0'}]
 model=[];coverage=Counter();classes=Counter()
 for identity,((length,pattern,terminal),r) in enumerate(zip(cases,native)):
  data=bytearray(((i*73+identity*11)^0xa5)&255 for i in range(2048));off=identity%8
  for n in range(length):data[off+n]=prefix_byte(identity,pattern,n)
  data[off+length]=terminal;data[off+length+1:off+length+3]=bytes([0xf0,0x40]);trace=[]
  for n in range(length+1):
   value=data[off+n];trace.extend([off+n,1,value])
   if is_prefix(value):
    assert n<length;trace.extend([EDGE,0,1]);classes['ASOP' if value==0x67 else 'LOCK' if value==0xf0 else f'REX_{value:02x}']+=1
   else:assert n==length
  for key,val in [('id',identity),('prefixes',length),('pattern',pattern),('terminal',terminal),('start',off),('result',terminal),('cursor',off+length+1),('events',len(trace)//3),('reads',length+1),('backedges',length)]:assert int(r[key])==val,(identity,key)
  assert all(int(v)==0 for k,v in r.items() if k.endswith('_errors') or k=='errors')
  model.append(dict(data=data,off=off,trace=trace,result=terminal,cursor=off+length+1,length=length))
  coverage['native_originals']+=1;coverage['native_reads']+=length+1;coverage['native_edges']+=length;coverage['native_events']+=len(trace)//3
  coverage['over_15_prefix_streams']+=length>15;coverage['empty_prefix_streams']+=length==0;coverage['zero_byte_results']+=terminal==0;coverage['high_bit_results']+=terminal>=128;coverage['nonprefix_66_results']+=terminal==0x66;coverage['nonprefix_f2_f3_results']+=terminal in (0xf2,0xf3);coverage['1024_prefix_streams']+=length==1024
 # The native oracle includes every event, rather than only controller counts.
 raw=gzip.decompress((a.raw/'native/oracle.bin.gz').read_bytes());pos=0
 for identity,m in enumerate(model):
  header=struct.unpack_from('<4Q',raw,pos);pos+=32;assert header==(identity,m['result'],m['cursor'],len(m['trace'])//3)
  count=len(m['trace']);actual=struct.unpack_from(f'<{count}Q',raw,pos);pos+=count*8;assert list(actual)==m['trace']
 assert pos==len(raw)
 raw=gzip.decompress((a.raw/'compiled/events.bin.gz').read_bytes());pos=0
 for q in (1,16):
  for identity,m in enumerate(model):
   header=struct.unpack_from('<5Q',raw,pos);pos+=40;assert header==(q,identity,m['result'],m['cursor'],len(m['trace'])//3)
   count=len(m['trace']);actual=struct.unpack_from(f'<{count}Q',raw,pos);pos+=count*8;assert list(actual)==m['trace']
 assert pos==len(raw)
 pending_by={};pending_count=0
 for r in rows('compiled/pending.csv.gz'):
  q=int(r['quantum']);identity=int(r['id']);entry=int(r['entry']);m=model[identity];assert q in (1,16);consumed=q*entry;assert consumed<=m['length'] and int(r['events'])==2*consumed
  start=BASE+m['off'];next_cursor=start+consumed;wanted=[start,CURSOR,0,0,1,RESULT,start,next_cursor,m['data'][m['off']+consumed-1],next_cursor]+[0]*14
  assert [int(r[f'word{i}']) for i in range(24)]==wanted,(q,identity,entry)
  key=(q,identity);assert entry==pending_by.get(key,0)+1;pending_by[key]=entry;pending_count+=1
 for r in compiled:
  q=int(r['quantum']);identity=int(r['id']);m=model[identity];wanted=m['length']//q
  assert q in (1,16) and int(r['events'])==len(m['trace'])//3 and int(r['reads'])==m['length']+1 and int(r['result'])==m['result'] and int(r['cursor'])==m['cursor']
  assert int(r['pending'])==wanted==pending_by.get((q,identity),0) and int(r['calls'])==wanted+3
  assert all(int(v)==0 for k,v in r.items() if k.endswith('_errors'))
  coverage[f'compiled_q{q}_pending']+=wanted;coverage[f'compiled_q{q}_events']+=len(m['trace'])//3;coverage[f'compiled_q{q}_pending_max']=max(coverage[f'compiled_q{q}_pending_max'],wanted)
 outline=read('outline-region.log.gz');assert all('outlined_block,bug.bb.'+str(i) in outline for i in (1,2,3))
 scope=read('scope.ll.gz');body=scope[scope.index('define i64 @bug_prefix_region'):];body=body[:body.index('\n}')+2];assert body.count('load i8, ptr')==1 and 'i8 103' in body and 'i8 -16' in body and re.search(r'and i8 %\d+, -16',body) and 'asm ' not in body
 shape=read('shape-1.log.gz');assert '10,80,1,0,1,4' in shape and 'original_edge,1,bug.bb.3,bug.bb.1' in shape
 ir=read('1.ll.gz');step=ir[ir.index('define i64 @prefix_step'):];step=step[:step.index('\n}')+2]
 assert 'i64 1, label %bug.bb.1' in step and 'store i64 %12, ptr %state.slot12' in step and '%4 = load i64, ptr %state.slot11' in step and 'zext i8 %5 to i64' in step
 selection=json.loads(read('selection.json.gz'));assert selection['blocker']['functions']==841 and selection['blocker']['cause'].startswith('loop_bound:') and selection['original_admission_gain']==0 and selection['new_operations']==0
 measurements=[]
 for r in rows('compiled/admission.csv.gz'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log.gz');match=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert match and int(match[2])==1000000
  if q:assert int(r['rc'])==0 and "('prefix_step') is safe for any args that match its prototype" in log
  else:assert int(r['rc'])!=0 and ('infinite loop detected' in log or '8193 jumps' in log)
  measurements.append([q,r['rc'],match[1],match[2],r['instructions'],r['jit_bytes'],r['map_bytes'],1108 if q else 0,coverage[f'compiled_q{q}_pending'] if q else 0])
 write('measurements.csv',['calls_per_entry','load_rc','processed','limit','bpf_slots','jit_bytes','map_bytes','comparisons','pending_returns'],measurements)
 write('native.csv',list(native[0]),([r[k] for k in native[0]] for r in native));write('cases.csv',list(compiled[0]),([r[k] for k in compiled[0]] for r in compiled));write('coverage.csv',['fact','count'],sorted(coverage.items()));write('prefix-classes.csv',['class','native_consumed_bytes'],sorted(classes.items()))
 write('saved-state.csv',['word','bytes','definition'],[[0,8,'input start address argument'],[1,8,'completed next-byte address;cursor sentinel while pending'],[2,8,'unused'],[3,8,'unused'],[4,8,'phase:0 initial;1 retry;2 complete'],[5,8,'first nonprefix byte zero-extended;result sentinel while pending'],[6,8,'capture.v0 original start address'],[7,8,'bug.bb.1.v1:address after the byte just read'],[8,8,'bug.bb.1.v5:already-read byte zero-extended from i8'],[9,8,'bug.bb.1.v0 header PHI:word6 initially;word7 on taken edge']])
 write('boundaries.csv',['phase','original_latch','header','cut_edge','condition','edge_copy','resume','outputs'],[[1,'.preheader.backedge / bug.bb.3','.preheader / bug.bb.1','source.edge.1 -> bug.bb.1','byte=0x67 or0xf0 or(byte&0xf0)=0x40','word7 -> word9;then phase1','load next byte at saved word9;increment once','word1=word7 cursor;word5=word8 byte;only on nonprefix exit']])
 write('priority.csv',['wk_run','function','cause','overlapping_busybox_paths','scope','original_admission_gain'],[['wk-20261013T221458Z','handle_bug',selection['blocker']['cause'],841,'outlined prefix scanner only;later decoding and trap/IRQ paths unexecuted',0],['wk-20261013T184705Z-busybox-worklist','handle_bug','loop_bound: infinite loop detected at insn #',841,'recorded shared closure;not direct trace executions',0]])
 first=a.raw.parent/'proto-bug-prefix-20261014-01';assert 'Expected source entry edge' in gzip.decompress((first/'failure.log.gz').read_bytes()).decode()
 write('attempts.csv',['raw','stage','result'],[[str(a.raw.parent/'proto-bug-prefix-20261014-preflight'),'focused canonical extraction','success;no KVM'],[str(first),'host region outline','failed before KVM:conditional outside predecessor is not a single-successor preheader'],[str(a.raw),'separate native and compiled KVM','1108 originals;2216 compiled comparisons;zero errors']])
 context=json.loads(read('context.json.gz'));write('context.csv',['key','value'],sorted(context.items()))
 for f in a.out.glob('*.csv'):assert f.stat().st_size<=1000000,f
 print(json.dumps(dict(originals=1108,compiled_comparisons=2216,pending_records=pending_count,coverage=dict(coverage),classes=dict(classes),csv_bytes=sum(f.stat().st_size for f in a.out.glob('*.csv'))),sort_keys=True))
if __name__=='__main__':main()

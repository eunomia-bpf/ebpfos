#!/usr/bin/env python3
"""Check byte preservation, overlap and actual target field access widths."""
import argparse,ctypes,gzip,json,re,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 commands=[]
 def run(label,argv):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True);commands.append(dict(label=label,argv=argv,rc=r.returncode));(a.out/(label+'.log.gz')).write_bytes(gzip.compress((r.stdout+r.stderr).encode()));r.check_returncode();return r.stdout
 reference='''struct record {void *pointer;unsigned count;unsigned char flag;unsigned char bytes[3];unsigned long last;};
struct bits {unsigned a:1;unsigned b:31;unsigned c;};
struct outsidebits {unsigned a,b;unsigned c:1;};
struct alternatives {union {unsigned a;unsigned short b[4];} u;unsigned tail;};
void outsidebits_ref(struct outsidebits*p){} void alternatives_ref(struct alternatives*p){}
void record_ref(struct record*p){} void bits_ref(struct bits*p){}'''
 (a.out/'reference.c').write_text(reference)
 run('reference',['clang-18','-target','bpf','-O1','-g','-c',a.out/'reference.c','-o',a.out/'reference.o'])
 cases=[('copy', 'memcpy',24,'record','record',0,0,False,1),
 ('inline_copy','memcpy.inline',24,'record','record',0,0,False,1),
 ('source_only','memcpy',24,'','record',0,0,False,1),
 ('destination_only','memcpy',24,'record','',0,0,False,1),
 ('partial','memcpy',13,'record','record',0,0,False,1),
 ('unaligned','memcpy',15,'record','record',1,2,False,1),
 ('move','memmove',24,'record','record',0,0,False,1),
 ('move_forward','memmove',16,'record','record',0,1,False,1),
 ('move_backward','memmove',16,'record','record',1,0,False,1),
 ('same_move','memmove',16,'record','record',0,0,False,1),
 ('outside_bits','memcpy',8,'outsidebits','outsidebits',0,0,False,1),
 ('union_copy','memcpy',12,'alternatives','alternatives',0,0,False,1),
 ('unknown','memcpy',24,'','',0,0,False,0),
 ('scalar_span','memcpy',8,'record','record',0,0,False,0),
 ('zero','memcpy',0,'record','record',0,0,False,0),
 ('dynamic','memcpy','%n','record','record',0,0,False,0),
 ('volatile','memcpy',24,'record','record',0,0,True,0),
 ('outside','memcpy',25,'record','record',0,0,False,0),
 ('bits','memcpy',8,'bits','bits',0,0,False,0),
 ('large','memcpy',1025,'record','record',0,0,False,0)]
 ir='target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-f80:128-n8:16:32:64-S128"\n'
 for op in ['memcpy','memcpy.inline','memmove']:
  ir+='declare void @llvm.'+op+'.p0.p0.i64(ptr,ptr,i64'+(' immarg'if op=='memcpy.inline'else'')+',i1 immarg)\n'
 for n,op,size,dest,source,doff,soff,vol,expected in cases:
  arg=lambda name,record:'ptr '+('"test.record"="'+record+'" 'if record else'')+'%'+name
  ir+='define void @'+n+'('+arg('dest',dest)+','+arg('source',source)+(',i64 %n'if size=='%n'else'')+') {\n'
  ir+=f'%d=getelementptr i8,ptr %dest,i64 {doff}\n%s=getelementptr i8,ptr %source,i64 {soff}\n'
  ir+=f'call void @llvm.{op}.p0.p0.i64(ptr align 1 %d,ptr align 1 %s,i64 {size},i1 '+('true'if vol else'false')+')\nret void\n}\n'
 (a.out/'before.ll').write_text(ir)
 counts=json.loads(run('lower',[a.tool.resolve(),a.out/'before.ll',a.out/'reference.o',a.out/'after.bc']))
 actual={x['function']:x['lowered']for x in counts}
 for row in cases:assert actual[row[0]]==row[-1],(row,actual[row[0]])
 repeat=json.loads(run('repeat',[a.tool.resolve(),a.out/'after.bc',a.out/'reference.o',a.out/'repeat.bc']));assert not any(x['lowered']for x in repeat)
 run('unchanged',['llvm-diff-18',a.out/'after.bc',a.out/'repeat.bc'])
 for arm in ['before','after']:
  run(arm+'-host',['clang-18','-O2','-shared','-fPIC',a.out/('before.ll'if arm=='before'else'after.bc'),'-o',a.out/(arm+'.so')])
 libs=[ctypes.CDLL(str((a.out/(s+'.so')).resolve()))for s in ['before','after']];pairs=0
 for row in cases:
  name,op,size,dest,source,doff,soff,vol,expected=row
  if name in ['outside','bits','large']:continue
  for seed in range(256):
   results=[]
   for lib in libs:
    x=(ctypes.c_ubyte*64)(*((seed+i*19)&255 for i in range(64)));y=(ctypes.c_ubyte*64)(*((seed*7+i*13)&255 for i in range(64)))
    fn=getattr(lib,name);fn.restype=None
    same=name in ['move_forward','move_backward','same_move']
    if size=='%n':fn.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_uint64];fn(x,x if same else y,seed%25)
    else:fn.argtypes=[ctypes.c_void_p,ctypes.c_void_p];fn(x,x if same else y)
    results.append((bytes(x),bytes(y)))
   assert results[0]==results[1],(name,seed);pairs+=1
 # Inspect actual optimized target instructions for the simple record copy.
 run('extract',['llvm-extract-18','--func=copy',a.out/'after.bc','-o',a.out/'copy.bc'])
 run('codegen',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',a.out/'copy.bc','-o',a.out/'copy.o'])
 dis=run('disassemble',['llvm-objdump-18','-d',a.out/'copy.o'])
 cuts=[0,8,12,13,16,24];accesses=0
 for bits,offset in re.findall(r'\*\(u(8|16|32|64) \*\)\(r[12] \+ (0x[0-9a-f]+|[0-9]+)\)',dis):
  offset=int(offset,0);width=int(bits)//8;assert any(offset>=lo and offset+width<=hi for lo,hi in zip(cuts,cuts[1:])),(offset,width,dis);accesses+=1
 assert accesses>=10,dis
 atomic='declare void @llvm.memcpy.element.unordered.atomic.p0.p0.i64(ptr,ptr,i64,i32 immarg)\ndefine void @atomic_copy(ptr "test.record"="record" %d,ptr "test.record"="record" %s) { call void @llvm.memcpy.element.unordered.atomic.p0.p0.i64(ptr align 8 %d,ptr align 8 %s,i64 16,i32 8)\nret void }\n'
 (a.out/'atomic.ll').write_text(atomic)
 atomic_counts=json.loads(run('atomic',[a.tool.resolve(),a.out/'atomic.ll',a.out/'reference.o',a.out/'atomic-after.bc']))
 assert atomic_counts==[dict(function='atomic_copy',lowered=0)],atomic_counts
 run('atomic-unchanged',['llvm-diff-18',a.out/'atomic.ll',a.out/'atomic-after.bc'])
 special='declare void @llvm.memcpy.p1.p0.i64(ptr addrspace(1),ptr,i64,i1 immarg)\ndefine void @special_copy(ptr addrspace(1) "test.record"="record" %d,ptr "test.record"="record" %s) { call void @llvm.memcpy.p1.p0.i64(ptr addrspace(1) align 8 %d,ptr align 8 %s,i64 24,i1 false)\nret void }\n'
 (a.out/'special.ll').write_text(special)
 special_counts=json.loads(run('special',[a.tool.resolve(),a.out/'special.ll',a.out/'reference.o',a.out/'special-after.bc']))
 assert special_counts==[dict(function='special_copy',lowered=0)],special_counts
 run('special-unchanged',['llvm-diff-18',a.out/'special.ll',a.out/'special-after.bc'])
 (a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
 result=dict(cases=len(cases)+2,host_state_pairs=pairs,differences=0,target_field_accesses=accesses,repeat_unchanged=True)
 (a.out/'counts.json').write_text(json.dumps(result));print(json.dumps(result))
if __name__=='__main__':main()

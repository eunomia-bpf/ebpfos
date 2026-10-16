#!/usr/bin/env python3
"""Local record selections preserve values, memory, pointer fields and ordering."""
import argparse,ctypes,json,subprocess,csv,random
from pathlib import Path
HEADER='''target triple = "bpf"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
%record = type { [16 x i64], ptr }
declare void @llvm.memset.p0.i64(ptr, i8, i64, i1 immarg)
declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1 immarg)
declare void @llvm.lifetime.start.p0(i64 immarg, ptr nocapture)
declare void @escape(ptr)
@escaped = global ptr null
'''
def fixture(mode):
 n=3 if mode=='three-way' else 2;size=16 if mode=='small' else 136
 lines=[HEADER,'define i64 @subject(i32 %choice, i64 %x, ptr %out) {','entry:']
 for i in range(n):
  lines += [f'%a{i} = alloca %record, align 8' if mode!='small' else f'%a{i} = alloca [2 x i64], align 8',f'call void @llvm.memset.p0.i64(ptr %a{i}, i8 0, i64 {size}, i1 false)']
  if mode!='small':lines += [f'%q{i} = getelementptr i8, ptr %a{i}, i64 128',f'store ptr %out, ptr %q{i}, align 8']
 lines += ['switch i32 %choice, label %arm0 [ '+ ' '.join(f'i32 {i}, label %arm{i}' for i in range(1,n))+' ]']
 for i in range(n):lines += [f'arm{i}:','br label %join']
 incoming=['%out' if mode=='external' and i==0 else '%a0' if mode=='same-object' else f'%a{i}' for i in range(n)]
 lines += ['join:','%p = phi ptr '+', '.join(f'[ {incoming[i]}, %arm{i} ]' for i in range(n))]
 if mode=='loop':lines += ['br label %loop','loop:','%iteration = phi i64 [ 0, %join ], [ %next, %loop_tail ]','%acc = phi i64 [ 0, %join ], [ %acc_next, %loop_tail ]','%iter_x = add i64 %x, %iteration']
 if mode=='escape':lines += ['call void @escape(ptr %p)']
 elif mode=='pointer-value':lines += ['store ptr %p, ptr @escaped']
 elif mode=='address-observer':lines += ['%bits = ptrtoint ptr %p to i64','store i64 %bits, ptr %out']
 elif mode=='lifetime':lines += ['call void @llvm.lifetime.start.p0(i64 136, ptr %p)']
 offset='-8' if mode=='negative' else '136' if mode=='outside' else '8'
 if mode=='variable':lines += ['%index = and i64 %x, 7','%offset = shl i64 %index, 3','%field = getelementptr i8, ptr %p, i64 %offset']
 else:lines += [f'%field = getelementptr i8, ptr %p, i64 {offset}']
 volatile='volatile ' if mode=='volatile' else ''
 if mode=='atomic':lines += ['store atomic i64 %x, ptr %field seq_cst, align 8','%v = load atomic i64, ptr %field seq_cst, align 8']
 elif mode=='atomic-rmw':lines += ['%v = atomicrmw add ptr %field, i64 %x seq_cst']
 else:lines += [f'store {volatile}i64 %x, ptr %field, align 8',f'%v = load {volatile}i64, ptr %field, align 8']
 if mode=='memcpy':lines += ['%dst = getelementptr i8, ptr %p, i64 16','call void @llvm.memcpy.p0.p0.i64(ptr %dst, ptr %field, i64 8, i1 false)','%copied = load i64, ptr %dst, align 8','%sum = add i64 %v, %copied']
 else:lines += ['%sum = add i64 %v, 11']
 if mode not in ['small','outside','negative','external']:
  lines += ['%qp = getelementptr i8, ptr %p, i64 128','%dest = load ptr, ptr %qp, align 8','store i64 %sum, ptr %dest, align 8']
 if mode=='loop':
  lines=[x.replace('i64 %x, ptr %field','i64 %iter_x, ptr %field') for x in lines]
  lines += ['%acc_next = add i64 %acc, %sum','%next = add i64 %iteration, 1','%more = icmp ult i64 %next, 31','br i1 %more, label %loop_tail, label %loop_exit','loop_tail:','br label %loop','loop_exit:']
 lines += ['%z0p = getelementptr i8, ptr %a0, i64 8','%z0 = load i64, ptr %z0p, align 8','%z1p = getelementptr i8, ptr %a1, i64 8','%z1 = load i64, ptr %z1p, align 8','%result = xor i64 %z0, %z1','%ret = add i64 %result, %sum','ret i64 %ret','}']
 return '\n'.join(lines).replace('%ret = add i64 %result, %sum','%ret = add i64 %result, %acc_next')+'\n' if mode=='loop' else '\n'.join(lines)+'\n'
def main():
 p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 def run(label,argv):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True);(a.out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(label=label,argv=argv,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands));r.check_returncode();return r.stdout
 positive=['scalar','volatile','atomic','memcpy','three-way','loop'];negative=['small','external','same-object','escape','pointer-value','address-observer','lifetime','negative','outside','variable','atomic-rmw']
 for mode in positive+negative:
  d=a.out/mode;d.mkdir(exist_ok=True);source=d/'source.ll';source.write_text(fixture(mode));out=d/'after.bc'
  text=run(mode,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=function(ebpfos-stack-record-choices),verify',source,'-o',out]);changed='stack_record_choices subject' in text;assert changed==(mode in positive),(mode,text)
  if not changed:run(mode+'-unchanged',['llvm-diff-18',source,out])
  again=d/'again.bc';repeat=run(mode+'-repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=function(ebpfos-stack-record-choices),verify',out,'-o',again]);assert 'stack_record_choices' not in repeat;run(mode+'-repeat-diff',['llvm-diff-18',out,again])
  pairs=0
  if mode in positive:
   modules=[]
   for arm,bc in [('before',source),('after',out)]:
    so=d/(arm+'.so');run(mode+'-'+arm,['clang-18','-target','x86_64-linux-gnu','-shared','-fPIC','-O2',bc,'-o',so]);lib=ctypes.CDLL(str(so.resolve()));f=lib.subject;f.argtypes=[ctypes.c_uint32,ctypes.c_uint64,ctypes.POINTER(ctypes.c_uint64)];f.restype=ctypes.c_uint64;modules.append(f)
   rng=random.Random(20261016);values=[0,1,(1<<64)-1,1<<63,*[rng.getrandbits(64) for _ in range(2044)]]
   for choice in range(3):
    for value in values:
     buffers=[(ctypes.c_uint64*4)(3,5,7,11) for _ in modules];returns=[f(choice,value,b) for f,b in zip(modules,buffers)];assert returns[0]==returns[1] and bytes(buffers[0])==bytes(buffers[1]),(mode,choice,value,returns);pairs+=1
  rows.append(dict(case=mode,changed=changed,host_pairs=pairs,idempotent=True))
 with (a.out/'controls.csv').open('w')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 print(json.dumps(dict(controls=len(rows),positive=len(positive),negative=len(negative),host_pairs=sum(x['host_pairs'] for x in rows))))
if __name__=='__main__':main()

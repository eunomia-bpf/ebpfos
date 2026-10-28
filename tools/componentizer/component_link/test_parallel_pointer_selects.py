"""Pointer-swap eligibility and source-effect controls; no timing."""

import argparse,ctypes,gzip,json,subprocess

from pathlib import Path

commands=[]

def run(label,argv):
 argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True);commands.append(dict(label=label,argv=argv,rc=r.returncode));(a.out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));(a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));r.check_returncode();return (r.stdout+r.stderr).decode()

source='''target triple = "bpf"
declare void @record(ptr)
define i64 @swap(i1 %c, i1 %d, ptr %a, ptr %b) {
 %p=select i1 %c,ptr %a,ptr %b, !ebpfos.btf.pointee !0, !prof !1
 %q=select i1 %c,ptr %b,ptr %a, !ebpfos.btf.pointee !0
 call void @record(ptr %p)
 %x=load volatile i64,ptr %p
 %y=load volatile i64,ptr %q
 %sum=add i64 %x,%y
 store volatile i64 %sum,ptr %p
 call void @record(ptr %q)
 ret i64 %sum
}
!0=!{!"struct.item"}
!1=!{!"branch_weights",i32 20,i32 10}
'''

rows=[]

libraries=[]

count=0


def main():
    global a, alias, answer, cases, condition, count, first, fn, form, got, input_name, ir, lib, line, log, name, original, p, results, second, text, values, want, x, y
    p=argparse.ArgumentParser()
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    cases=[('swap',source,1),('different-condition',source.replace('%q=select i1 %c','%q=select i1 %d'),0),('same-order',source.replace('%q=select i1 %c,ptr %b,ptr %a','%q=select i1 %c,ptr %a,ptr %b'),0),('no-call',source.replace('call void @record(ptr %p)','').replace('call void @record(ptr %q)',''),0),('one-result-dead-after-call',source.replace('%x=load volatile i64,ptr %p','%x=load volatile i64,ptr %q').replace('store volatile i64 %sum,ptr %p','store volatile i64 %sum,ptr %q'),0),('barrier-only',source.replace('call void @record(ptr %p)','call void asm sideeffect "", "~{memory}"()').replace('call void @record(ptr %q)',''),0),('different-block',source.replace(' %q=select',' br label %next\nnext:\n %q=select'),0),('poison-condition',source.replace('select i1 %c','select i1 poison'),1)]
    for name,text,want in cases:
     (a.out/(name+'.ll')).write_text(text);log=run(name,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-component-elf,verify',a.out/(name+'.ll'),'-o',a.out/(name+'.bc')]);ir=run(name+'-read',['llvm-dis-18',a.out/(name+'.bc'),'-o','-']);got=log.count('parallel_pointer_selections ');assert got==want,(name,log,ir)
     if want:
      assert 'freeze i1' in ir and ir.count('phi ptr')==2
      assert sum('phi ptr' in line and '!ebpfos.btf.pointee' in line for line in ir.splitlines())==2
      assert not any('phi ptr' in line and '!prof' in line for line in ir.splitlines())
     assert ir.count('load volatile')==text.count('load volatile') and ir.count('store volatile')==text.count('store volatile')
     rows.append(dict(case=name,rewritten=got,expected=want,passed=True))
    run('repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-component-elf,verify',a.out/'swap.bc','-o',a.out/'twice.bc'])
    run('idempotent',['llvm-diff-18',a.out/'swap.bc',a.out/'twice.bc'])
    run('native',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-mtriple=x86_64-pc-linux-gnu','-passes=ebpfos-component-elf,verify',a.out/'swap.ll','-o',a.out/'native.bc'])
    original=source.replace('target triple = "bpf"','target triple = "x86_64-pc-linux-gnu"')
    (a.out/'native-before.ll').write_text(original)
    run('native-unchanged',['llvm-diff-18',a.out/'native-before.ll',a.out/'native.bc'])
    (a.out/'record.cpp').write_text('''extern "C" {
unsigned calls; unsigned long long trace[2];
void record(unsigned long long *p){trace[calls++]=*p;*p+=3;}
void reset(){calls=0;trace[0]=trace[1]=0;}
}
''')
    for form,input_name in [('before','swap.ll'),('after','swap.bc')]:
     run(form+'-library',['clang++-18','-target','x86_64-linux-gnu','-shared','-fPIC','-O0','-Wl,-Bsymbolic',a.out/input_name,a.out/'record.cpp','-o',a.out/(form+'.so')]);libraries.append(ctypes.CDLL(str((a.out/(form+'.so')).resolve())))
    for condition in [False,True]:
     for alias in [False,True]:
      for x in [0,1,7,(1<<63)-1,(1<<64)-1]:
       for y in [0,1,9,(1<<63),(1<<64)-2]:
        results=[]
        for lib in libraries:
         lib.reset();values=(ctypes.c_uint64*2)(x,y);first=ctypes.cast(values,ctypes.POINTER(ctypes.c_uint64));second=first if alias else ctypes.cast(ctypes.byref(values,8),ctypes.POINTER(ctypes.c_uint64));fn=lib.swap;fn.argtypes=[ctypes.c_bool,ctypes.c_bool,ctypes.POINTER(ctypes.c_uint64),ctypes.POINTER(ctypes.c_uint64)];fn.restype=ctypes.c_uint64
         answer=fn(condition,False,first,second);results.append((answer,tuple(values),ctypes.c_uint.in_dll(lib,'calls').value,tuple((ctypes.c_uint64*2).in_dll(lib,'trace'))))
        assert results[0]==results[1],(condition,alias,x,y,results);count+=1
    (a.out/'summary.json.gz').write_bytes(gzip.compress(json.dumps(dict(eligibility=rows,host_effect_cases=count,differences=0,idempotent=True,native_unchanged=True,stock_admission_claim=False)).encode()))
    print(json.dumps(dict(eligibility=len(rows),host_effect_cases=count,differences=0)))

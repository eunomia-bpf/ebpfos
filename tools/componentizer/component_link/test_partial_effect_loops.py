"""Exact trip/effect/order controls for bounded partial source unrolling."""

import argparse,ctypes,gzip,json,subprocess

from pathlib import Path

commands=[]

def run(name,args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);commands.append(dict(name=name,argv=args,rc=r.returncode));(a.out/(name+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));(a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));r.check_returncode();return (r.stdout+r.stderr).decode()

def source(count='100',attrs='optsize',hint='',event='call void @event(i64 %value)',store=True,large=False):
 body='''target triple = "bpf"
declare void @event(i64) nounwind
'''
 body+='define void @effect(ptr %out,i64 %seed,i64 %n,i1 %enter) nounwind '+attrs+' {\nentry:\n br i1 %enter,label %pre,label %exit\npre:\n br label %loop\nloop:\n %i=phi i64 [0,%pre],[%next,%loop]\n %slot=getelementptr i64,ptr %out,i64 %i\n %value=add i64 %seed,%i\n'
 if store:body+=' store volatile i64 %value,ptr %slot,align 8\n'
 body+=' '+event+'\n'
 if large:
  for i in range(35):body+=' %extra'+str(i)+'=load volatile i64,ptr %slot,align 8\n'
 body+=' %next=add nuw nsw i64 %i,1\n %again=icmp ult i64 %next,'+count+'\n br i1 %again,label %loop,label %done'+(', !llvm.loop !0' if hint else '')+'\ndone:\n %tail=getelementptr i64,ptr %out,i64 1024\n store volatile i64 %seed,ptr %tail,align 8\n br label %exit\nexit:\n ret void\n}\n'
 if hint:body+='!0=distinct !{!0,!1}\n!1=!{!"'+hint+'"}\n'
 return body

rows=[]

libs=[]

count=0


def main():
    global a, atomic, cases, count, enter, events, got, i, ir, lib, log, n, name, p, path, results, seed, text, values, want
    p=argparse.ArgumentParser()
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    cases=[('sixteen',source('16'),1),('sixty-four',source('64'),1),('hundred',source(),1),('nonmultiple',source('99'),0),('unknown',source('%n'),0),('no-store',source(store=False),0),('source-disable',source(hint='llvm.loop.unroll.disable'),0),('size',source(attrs='minsize optsize'),0),('optnone',source(attrs='optnone noinline'),0),('large',source(large=True),0),('cannot-duplicate',source().replace('@event(i64) nounwind','@event(i64) nounwind noduplicate'),0),('convergent',source().replace('@event(i64) nounwind','@event(i64) nounwind convergent'),0)]
    for name,text,want in cases:
     (a.out/(name+'.ll')).write_text(text);log=run(name,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-component-elf,verify',a.out/(name+'.ll'),'-o',a.out/(name+'.bc')]);got=log.count('partial_effect_loop ');assert got==want,(name,log);ir=run(name+'-read',['llvm-dis-18',a.out/(name+'.bc'),'-o','-'])
     if want:assert ir.count('call void @event(')==4 and ir.count('store volatile')==5
     rows.append(dict(case=name,rewritten=got,expected=want,passed=True))
    for name in ['sixteen','sixty-four','hundred']:
     log=run(name+'-repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-component-elf,verify',a.out/(name+'.bc'),'-o',a.out/(name+'-twice.bc')]);assert 'partial_effect_loop ' not in log;run(name+'-idempotent',['llvm-diff-18',a.out/(name+'.bc'),a.out/(name+'-twice.bc')])
    (a.out/'event.cpp').write_text('''extern "C" {
unsigned count; unsigned long long events[1024];
void event(unsigned long long x){events[count++]=x;}
void reset(){count=0;}
}
''')
    for name in ['hundred.ll','hundred.bc']:
     path=a.out/(name+'.so');run(name+'-host',['clang++-18','-target','x86_64-linux-gnu','-shared','-fPIC','-O0','-Wl,-Bsymbolic',a.out/name,a.out/'event.cpp','-o',path]);libs.append(ctypes.CDLL(str(path.resolve())))
    for seed in [0,1,7,(1<<63)-1,(1<<63),(1<<64)-1]:
     for enter in [False,True]:
      results=[]
      for lib in libs:
       values=(ctypes.c_uint64*1026)(*[0x1111111111111111]*1026);lib.reset();lib.effect.argtypes=[ctypes.POINTER(ctypes.c_uint64),ctypes.c_uint64,ctypes.c_uint64,ctypes.c_bool];lib.effect(values,seed,100,enter);n=ctypes.c_uint.in_dll(lib,'count').value;events=tuple((ctypes.c_uint64*1024).in_dll(lib,'events'))[:n];results.append((bytes(values),n,events));assert n==(100 if enter else 0);assert events==tuple((seed+i)&((1<<64)-1) for i in range(n))
      assert results[0]==results[1];count+=1
    atomic=source('100',event='%old=atomicrmw add ptr %slot,i64 1 monotonic,align 8')
    (a.out/'atomic.ll').write_text(atomic)
    log=run('atomic',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-component-elf,verify',a.out/'atomic.ll','-o',a.out/'atomic.bc'])
    assert 'partial_effect_loop ' in log
    ir=run('atomic-read',['llvm-dis-18',a.out/'atomic.bc','-o','-'])
    assert ir.count('atomicrmw add')==4
    (a.out/'summary.json.gz').write_bytes(gzip.compress(json.dumps(dict(controls=rows,host_effect_cases=count,source_events=600,differences=0,idempotence=3,atomic_source_operations_retained=True)).encode()))
    print(json.dumps(dict(controls=len(rows),host_effect_cases=count,source_events=600,differences=0)))

"""Exact outputs/effects, unchanged general callers, and ordinary call refusals."""

import argparse,re,subprocess

from pathlib import Path

SOURCE=r'''
#include <stdint.h>
struct state {uint64_t stop, reads, prefix, sum;};
__attribute__((noinline)) uint64_t walk(volatile struct state *s,uint64_t n) {
 if(!s)return 7;++s->prefix;
 uint64_t i=0;while((i<<6)<n){++s->reads;s->sum+=i;if(s->reads==s->stop)return i;++i;}return i;
}
__attribute__((noinline)) uint64_t fixed(volatile struct state *s) {return walk(s,235);}
__attribute__((noinline)) uint64_t larger(volatile struct state *s) {return walk(s,16384);}
__attribute__((noinline)) uint64_t dynamic(volatile struct state *s,uint64_t n) {return walk(s,n);}
__attribute__((noinline)) uint64_t wrapping(volatile struct state *s) {return walk(s,~0ULL);}
__attribute__((noinline)) uint64_t opaque(volatile struct state *s,uint64_t n) {while(s->stop){++s->reads;}return n;}
__attribute__((noinline)) uint64_t opaque_caller(volatile struct state *s) {return opaque(s,235);}
__attribute__((noinline)) uint64_t callback_walk(volatile struct state *s,uint64_t n,
                                               uint64_t (*step)(uint64_t)) {
 uint64_t i=0;while(i<n){s->sum+=step(i);++s->reads;++i;}return i;
}
__attribute__((noinline)) uint64_t callback_caller(volatile struct state *s,uint64_t (*step)(uint64_t)) {
 return callback_walk(s,4,step);
}
'''

CONTROL=r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
struct state {uint64_t stop, reads, prefix, sum;};
extern uint64_t fixed(volatile struct state*),larger(volatile struct state*);
extern uint64_t before_fixed(volatile struct state*),before_larger(volatile struct state*);
int main(){unsigned matches=0;for(unsigned i=0;i<2048;++i){struct state a={i%260,0,i*37,~(uint64_t)i},b=a;
 if(fixed(&a)!=before_fixed(&b) || memcmp(&a,&b,sizeof(a)))return 3;++matches;
 a=(struct state){i%260,0,i*17,~(uint64_t)i};b=a;
 if(larger(&a)!=before_larger(&b) || memcmp(&a,&b,sizeof(a)))return 4;++matches;}
 if(fixed(0)!=before_fixed(0) || larger(0)!=before_larger(0))return 5;
 printf("matches=%u null_matches=2 errors=0\n",matches);}
'''

def run(argv):
 r=subprocess.run(list(map(str,argv)),capture_output=True,text=True,check=True);print(r.stdout+r.stderr,end='');return r


def main():
    global a, after, annotation, before, body, cases, checks, d, effect, function, functions, guardtext, helper, i, inputs, ir, kind, libraries, library, limit, marker, mode, name, p, path, r, shift, symbols, text, v, value, width
    p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'source.c').write_text(SOURCE);(a.out/'control.c').write_text(CONTROL)
    run(['clang-18','-O2','-g','-fno-unroll-loops','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    run(['llvm-dis-18',a.out/'source.bc','-o',a.out/'before.ll'])
    r=run(['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-finite-loop-calls,ebpfos-finite-loop-call-bounds,verify','-S',a.out/'source.bc','-o',a.out/'after.ll'])
    assert r.stderr.count('finite_loop_call ')==2
    before=(a.out/'before.ll').read_text();after=(a.out/'after.ll').read_text()
    body=lambda text,name:re.search(r'^define [^\n]*@'+name+r'\(.*?^}',text,re.M|re.S).group(0).split('@'+name+'(',1)[1]
    for name in ['walk','dynamic','wrapping','opaque','opaque_caller','callback_walk','callback_caller']:
     assert re.sub(r'!\d+', '!metadata', body(before,name))==re.sub(r'!\d+', '!metadata', body(after,name)),name
    for name in ['fixed','larger']:
     assert 'call i64 @walk' not in body(after,name)
     assert 'finite_loop_call_bounds '+name+' unrolled=' in r.stderr
    # Repeating the late pass changes no function body.
    run(['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-finite-loop-call-bounds,verify','-S',a.out/'after.ll','-o',a.out/'again.ll'])
    assert re.sub(r';[^\n]*|!\d+', '', '\n'.join(re.findall(r'^define .*?^}',after,re.M|re.S)))==re.sub(r';[^\n]*|!\d+', '', '\n'.join(re.findall(r'^define .*?^}',(a.out/'again.ll').read_text(),re.M|re.S)))
    run(['clang-18','-O2','-c',a.out/'source.bc','-o',a.out/'before.o'])
    symbols=['walk','fixed','larger','dynamic','wrapping','opaque','opaque_caller','callback_walk','callback_caller']
    run(['llvm-objcopy-18',*[v for name in symbols for v in ['--redefine-sym',name+'=before_'+name]],a.out/'before.o'])
    run(['clang-18','-O2','-c',a.out/'after.ll','-o',a.out/'after.o'])
    run(['clang-18','-O2',a.out/'control.c',a.out/'before.o',a.out/'after.o','-o',a.out/'control'])
    run([a.out/'control'])
    # Physical call restrictions are exercised on IR, independently of C spelling.
    text=before.replace('call i64 @walk(ptr noundef %0, i64 noundef 235)','call i64 @walk(ptr noundef %0, i64 noundef 235) convergent')
    assert text!=before
    (a.out/'convergent.ll').write_text(text)
    r=run(['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-finite-loop-calls,verify','-S',a.out/'convergent.ll','-o',a.out/'convergent-after.ll'])
    assert 'finite_loop_call fixed callee=' not in r.stderr
    print('unchanged_general_bodies=7 open_callback_refusals=1 convergent_refusals=1 repeated_late_pass_unchanged=1')
    # A producer-marked stock scalar read has a closed target even though its
    # LLVM operand uses the helper ID representation. Keep all other calls open.
    for mode in ['marked','unmarked','writing','wrong-marker']:
     annotation=', !ebpfos.stock.scalar.read !0' if mode!='unmarked' else ''
     effect='' if mode=='writing' else ' readonly'
     marker='other_helper' if mode=='wrong-marker' else 'bpf_get_smp_processor_id'
     helper=f'''define i64 @helper_walk(i64 %n) {{
   entry:
    br label %loop
   loop:
    %i=phi i64 [0,%entry],[%next,%loop]
    %cpu=call i64 inttoptr(i64 8 to ptr)(){effect}{annotation}
    %next=add nuw i64 %i,1
    %again=icmp ult i64 %next,%n
    br i1 %again,label %loop,label %exit
   exit:
    ret i64 %cpu
   }}
   define i64 @helper_fixed() {{
    %result=call i64 @helper_walk(i64 4)
    ret i64 %result
   }}
   !0=!{{!"{marker}",i32 32}}
   '''
     path=a.out/('helper-'+mode+'.ll');path.write_text(helper)
     r=run(['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-finite-loop-calls,verify','-S',path,'-o',a.out/('helper-'+mode+'-after.ll')])
     assert ('finite_loop_call helper_fixed callee=' in r.stderr)==(mode=='marked'),mode
    print('stock_scalar_helper_target_controls=4')
    # Exhaust all byte inputs and exercise full-width wrap boundaries against
    # independently compiled original guards, including retained high-bit masks.
    import ctypes
    cases=[];ir=[]
    for width in [8,64]:
     for shift in (range(1,8) if width==8 else [1,6,63]):
      for limit in [1,235,(1<<width)-1]:
       name=f'g{width}_{shift}_{limit}';cases.append((name,width,shift,limit))
       ir.append(f'''define i32 @{name}(i{width} noundef %x) !ebpfos.finite-loop-calls !0 {{
   entry:
    %shift=shl i{width} %x,{shift}
    %test=icmp ult i{width} %shift,{limit}
    %result=zext i1 %test to i32
    ret i32 %result
   }}
   ''')
    (a.out/'guards.ll').write_text(''.join(ir)+'!0=!{}\n')
    run(['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-finite-loop-call-bounds,verify','-S',a.out/'guards.ll','-o',a.out/'guards-after.ll'])
    guardtext=(a.out/'guards-after.ll').read_text();assert 'source.shift.index' in guardtext
    libraries=[]
    for kind,path in [('before',a.out/'guards.ll'),('after',a.out/'guards-after.ll')]:
     run(['clang-18','-shared','-fPIC','-O2',path,'-o',a.out/('guards-'+kind+'.so')]);libraries.append(ctypes.CDLL(str((a.out/('guards-'+kind+'.so')).resolve())))
    checks=0
    for name,width,shift,limit in cases:
     functions=[getattr(library,name) for library in libraries]
     for function in functions:function.argtypes=[ctypes.c_uint8 if width==8 else ctypes.c_uint64];function.restype=ctypes.c_uint32
     inputs=range(256) if width==8 else {0,1,(1<<64)-1,*[(v+d)&((1<<64)-1) for v in [1<<i for i in range(64)] for d in [-1,0,1]]}
     for value in inputs:
      assert functions[0](value)==functions[1](value),(name,value);checks+=1
    print(f'shift_guard_matches={checks} errors=0')

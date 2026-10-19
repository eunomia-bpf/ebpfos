#!/usr/bin/env python3
"""Bound proofs, refusal controls and host diagnostics for the callback rule."""
import argparse
from pathlib import Path
import re
import subprocess

CONTROL = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef struct {uint64_t stop,reads,delays,prefix,sum,left,right;} State;
extern uint64_t bounded_poll(volatile State*),bounded_chunks(volatile State*,unsigned);
extern uint64_t poll_before(volatile State*),chunks_before(volatile State*,unsigned);
uint64_t host_bpf_loop(unsigned n,uint64_t (*callback)(unsigned,void*),void *ctx,uint64_t flags) {
 if(flags || n>8388608)return -7;
 for(unsigned i=0;i<n;++i)if(callback(i,ctx))return i+1;
 return n;
}
int main(void) {
 const uint64_t stops[]={0,1,63,8191,8192,8193,9999,10000,10001,~0ULL};
 const unsigned counts[]={0,1,999,1000,1001,8193000,32000000,0xffffffffU};
 unsigned cases=0;
 for(unsigned i=0;i<100;++i) {
  State a={stops[i%10],0,0,i*17,0x9e3779b97f4a7c15ULL*i,37,41},b=a;
  uint64_t x=poll_before(&a),y=bounded_poll(&b);
  if(x!=y || memcmp(&a,&b,sizeof(a)))return 3;
  ++cases;
 }
 for(unsigned i=0;i<8;++i) {
  State a={0,0,0,i*7,~0ULL,37,41},b=a;
  uint64_t x=chunks_before(&a,counts[i]),y=bounded_chunks(&b,counts[i]);
  if(x!=y || memcmp(&a,&b,sizeof(a)))return 4;
  ++cases;
 }
 if(poll_before(0)!=bounded_poll(0) || chunks_before(0,~0U)!=bounded_chunks(0,~0U))return 5;
 printf("host_matches=%u null_matches=2 largest_count=%u errors=0\n",cases,~0U);
 return 0;
}
'''

REFUSALS = r'''
typedef unsigned long long word;
extern void observe(void *);
extern volatile unsigned innerbound;
__attribute__((noinline)) word wrapping(volatile word *p,word n) {
 word i=0;while((i<<6)<n){if(*p)return i;++i;}return i;
}
__attribute__((noinline)) word retry(volatile word *p) {
 while(*p){observe((void*)p);}return *p;
}
__attribute__((noinline)) word small(volatile word *p) {
 word i=0;while(i<32){*p+=i;++i;}return i;
}
__attribute__((noinline)) word nested(volatile word *p) {
 for(unsigned i=0;i<10000;++i)for(unsigned j=0;j<innerbound;++j)*p+=i+j;
 return *p;
}
__attribute__((noinline)) word address_local(volatile word *p) {
 word local=13;observe(&local);for(unsigned i=0;i<10000;++i)*p+=local;
 return local;
}
__attribute__((noinline)) word subtraction(volatile word *p,unsigned n,unsigned d) {
 while(n){*p+=n;n-=d;}return *p;
}
__attribute__((noinline)) word signed_min(volatile word *p,int n) {
 while(n){int d=n<1000?n:1000;*p+=d;n-=d;}return *p;
}
__attribute__((noinline)) word oversized(volatile word *p) {
 for(unsigned i=0;i<10000;++i)for(unsigned j=0;j<innerbound;++j)
  for(unsigned k=0;k<innerbound;++k)*p+=i+j+k;
 return *p;
}
__attribute__((noinline)) word unknown_nested(volatile word *p) {
 for(unsigned i=0;i<10000;++i)while(*p)observe((void*)p);
 return *p;
}
__attribute__((noinline)) word caller_frame(volatile word *p) {
 for(unsigned i=0;i<10000;++i)*p+=i;
 return (word)__builtin_frame_address(0);
}
__attribute__((noinline)) word caller_return(volatile word *p) {
 for(unsigned i=0;i<10000;++i)*p+=i;
 return (word)__builtin_return_address(0);
}
'''


def run(argv):
    result=subprocess.run(list(map(str,argv)),capture_output=True,text=True,check=True)
    print(result.stdout,end='')
    print(result.stderr,end='')
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--plugin',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    root=Path(__file__).resolve().parents[3]
    source=root/'tests/typed-kernel-memory/bounded_loop_source.c'
    run(['clang-18','-O2','-g','-fno-unroll-loops','-emit-llvm','-c',source,'-o',args.out/'source.bc'])
    result=run(['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes=ebpfos-bounded-loop-callbacks,verify','-S',args.out/'source.bc','-o',args.out/'after.ll'])
    assert 'backedges=9999 callbacks=10000' in result.stderr
    assert 'backedges=4294967 callbacks=4294968' in result.stderr
    text=(args.out/'after.ll').read_text()
    assert text.count('call i64 inttoptr (i64 181 to ptr)')==2
    callbacks=[line for line in text.splitlines() if 'DISubprogram(' in line and '__wk_btf_' in line]
    assert len(callbacks)==2
    assert all('DISPFlagLocalToUnit' in line and 'retainedNodes:' in line for line in callbacks)
    # Test-only native implementation of the synchronous helper's interface.
    # The actual BPF object is separately executed in KVM by the report runner.
    text=text.replace('inttoptr (i64 181 to ptr)','@host_bpf_loop')
    text+='\ndeclare i64 @host_bpf_loop(i32,ptr,ptr,i64)\n'
    (args.out/'host.ll').write_text(text)
    run(['clang-18','-O2','-c',args.out/'source.bc','-o',args.out/'before.o'])
    run(['llvm-objcopy-18','--redefine-sym','bounded_poll=poll_before','--redefine-sym',
         'bounded_chunks=chunks_before',args.out/'before.o'])
    run(['clang-18','-O2','-c',args.out/'host.ll','-o',args.out/'after.o'])
    (args.out/'control.c').write_text(CONTROL)
    run(['clang-18','-O2',args.out/'control.c',args.out/'before.o',args.out/'after.o','-o',args.out/'control'])
    run([args.out/'control'])
    (args.out/'refusals.c').write_text(REFUSALS)
    run(['clang-18','-O2','-fno-unroll-loops','-emit-llvm','-c',args.out/'refusals.c',
         '-o',args.out/'refusals.bc'])
    run(['llvm-dis-18',args.out/'refusals.bc','-o',args.out/'refusals-before.ll'])
    result=run(['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes=ebpfos-bounded-loop-callbacks,verify','-S',args.out/'refusals.bc','-o',args.out/'refusals-after.ll'])
    assert 'bounded_loop_callback nested backedges=42949672949999 callbacks=42949672950000' in result.stderr
    before=(args.out/'refusals-before.ll').read_text();after=(args.out/'refusals-after.ll').read_text()
    bodies=lambda t:[re.sub(r'[!#]\d+', 'ID', b) for b in re.findall(r'^define .*?^}',t,re.M|re.S)
                     if '@nested(' not in b and 'bounded.' not in b]
    assert bodies(before)==bodies(after)
    assert len(bodies(before))==10
    print('refusals=10 unchanged_source_bodies=10 proved_nested_loop=1 errors=0')
    run(['llvm-extract-18','--func=nested',args.out/'refusals.bc','-o',args.out/'nested-before.bc'])
    run(['clang-18','-O2','-c',args.out/'nested-before.bc','-o',args.out/'nested-before.o'])
    run(['llvm-objcopy-18','--redefine-sym','nested=nested_before',args.out/'nested-before.o'])
    text=after.replace('inttoptr (i64 181 to ptr)','@host_bpf_loop')
    text+='\ndeclare i64 @host_bpf_loop(i32,ptr,ptr,i64)\n'
    (args.out/'nested-host.ll').write_text(text)
    run(['clang-18','-O2','-c',args.out/'nested-host.ll','-o',args.out/'nested-host.o'])
    (args.out/'nested-control.c').write_text(r'''
#include <stdint.h>
#include <stdio.h>
volatile unsigned innerbound;
extern uint64_t nested(volatile uint64_t *),nested_before(volatile uint64_t *);
void observe(void *p){(void)p;}
uint64_t host_bpf_loop(unsigned n,uint64_t (*cb)(unsigned,void*),void *ctx,uint64_t flags){
 if(flags || n>8388608)return -7;
 for(unsigned i=0;i<n;++i)if(cb(i,ctx))return i+1;
 return n;
}
int main(void){
 const unsigned bounds[]={0,1,2,7};
 for(unsigned i=0;i<4;++i){
  innerbound=bounds[i];volatile uint64_t a=~0ULL-i,b=a;
  uint64_t x=nested_before(&a),y=nested(&b);if(x!=y || a!=b)return 3;
 }
 puts("nested_complete_calls=4 effects_match=4 errors=0");return 0;
}
''')
    run(['clang-18','-O2',args.out/'nested-control.c',args.out/'nested-before.o',
         args.out/'nested-host.o','-o',args.out/'nested-control'])
    run([args.out/'nested-control'])
    (args.out/'branching.c').write_text(r'''
typedef unsigned long long word;
__attribute__((noinline)) word branching_short(volatile word *p) {
 word sum=13;
 for(unsigned i=0;i<65;++i){
  word x=*p;*p=x+1;
  sum=(x&31)?sum+i:sum^(i*37);
  sum=(sum&1024)?sum^7:sum*33+19;
 }
 return sum;
}
''')
    run(['clang-18','-O2','-g','-fno-unroll-loops','-emit-llvm','-c',
         args.out/'branching.c','-o',args.out/'branching.bc'])
    result=run(['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes=ebpfos-bounded-loop-callbacks,verify','-S',args.out/'branching.bc',
        '-o',args.out/'branching-after.ll'])
    assert 'branching_short backedges=64 callbacks=65' in result.stderr
    text=(args.out/'branching-after.ll').read_text().replace('inttoptr (i64 181 to ptr)','@host_bpf_loop')
    text+='\ndeclare i64 @host_bpf_loop(i32,ptr,ptr,i64)\n'
    (args.out/'branching-host.ll').write_text(text)
    run(['clang-18','-O2','-c',args.out/'branching.bc','-o',args.out/'branching-before.o'])
    run(['llvm-objcopy-18','--redefine-sym','branching_short=branching_before',args.out/'branching-before.o'])
    run(['clang-18','-O2','-c',args.out/'branching-host.ll','-o',args.out/'branching-after.o'])
    (args.out/'branching-control.c').write_text(r'''
#include <stdint.h>
#include <stdio.h>
extern uint64_t branching_short(volatile uint64_t *),branching_before(volatile uint64_t *);
uint64_t host_bpf_loop(unsigned n,uint64_t (*cb)(unsigned,void*),void *ctx,uint64_t flags){
 if(flags || n>8388608)return -7;
 for(unsigned i=0;i<n;++i)if(cb(i,ctx))return i+1;return n;
}
int main(void){
 for(unsigned i=0;i<256;++i){
  volatile uint64_t a=i<128?i:~0ULL-i,b=a;
  uint64_t x=branching_before(&a),y=branching_short(&b);if(x!=y || a!=b)return 3;
 }
 puts("branching_complete_calls=256 volatile_effects_match=256 errors=0");return 0;
}
''')
    run(['clang-18','-O2',args.out/'branching-control.c',args.out/'branching-before.o',
         args.out/'branching-after.o','-o',args.out/'branching-control'])
    run([args.out/'branching-control'])
    result=run(['clang-18','-O2','-g','-fno-unroll-loops','-emit-llvm','-c',
        root/'tests/typed-kernel-memory/nested_loop_source.c','-o',args.out/'nested.bc'])
    result=run(['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes=ebpfos-bounded-loop-callbacks,verify','-S',args.out/'nested.bc',
        '-o',args.out/'nested-after.ll'])
    assert 'backedges=8388609 callbacks=8388610 stack_bytes=32 levels=2' in result.stderr
    assert 'backedges=18446744073709551614 callbacks=18446744073709551615 stack_bytes=40 levels=3' in result.stderr
    text=(args.out/'nested-after.ll').read_text()
    assert text.count('call i64 inttoptr (i64 181 to ptr)')==5
    callbacks=[line for line in text.splitlines() if 'DISubprogram(' in line and '__wk_btf_' in line]
    assert len(callbacks)==5
    assert all('DISPFlagLocalToUnit' in line and 'retainedNodes:' in line for line in callbacks)
    print('large_source_bounds=2 static_named_callbacks=5 errors=0')
    (args.out/'address-state.c').write_text(r'''
typedef unsigned long long word;
__attribute__((noinline)) word address_state(volatile word *p) {
 if(!p)return 7;word address=(word)p;
 for(unsigned i=0;i<10000;++i)*p+=address;
 return *p;
}
''')
    run(['clang-18','-O2','-g','-fno-unroll-loops','-emit-llvm','-c',
         args.out/'address-state.c','-o',args.out/'address-state.bc'])
    result=run(['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes=ebpfos-bounded-loop-callbacks,verify','-S',args.out/'address-state.bc',
        '-o',args.out/'address-state-after.ll'])
    assert 'independent_state=0' in result.stderr
    assert '@address_state.bounded.step(' not in (args.out/'address-state-after.ll').read_text()
    print('address_bearing_state_kept_in_caller=1 errors=0')

    (args.out/'read-state.c').write_text(r"""
typedef unsigned long long word;
extern void observe(void *);
__attribute__((noinline)) word read_bits(volatile word *out,const word *address) {
 const volatile word *p=(const volatile word *)address[0];
 for(unsigned i=0;i<10000;++i)*out+=p[i&7];return *out;
}
__attribute__((noinline)) word write_bits(const word *address) {
 volatile word *p=(volatile word *)address[0];
 for(unsigned i=0;i<10000;++i)*p+=i;return *p;
}
__attribute__((noinline)) word escape_bits(const word *address) {
 void *p=(void *)address[0];for(unsigned i=0;i<10000;++i)observe(p);return 0;
}
__attribute__((noinline)) word narrow_bits(volatile word *out,const word *address) {
 const volatile word *p=(const volatile word *)(word)(unsigned)address[0];
 for(unsigned i=0;i<10000;++i)*out+=*p;return *out;
}
__attribute__((noinline)) word atomic_bits(volatile word *out,const word *address) {
 const volatile word *p=(const volatile word *)__atomic_load_n(address,0);
 for(unsigned i=0;i<10000;++i)*out+=*p;return *out;
}
__attribute__((noinline)) word incoming_pointer(volatile word *out,const volatile word *address) {
 const volatile word *p=address+1;
 for(unsigned i=0;i<10000;++i)*out+=*p;return *out;
}
""")
    run(['clang-18','-O2','-g','-fno-unroll-loops','-emit-llvm','-c',
         args.out/'read-state.c','-o',args.out/'read-state.bc'])
    result=run(['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes=ebpfos-bounded-loop-callbacks,verify','-S',args.out/'read-state.bc',
        '-o',args.out/'read-state-after.ll'])
    text=(args.out/'read-state-after.ll').read_text()
    assert '@read_bits.bounded.step(' in text
    for name in ('write_bits','escape_bits','atomic_bits'):
        assert '@'+name+'.bounded.step(' not in text,name
    assert '@narrow_bits.bounded.step(' in text  # Source mask preserves bits, not authority.
    incoming=next(line for line in text.splitlines() if line.startswith('define ') and '@incoming_pointer.bounded.step(' in line)
    assert incoming.count('ptr ') == 3  # Original typed inputs stay separate from private state.
    print('checked_read_bit_state=2 retained_typed_inputs=1 excluded_write_escape_atomic=3 errors=0')

    # Ragged intervals must survive private-state decoding exactly, including
    # a nonzero lower bound. These reads would reject a rounded 0..31 index.
    (args.out/'ragged.c').write_text(r'''
typedef unsigned long long word;
static const unsigned table[20]={2,1,0,508,280,288,16,3,5,7,4,9,64,8,11,13,0,0,0,0};
__attribute__((noinline)) word ragged(volatile word *p,word flags) {
 word sum=0;
 for(unsigned i=17;i<37;++i) {
  if(flags&(1ULL<<(i-17))) {
   word x=table[i-17];sum=(x&4)?sum^x:sum+x;
   if(x&16)*p+=x;else *p^=sum;
  }
 }
 return sum;
}
''')
    run(['clang-18','-O2','-g','-fno-unroll-loops','-emit-llvm','-c',
         args.out/'ragged.c','-o',args.out/'ragged.bc'])
    result=run(['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes=ebpfos-bounded-loop-callbacks,verify','-S',args.out/'ragged.bc',
        '-o',args.out/'ragged-after.ll'])
    text=(args.out/'ragged-after.ll').read_text()
    assert 'ragged backedges=19 callbacks=20' in result.stderr
    assert re.search(r'call i\d+ @llvm.umin.i\d+\(i\d+ [^,]+, i\d+ (19|20)\)',text),text
    text=text.replace('inttoptr (i64 181 to ptr)','@host_bpf_loop')
    text+='\ndeclare i64 @host_bpf_loop(i32,ptr,ptr,i64)\n'
    (args.out/'ragged-host.ll').write_text(text)
    run(['clang-18','-O2','-c',args.out/'ragged.bc','-o',args.out/'ragged-before.o'])
    run(['llvm-objcopy-18','--redefine-sym','ragged=ragged_before',args.out/'ragged-before.o'])
    run(['clang-18','-O2','-c',args.out/'ragged-host.ll','-o',args.out/'ragged-after.o'])
    (args.out/'ragged-control.c').write_text(r'''
#include <stdint.h>
#include <stdio.h>
extern uint64_t ragged(volatile uint64_t *,uint64_t),ragged_before(volatile uint64_t *,uint64_t);
uint64_t host_bpf_loop(unsigned n,uint64_t (*cb)(unsigned,void*),void *ctx,uint64_t flags){
 if(flags || n>8388608)return -7;
 for(unsigned i=0;i<n;++i)if(cb(i,ctx))return i+1;return n;
}
int main(void){for(unsigned i=0;i<4096;++i){
 volatile uint64_t a=i*0x9e3779b97f4a7c15ULL,b=a;
 uint64_t flags=i==0?~0ULL:i*0xd6e8feb86659fd93ULL;
 if(ragged_before(&a,flags)!=ragged(&b,flags)||a!=b)return 3;
}puts("ragged_host_results=4096 complete_effects=4096 errors=0");return 0;}
''')
    run(['clang-18','-O2',args.out/'ragged-control.c',args.out/'ragged-before.o',
         args.out/'ragged-after.o','-o',args.out/'ragged-control'])
    run([args.out/'ragged-control'])


if __name__=='__main__':main()

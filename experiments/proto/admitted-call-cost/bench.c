// SPDX-License-Identifier: GPL-2.0-only
#include "abi.h"
#define CAT_(a,b) a##b
#define CAT(a,b) CAT_(a,b)
#ifdef BPF
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
struct Trial sample;
extern U64 cost_gcd(U64,U64) __ksym;
extern unsigned cost_intlog2(unsigned) __ksym;
__attribute__((always_inline)) U64 call_native_gcd(U64 a,U64 b){return cost_gcd(a,b);}
__attribute__((always_inline)) unsigned call_native_intlog2(unsigned a){return cost_intlog2(a);}
#define clock_now bpf_ktime_get_ns
__attribute__((noinline)) U64 read_byte(U64 address) {
 unsigned char *source;
 if(address>=0x1000&&address-0x1000<256)source=sample.text+(address-0x1000);
 else if(address>=0x2000&&address-0x2000<256)source=sample.second+(address-0x2000);
 else {sample.exhausted=2;return 0;}
#if DIRECT
 return *source;
#else
 unsigned char value=0;
 if(bpf_probe_read_kernel(&value,1,source))sample.exhausted=2;
 return value;
#endif
}
#else
extern U64 cost_clock(void);
#define clock_now cost_clock
#endif
extern U64 CAT(body_,INDEX)(struct Trial *);
__attribute__((noinline)) static U64 empty_body(struct Trial *s){asm volatile("":::"memory");return s->cell[0];}
__attribute__((always_inline)) static inline void prepare(struct Trial *s){
#if INDEX==4
 unsigned *state=(void*)s->text;
 state[0]=0x12345678;state[1]=0x87654321;state[2]=0xabcdef12;state[3]=0xfedcba98;
#endif
#if INDEX==5
 s->text[192]=0;
#endif
#if INDEX>=17 && INDEX<=20
 s->cell[4]=0;s->cell[5]=0;
#endif
}
#ifdef BPF
SEC("syscall") int benchmark(void *ctx){(void)ctx;struct Trial *s=&sample;
#else
int CAT(benchmark_,INDEX)(struct Trial *s){
#endif
 U64 sum=0,start;
 if(s->repetitions<1||s->repetitions>32)return 1;
 s->exhausted=0;s->steps=0;
 if(s->empty){start=clock_now();
  _Pragma("clang loop unroll(disable)")
  for(unsigned i=0;i<32&&i<s->repetitions;i++){prepare(s);sum+=empty_body(s);}
 }else{start=clock_now();
  _Pragma("clang loop unroll(disable)")
  for(unsigned i=0;i<32&&i<s->repetitions;i++){prepare(s);sum+=CAT(body_,INDEX)(s);}
 }
 s->elapsed=clock_now()-start;s->result=sum;
#if INDEX==4
 unsigned *v=(void*)s->text;s->digest=(U64)v[0]^((U64)v[1]<<16)^((U64)v[2]<<32)^((U64)v[3]<<48);
#elif INDEX==5
 s->digest=s->text[192];
#else
 s->digest=0;
#endif
 return 0;
}
#ifdef BPF
char LICENSE[] SEC("license")="GPL";
#endif

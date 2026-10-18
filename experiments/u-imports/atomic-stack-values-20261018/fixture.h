#ifndef FENCE_FIXTURE_H
#define FENCE_FIXTURE_H
typedef unsigned int fence_u32;
typedef unsigned long long fence_u64;
struct Observation {fence_u32 seed,result;fence_u64 guard0,words[8],guard1;};
#if defined(BPF_FIXTURE) || defined(NATIVE_FIXTURE)
__attribute__((noinline)) static fence_u32 fixture(fence_u32 seed,volatile struct Observation *out) {
 volatile fence_u64 local[8];volatile fence_u32 fence=seed;
 for(unsigned i=0;i<8;++i)local[i]=((fence_u64)seed<<32)^((fence_u64)seed*(i+3)+0x9e3779b97f4a7c15ULL*i);
 out->guard0=0x0123456789abcdefULL^seed;
#ifdef BPF_FIXTURE
 __sync_fetch_and_add(&fence,0);
#else
 __asm__ __volatile__("lock addl $0,-4(%%rsp)":::"memory","cc");
#endif
 fence_u32 result=seed;
 for(unsigned i=0;i<8;++i){out->words[i]=local[i];result=(result*33)^(fence_u32)local[i]^(fence_u32)(local[i]>>32);}
 out->guard1=~out->guard0;out->result=result^(fence^seed);return out->result;
}
#endif
#endif

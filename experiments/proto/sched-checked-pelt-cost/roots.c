// SPDX-License-Identifier: GPL-2.0-only
#define SEC(s) __attribute__((section(s),used))
typedef unsigned long long u64;
extern unsigned __accumulate_pelt_segments(u64,unsigned,unsigned);
static u64 (*const now)(void)=(void *)5;
#define CASE(n,p,a,b) \
 SEC("syscall") int value_##n(void *ctx){return __accumulate_pelt_segments(p,a,b);} \
 SEC("syscall") int time_##n(void *ctx){unsigned expected=__accumulate_pelt_segments(p,a,b);u64 start=now(),sum=0; \
 _Pragma("clang loop unroll(disable)") \
 for(unsigned i=0;i<1024;++i)sum+=__accumulate_pelt_segments(p,a,b); \
 u64 elapsed=now()-start;return sum==(u64)expected*1024 && elapsed<0x80000000ULL ? (unsigned)elapsed : -1;}
#include "cases.h"
char LICENSE[] SEC("license")="GPL";

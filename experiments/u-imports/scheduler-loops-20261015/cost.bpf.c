// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic: incremental stock escape cost on the same bounded register loop.
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
struct trial { unsigned length,exhausted; unsigned long repetitions,result,duration; } state;
#define BODY if(n>128)n=128; unsigned long x=1337; \
 _Pragma("clang loop unroll(disable)") \
 for(unsigned i=0;i<n;i++){x=(x^(x>>7))*0x9e3779b1+i;asm volatile("":"+r"(x));} \
 return x;
__noinline unsigned long before(unsigned n) { BODY }
__noinline unsigned long after(unsigned n) { BODY }
#define RUN(worker) unsigned count=state.repetitions;if(count>256)count=256; \
 unsigned n=state.length;unsigned long result=0,start=bpf_ktime_get_ns(); \
 _Pragma("clang loop unroll(disable)") \
 for(unsigned i=0;i<count;i++)result+=worker(n); \
 state.duration=bpf_ktime_get_ns()-start;state.result=result;return 0;
SEC("syscall") int before_entry(void *ctx) { RUN(before) }
SEC("syscall") int after_entry(void *ctx) { RUN(after) }
char LICENSE[] SEC("license")="GPL";

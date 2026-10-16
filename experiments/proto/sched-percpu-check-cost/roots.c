// SPDX-License-Identifier: GPL-2.0-only
#define SEC(name) __attribute__((section(name),used))
extern unsigned long counter_before(unsigned,unsigned long);
extern unsigned long counter_after(unsigned,unsigned long);
extern unsigned long counter_guard(unsigned,unsigned long);
static unsigned long (*const now)(void)=(void *)5;
// Every timed instruction adds zero: real Linux counters remain unchanged.
#define RUN(fn,index) unsigned long start=now(),sum=0; \
 _Pragma("clang loop unroll(disable)") for(unsigned i=0;i<128;i++)sum+=fn(index,0); \
 unsigned long duration=now()-start; \
 if(sum!=128UL*(index))return 0x80000000U;return duration;
SEC("syscall") int before_zero(void *ctx){RUN(counter_before,0)}
SEC("syscall") int after_zero(void *ctx){RUN(counter_after,0)}
SEC("syscall") int guard_zero(void *ctx){RUN(counter_guard,0)}
SEC("syscall") int before_one(void *ctx){RUN(counter_before,1)}
SEC("syscall") int after_one(void *ctx){RUN(counter_after,1)}
SEC("syscall") int guard_one(void *ctx){RUN(counter_guard,1)}
SEC("syscall") int before_middle(void *ctx){RUN(counter_before,4)}
SEC("syscall") int after_middle(void *ctx){RUN(counter_after,4)}
SEC("syscall") int guard_middle(void *ctx){RUN(counter_guard,4)}
SEC("syscall") int before_high(void *ctx){RUN(counter_before,9)}
SEC("syscall") int after_high(void *ctx){RUN(counter_after,9)}
SEC("syscall") int guard_high(void *ctx){RUN(counter_guard,9)}
SEC("syscall") int error_low(void *ctx){return counter_after(10,0);}
SEC("syscall") int error_high(void *ctx){return counter_after(0xffffffffU,0);}
SEC("syscall") int guard_error_low(void *ctx){return counter_guard(10,0);}
SEC("syscall") int guard_error_high(void *ctx){return counter_guard(0xffffffffU,0);}
SEC("syscall") int invalid_entry(void *ctx){return counter_before(10,0);}
char LICENSE[] SEC("license")="GPL";

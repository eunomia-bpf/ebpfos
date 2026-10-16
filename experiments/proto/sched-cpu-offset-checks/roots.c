// SPDX-License-Identifier: GPL-2.0-only
#define SEC(name) __attribute__((section(name),used))
typedef unsigned long long u64;
extern u64 cpu_before(unsigned),cpu_after(unsigned),cpu_before_twin(unsigned);
static u64 (*const now)(void)=(void *)5;
#define TIME(name,fn,count) \
 SEC("syscall") int name(void *ctx){ \
 u64 expected=fn(0),sum=0,start=now(); \
 _Pragma("clang loop unroll(disable)") \
 for(unsigned i=0;i<count;++i)sum+=fn(0); \
 u64 elapsed=now()-start; \
 return expected==0 && sum==0 && elapsed<0x80000000ULL ? (unsigned)elapsed : -1;}
TIME(proof_short,cpu_before,128)
TIME(checked_short,cpu_after,128)
TIME(twin_short,cpu_before_twin,128)
TIME(proof_long,cpu_before,1024)
TIME(checked_long,cpu_after,1024)
TIME(twin_long,cpu_before_twin,1024)
SEC("syscall") int proof_value(void *ctx){return cpu_before(0);}
SEC("syscall") int checked_value(void *ctx){return cpu_after(0);}
SEC("syscall") int twin_value(void *ctx){return cpu_before_twin(0);}
SEC("syscall") int error_eight(void *ctx){return cpu_after(8);}
SEC("syscall") int error_max(void *ctx){return cpu_after(~0U);}
SEC("syscall") int bad_bound(void *ctx){return cpu_before(8);}

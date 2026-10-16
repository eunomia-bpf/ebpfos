// SPDX-License-Identifier: GPL-2.0-only
#define SEC(name) __attribute__((section(name),used))
typedef unsigned long long u64;
extern u64 array_before(unsigned),array_after(unsigned),array_before_twin(unsigned);
static u64 (*const now)(void)=(void *)5;
#define TIME(name,fn,count,index) \
 SEC("syscall") int name(void *ctx){u64 expected=fn(index),sum=0,start=now(); \
 _Pragma("clang loop unroll(disable)") \
 for(unsigned i=0;i<count;++i)sum+=fn(index); \
 u64 elapsed=now()-start;return expected==(index+1) && sum==(u64)(index+1)*count && elapsed<0x80000000ULL ? (unsigned)elapsed : -1;}
#define INDEX(i) \
 TIME(proof_##i##_short,array_before,128,i) \
 TIME(checked_##i##_short,array_after,128,i) \
 TIME(twin_##i##_short,array_before_twin,128,i) \
 TIME(proof_##i##_long,array_before,1024,i) \
 TIME(checked_##i##_long,array_after,1024,i) \
 TIME(twin_##i##_long,array_before_twin,1024,i)
INDEX(0)
INDEX(50)
INDEX(100)
SEC("syscall") int proof_value(void *ctx){return array_before(100);}
SEC("syscall") int checked_value(void *ctx){return array_after(100);}
SEC("syscall") int twin_value(void *ctx){return array_before_twin(100);}
SEC("syscall") int error_101(void *ctx){return array_after(101);}
SEC("syscall") int error_max(void *ctx){return array_after(~0U);}
SEC("syscall") int bad_bound(void *ctx){return array_before(101);}

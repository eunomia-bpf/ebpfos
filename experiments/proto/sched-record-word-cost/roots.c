// SPDX-License-Identifier: GPL-2.0-only
#define SEC(name) __attribute__((section(name),used))
typedef unsigned long long u64;
struct task_struct;
extern u64 record_before(struct task_struct *,u64);
extern u64 record_after(struct task_struct *,u64);
extern u64 record_before_twin(struct task_struct *,u64);
static u64 (*const now)(void)=(void *)5;
static struct task_struct *(*const current)(void)=(void *)158;
#define TIME(name,fn,count) \
 SEC("syscall") int name(void *ctx){struct task_struct *task=current(); \
 u64 expected=fn(task,0),sum=0,start=now(); \
 _Pragma("clang loop unroll(disable)") \
 for(unsigned i=0;i<count;++i)sum+=fn(task,0); \
 u64 elapsed=now()-start; \
 return expected==1 && sum==expected*count && elapsed<0x80000000ULL ? (unsigned)elapsed : -1;}
TIME(proof_short,record_before,128)
TIME(checked_short,record_after,128)
TIME(twin_short,record_before_twin,128)
TIME(proof_long,record_before,1024)
TIME(checked_long,record_after,1024)
TIME(twin_long,record_before_twin,1024)
SEC("syscall") int proof_value(void *ctx){return record_before(current(),0);}
SEC("syscall") int checked_value(void *ctx){return record_after(current(),0);}
SEC("syscall") int twin_value(void *ctx){return record_before_twin(current(),0);}
SEC("syscall") int error_one(void *ctx){return record_after(current(),1);}
SEC("syscall") int error_max(void *ctx){return record_after(current(),~0ULL);}
SEC("syscall") int error_wrap(void *ctx){return record_after(current(),1ULL<<61);}
SEC("syscall") int bad_bound(void *ctx){return record_before(current(),1);}
SEC("syscall") int bad_null(void *ctx){return record_after((void *)0,0);}

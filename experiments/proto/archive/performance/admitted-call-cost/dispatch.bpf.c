// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "abi.h"
struct file {};
extern struct file *proto_file_get(void) __ksym;
extern void proto_file_put(struct file*) __ksym;
extern U64 proto_target(struct file*,unsigned) __ksym;
#if MODE==0
#define READ proto_read
#define SEEK proto_seek
#define SYNC proto_sync
#elif MODE==1
#define READ proto_bound_read
#define SEEK proto_bound_seek
#define SYNC proto_bound_sync
#else
#define READ proto_linear_read
#define SEEK proto_linear_seek
#define SYNC proto_linear_sync
#endif
extern long long READ(struct file*,char*,unsigned long,long long*,U64) __ksym;
extern long long SEEK(struct file*,long long,int,U64) __ksym;
extern long long SYNC(struct file*,long long,long long,int,U64) __ksym;
struct Trial sample;
static __attribute__((noinline)) U64 empty_body(struct Trial *s){asm volatile("":::"memory");return s->cell[0];}
SEC("syscall") int benchmark(void *ctx){(void)ctx;struct Trial *s=&sample;
 if(s->repetitions<1||s->repetitions>32)return 1;
 struct file *file=proto_file_get();if(!file)return 2;
 U64 target=proto_target(file,INDEX-21),start,sum=0;long long position=0;
 s->exhausted=0;s->steps=0;s->digest=0;
 if(s->empty){start=bpf_ktime_get_ns();
  _Pragma("clang loop unroll(disable)")
  for(unsigned i=0;i<32&&i<s->repetitions;i++)sum+=empty_body(s);
 }else{start=bpf_ktime_get_ns();
  _Pragma("clang loop unroll(disable)")
  for(unsigned i=0;i<32&&i<s->repetitions;i++){
#if INDEX==21
   sum+=(U64)READ(file,0,0,&position,target);
#elif INDEX==22
   sum+=(U64)SEEK(file,s->cell[0],s->cell[1],target);
#else
   sum+=(U64)SYNC(file,s->cell[0],s->cell[1],0,target);
#endif
  }
 }
 s->elapsed=bpf_ktime_get_ns()-start;s->result=sum;proto_file_put(file);return 0;
}
char LICENSE[] SEC("license")="GPL";

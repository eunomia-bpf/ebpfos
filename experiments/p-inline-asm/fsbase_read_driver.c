/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#define _GNU_SOURCE
#include <stdio.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <asm/prctl.h>
#define SEC(name)
#else
#define SEC(name) __attribute__((section(name),used))
#endif
#include "fsbase_context.h"
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");

#define FSBASE_READ(destination) \
 asm volatile("cmpq %8,%7; rdfsbase " destination \
  : "+a"(value),"=@ccc"(carry),"=@ccz"(zero),"=@ccs"(sign), \
    "=@cco"(overflow),"=@ccp"(parity),"+d"(live) : "r"(a),"r"(b))

SEC("syscall") int write_closure_driver(const struct request *request)
{
 unsigned seed=request->seed&511;
 unsigned long a=seed*0x9e3779b97f4a7c15UL,b=seed<2?a:~a;
 unsigned long value=0xfedcba9876543210UL,live=0x89abcdef01234567UL^a;
 unsigned long expected_live=live,result=a-b;
 unsigned char carry,zero,sign,overflow,parity;
 if (request->function) { FSBASE_READ("%0"); }
 else { FSBASE_READ("%k0"); }
 unsigned flags=carry|(zero<<1)|(sign<<2)|(overflow<<3)|(parity<<4);
 unsigned byte=result&255;byte^=byte>>4;byte^=byte>>2;byte^=byte>>1;
 unsigned expected_flags=(a<b)|((result==0)<<1)|((result>>63)<<2)|
  (((((a^b)&(a^result))>>63)&1)<<3)|((!(byte&1))<<4);
 unsigned long expected=fsbase_input(seed);
 if (!request->function) expected&=0xffffffffUL;
 closure_answer.result=flags;
 closure_answer.untouched=(value!=expected)||(live!=expected_live)||(flags!=expected_flags);
 closure_answer.values[0]=value;closure_answer.values[1]=expected;
 closure_answer.values[2]=live;closure_answer.values[3]=expected_live;
 return 0;
}

#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
static long set_fs(unsigned long base)
{
 long result=SYS_arch_prctl;
 asm volatile("syscall" : "+a"(result) : "D"(ARCH_SET_FS),"S"(base)
  : "rcx","r11","cc","memory");
 return result;
}
int main(void)
{
 unsigned long saved;
 if (syscall(SYS_arch_prctl,ARCH_GET_FS,&saved)) return 1;
 for (unsigned function=0;function<2;++function) for (unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};
  if (set_fs(fsbase_input(seed))) return 1;
  /* No libc/TLS access between changing FS and restoring it. */
  int result=write_closure_driver(&request);
  if (set_fs(saved)) return 1;
  if (result || closure_answer.untouched) return 1;
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif

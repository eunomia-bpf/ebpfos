/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#define _GNU_SOURCE
#include <stdio.h>
#include <sched.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
extern unsigned long query_cpuid_pair(unsigned leaf,unsigned subleaf);
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 unsigned long a,b,c,d;
 unsigned char carry,zero,overflow,parity;
 if(!request->function) {
  unsigned leaves[4]={0,1,7,0x80000001U};
  unsigned leaf=leaves[seed&3],subleaf=0;
  if((seed&3)<2) {
   unsigned aa,bb,cc,dd;
   // Non-volatile queries have no ECX input for these unindexed leaves.
   if(seed&1) asm("cpuid" : "=a"(aa),"=b"(bb),"=c"(cc),"=d"(dd) : "a"(1));
   else asm("cpuid" : "=a"(aa),"=b"(bb),"=c"(cc),"=d"(dd) : "a"(0));
   a=aa;b=bb;c=cc;d=dd;carry=zero=overflow=parity=0;
  } else {
  /* CPUID writes EAX/EBX/ECX/EDX, clearing every upper half. Flags survive. */
  asm volatile("testl %k8,%k8; cpuid"
   : "=a"(a),"=b"(b),"=c"(c),"=d"(d),"=@ccc"(carry),"=@cce"(zero),"=@cco"(overflow),"=@ccp"(parity)
   : "r"(seed),"0"((unsigned long)leaf),"2"((unsigned long)subleaf) : "memory");
  }
  closure_answer.values[0]=a;closure_answer.values[1]=b;
  closure_answer.values[2]=c;closure_answer.values[3]=d;
  closure_answer.untouched=query_cpuid_pair(leaf,subleaf)!=(a|(b<<32));
 } else {
  /* Clocks differ between guests. Compare the instruction ABI's invariant
   * upper halves and preserved flags; raw time values are not compared. */
  if(seed&1)
   asm volatile("testl %k7,%k7; rdtscp"
    : "=a"(a),"=d"(d),"=c"(c),"=@ccc"(carry),"=@cce"(zero),"=@cco"(overflow),"=@ccp"(parity)
    : "r"(seed) : "memory");
  else {
   asm volatile("testl %k6,%k6; rdtsc"
    : "=a"(a),"=d"(d),"=@ccc"(carry),"=@cce"(zero),"=@cco"(overflow),"=@ccp"(parity)
    : "r"(seed) : "memory");
   c=0;
  }
  closure_answer.values[0]=a>>32;closure_answer.values[1]=d>>32;
  closure_answer.values[2]=c>>32;closure_answer.values[3]=seed;
  closure_answer.untouched=0;
 }
 closure_answer.result=carry|(zero<<1)|(overflow<<2)|(parity<<3);
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);
 if(sched_setaffinity(0,sizeof(affinity),&affinity))return 1;
 for(unsigned function=0;function<2;++function) for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif

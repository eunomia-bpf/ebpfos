/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
unsigned char bytes[32] SEC(".bss.bytes");
#if defined(NTSTORE_NULL_DRIVER)
SEC("syscall") int write_closure_driver(const struct request *request) {
 asm volatile("movnti %1,(%0)" : : "r"((void *)0),"r"(1UL) : "memory"); return 0;
}
#elif defined(NTSTORE_BOUNDS_DRIVER)
SEC("syscall") int write_closure_driver(const struct request *request) {
 asm volatile("movnti %1,(%0)" : : "r"(bytes+25),"r"(1UL) : "memory"); return 0;
}
#else
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,offset=1+((seed>>3)&7);
 unsigned long value=seed==0?0:seed==1?~0UL:seed<66?1UL<<(seed-2):
     (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 unsigned char carry,zero,sign,overflow,parity;
 unsigned char *address=bytes+offset;
 _Pragma("unroll")
 for(unsigned i=0;i<32;++i) bytes[i]=(i*17+seed)^0xa5;
 if(request->function) {
  // Full input and destination registers remain observable after MOVNTI.
  asm volatile("testq %1,%1; stc; movnti %q1,(%0); sfence"
    : "+r"(address),"+r"(value),"=@ccc"(carry),"=@ccz"(zero),
      "=@ccs"(sign),"=@cco"(overflow),"=@ccp"(parity) : : "memory");
 } else {
  asm volatile("testq %1,%1; stc; movnti %k1,(%0); sfence"
    : "+r"(address),"+r"(value),"=@ccc"(carry),"=@ccz"(zero),
      "=@ccs"(sign),"=@cco"(overflow),"=@ccp"(parity) : : "memory");
 }
 closure_answer.result=carry|(zero<<1)|(sign<<2)|(overflow<<3)|(parity<<4);
 closure_answer.untouched=address!=bytes+offset;
 closure_answer.values[0]=value;
 unsigned long hash=0,low=0,high=0;
 _Pragma("unroll")
 for(unsigned i=0;i<32;++i) hash=hash*131+bytes[i];
 _Pragma("unroll")
 for(unsigned i=0;i<8;++i) {low|=(unsigned long)bytes[i]<<(i*8);high|=(unsigned long)bytes[24+i]<<(i*8);}
 closure_answer.values[1]=hash;closure_answer.values[2]=low;closure_answer.values[3]=high;
 return 0;
}
#endif
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif

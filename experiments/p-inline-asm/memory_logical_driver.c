/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
unsigned char bytes[24] SEC(".bss.bytes");
#define UPDATE(type,suffix) do { \
 type *word=(type *)(bytes+offset),mask=(type)right; \
 if(operation) { \
  if(variant==0) asm volatile("orb $1,%0;or" suffix " $-128,%0" : "+m"(*word) : : "memory"); \
  else if(variant==1) asm volatile("or" suffix " %3,%0" : "+m"(*word),"=@ccc"(carry),"=@cco"(overflow) : "r"(mask) : "memory"); \
  else if(variant==2) asm volatile("or" suffix " $-1,%0" : "+m"(*word),"=@ccs"(sign),"=@ccz"(zero),"=@ccp"(parity) : : "memory"); \
  else asm volatile("or" suffix " $1,%0" : "+m"(*word) : : "memory"); \
 } else { \
  if(variant==0) asm volatile("and" suffix " $-128,%0" : "+m"(*word) : : "memory"); \
  else if(variant==1) asm volatile("and" suffix " %3,%0" : "+m"(*word),"=@ccc"(carry),"=@cco"(overflow) : "r"(mask) : "memory"); \
  else if(variant==2) asm volatile("and" suffix " $0,%0" : "+m"(*word),"=@ccs"(sign),"=@ccz"(zero),"=@ccp"(parity) : : "memory"); \
  else asm volatile("and" suffix " $1,%0" : "+m"(*word) : : "memory"); \
 } \
} while(0)
#if defined(MEMORY_LOGICAL_NULL_DRIVER)
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned char *word=(unsigned char *)0;
 asm volatile("orb $1,%0" : "+m"(*word) : : "memory");return 0;
}
#elif defined(MEMORY_LOGICAL_BOUNDS_DRIVER)
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned long *word=(unsigned long *)(bytes+23);
 asm volatile("andq $-128,%0" : "+m"(*word) : : "memory");return 0;
}
#else
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,operation=request->function&1;
 unsigned width=8<<(seed&3),variant=(seed>>2)&3,offset=1+((seed>>4)&3);
 unsigned long left=seed<64?1UL<<seed:seed<128?~(1UL<<(seed-64)):
   (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 unsigned long right=seed%4==0?left:seed%4==1?~left:seed%4==2?1UL:(1UL<<63);
 unsigned char carry=0,overflow=0,sign=0,zero=0,parity=0;
 _Pragma("unroll")
 for(unsigned i=0;i<24;++i) bytes[i]=(i*17+seed)^0xa5;
 _Pragma("unroll")
 for(unsigned i=0;i<8;++i) bytes[offset+i]=left>>(8*i);
 switch(width) {
 case 8:UPDATE(unsigned char,"b");break;
 case 16:UPDATE(unsigned short,"w");break;
 case 32:UPDATE(unsigned,"l");break;
 default:UPDATE(unsigned long,"q");break;
 }
 unsigned long low=0,middle=0,high=0;
 _Pragma("unroll")
 for(unsigned i=0;i<8;++i) {low|=(unsigned long)bytes[i]<<(8*i);middle|=(unsigned long)bytes[8+i]<<(8*i);high|=(unsigned long)bytes[16+i]<<(8*i);}
 closure_answer.result=carry|(overflow<<1)|(sign<<2)|(zero<<3)|(parity<<4);
 closure_answer.untouched=0;closure_answer.values[0]=left;
 closure_answer.values[1]=low;closure_answer.values[2]=middle;closure_answer.values[3]=high;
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

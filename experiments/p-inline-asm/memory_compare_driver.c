/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
#define OUTPUTS "=@ccb"(carry),"=@cce"(zero),"=@ccs"(sign),"=@cco"(overflow),"=@ccp"(parity),"=@ccl"(less)
#define COMPARE(type,suffix,name,immediate) \
static unsigned name(unsigned char *p,unsigned long right,unsigned variant,int test) { \
 unsigned char carry,zero,sign,overflow,parity,less; \
 type *memory=(type *)p; \
 if(variant==0) { \
  if(test) asm volatile("test" suffix " $" immediate ",%6" : OUTPUTS : "m"(*memory) : "memory"); \
  else asm volatile("cmp" suffix " $" immediate ",%6" : OUTPUTS : "m"(*memory) : "memory"); \
 } else if(variant==1) { \
  if(test) asm volatile("test" suffix " $-128,%6" : OUTPUTS : "m"(*memory) : "memory"); \
  else asm volatile("cmp" suffix " $-128,%6" : OUTPUTS : "m"(*memory) : "memory"); \
 } else if(variant==2) { \
  if(test) asm volatile("test" suffix " %7,%6" : OUTPUTS : "m"(*memory),"r"((type)right) : "memory"); \
  else asm volatile("cmp" suffix " %7,%6" : OUTPUTS : "m"(*memory),"r"((type)right) : "memory"); \
 } else { \
  if(test) asm volatile("test" suffix " %6,%7" : OUTPUTS : "m"(*memory),"r"((type)right) : "memory"); \
  else asm volatile("cmp" suffix " %6,%7" : OUTPUTS : "m"(*memory),"r"((type)right) : "memory"); \
 } \
 return carry|(zero<<1)|(sign<<2)|(overflow<<3)|(parity<<4)|(less<<5); \
}
COMPARE(unsigned char,"b",compare8,"-128")
COMPARE(unsigned short,"w",compare16,"-32768")
COMPARE(unsigned,"l",compare32,"-2147483648")
COMPARE(unsigned long,"q",compare64,"-2147483648")
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,width=8<<(seed&3),variant=(seed>>2)&3;
 unsigned long left=seed<64?1UL<<seed:seed<128?~(1UL<<(seed-64)):
     (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 unsigned long right=seed%4==0?left:seed%4==1?~left:seed%4==2?1UL:(1UL<<63);
 unsigned char bytes[16];unsigned offset=1;
 for(unsigned i=0;i<16;++i) bytes[i]=(i*17+seed)^0xa5;
 for(unsigned i=0;i<8;++i) bytes[offset+i]=left>>(8*i);
 int test=request->function!=0;
 unsigned flags=width==8?compare8(bytes+offset,right,variant,test):
     width==16?compare16(bytes+offset,right,variant,test):
     width==32?compare32(bytes+offset,right,variant,test):compare64(bytes+offset,right,variant,test);
 unsigned long low=0,high=0;
 for(unsigned i=0;i<8;++i) {low|=(unsigned long)bytes[i]<<(8*i);high|=(unsigned long)bytes[8+i]<<(8*i);}
 closure_answer.result=flags;closure_answer.untouched=0;
 closure_answer.values[0]=left;closure_answer.values[1]=right;
 closure_answer.values[2]=low;closure_answer.values[3]=high;
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function) for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif

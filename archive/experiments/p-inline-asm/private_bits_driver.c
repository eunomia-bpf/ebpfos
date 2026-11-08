/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
#define UPDATE(suffix,index) do { \
 asm volatile("bts" suffix " %3,%0" : "+m"(words[1]),"=@ccc"(carry),"=@ccnc"(inverse) : "r"(index) : "memory"); \
 flags=carry|((unsigned)inverse<<1); \
 asm volatile("btr" suffix " %2,%1" : "=@ccc"(carry),"+m"(words[1]) : "r"(index) : "memory"); \
 flags|=(unsigned)carry<<2; \
 asm volatile("btc" suffix " %2,%0" : "+m"(words[1]),"=@ccnc"(inverse) : "r"(index) : "memory"); \
 flags|=(unsigned)inverse<<3; \
} while(0)
#ifdef LATE_MEMORY_DRIVER
/* The register result is unavailable to the first MC memory pass. */
#define BIT_INDEX(type,index_type,suffix,width) \
 type source=(type)(seed|128);index_type index; \
 asm("bsf" suffix " %1,%0" : "=r"(index) : "r"(source)); \
 unsigned bit=(seed&1)?0:(seed&2)?1:(seed&4)?2:(seed&8)?3: \
              (seed&16)?4:(seed&32)?5:(seed&64)?6:7;
#else
#define BIT_INDEX(type,index_type,suffix,width) \
 unsigned bit=seed&(width-1);index_type index=(index_type)bit;
#endif
#define DEFINE(name,type,index_type,suffix,width) \
static __attribute__((noinline)) void name(unsigned seed) { \
 type words[3]={(type)(seed*0x9e3779b97f4a7c15UL),(type)(seed*0x71a5b309837feeadUL+1),(type)(seed*0x517cc1b7837feeadUL+2)}; \
 type expected[3]={words[0],words[1],words[2]}; \
 BIT_INDEX(type,index_type,suffix,width) \
 unsigned selected=(seed/width)%3,flags; \
 unsigned char carry,inverse; \
 unsigned before=(expected[selected]>>bit)&1; \
 switch(selected) { \
 case 0: UPDATE(suffix,(index_type)(index-width));break; \
 case 1: UPDATE(suffix,index);break; \
 default: UPDATE(suffix,(index_type)(index+width));break; \
 } \
 expected[selected]|=(type)1<<bit; \
 unsigned loop_before=(expected[1]>>7)&1; \
 _Pragma("clang loop unroll(disable)") \
 for(unsigned repeat=0;repeat<3;++repeat) { \
  asm volatile("btr" suffix " %2,%1" : "=@ccc"(carry),"+m"(words[1]) : "Ir"((index_type)7) : "memory"); \
  flags|=(unsigned)carry<<(repeat?6:5); \
  asm volatile("bts" suffix " %2,%1" : "=@ccc"(carry) : "m"(words[1]),"Ir"((index_type)7) : "memory"); \
  flags|=(unsigned)carry<<7; \
 } \
 expected[1]|=(type)1<<7; \
 unsigned last=(expected[1]>>(width-1))&1; \
 expected[1]|=(type)1<<(width-1); \
 asm volatile("bts" suffix " $255,%0" : "+m"(words[1]),"=@ccc"(carry) : : "memory"); \
 flags|=(unsigned)carry<<4; \
 closure_answer.result=flags; \
 closure_answer.untouched=flags!=(before|((!before)<<1)|4|8|(last<<4)|(loop_before<<5)|64) || \
     words[0]!=expected[0] || words[1]!=expected[1] || words[2]!=expected[2]; \
 closure_answer.values[0]=words[0];closure_answer.values[1]=words[1]; \
 closure_answer.values[2]=words[2];closure_answer.values[3]=selected; \
}
DEFINE(update32,unsigned,int,"l",32)
DEFINE(update64,unsigned long,long,"q",64)
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 if(request->function)update64(seed);else update32(seed);
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,closure_answer.result,
   closure_answer.untouched,closure_answer.values[0],closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif

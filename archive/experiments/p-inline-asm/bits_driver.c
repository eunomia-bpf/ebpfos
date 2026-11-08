/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
#ifdef POPULATION_DRIVER
register unsigned long population_stack __asm__("rsp");
#define CALCULATE(type,suffix) do { \
 type input=(type)left,output; unsigned char cf,zf,sf,of,pf; \
 if(seed&1) { \
  asm("popcnt" suffix " %7,%5" : "=@ccc"(cf),"=@ccz"(zf),"=@ccs"(sf),"=@cco"(of),"=@ccp"(pf),"=r"(output),"+r"(population_stack) : "r"(input)); \
 } else { \
  asm("popcnt" suffix " %7,%5; mov" suffix " %5,%5" : "=@ccc"(cf),"=@ccz"(zf),"=@ccs"(sf),"=@cco"(of),"=@ccp"(pf),"=r"(output),"+r"(population_stack) : "r"(input)); \
 } \
 result=output; flags=cf|zf<<1|sf<<2|of<<3|pf<<4; \
} while (0)
#else
#define CALCULATE(type,suffix) do { \
 type input=(type)left,position=(type)index,value=input; unsigned char cf,zf,cset,creset,cinvert; \
 asm("test" suffix " %2,%2; bt" suffix " %3,%2" : "=@ccc"(cf),"=@ccz"(zf) : "r"(input),"r"(position)); \
 asm("bts" suffix " %2,%1" : "=@ccc"(cset),"+r"(value) : "r"(position)); \
 asm("btr" suffix " %2,%1" : "=@ccc"(creset),"+r"(value) : "r"(position)); \
 asm("btc" suffix " %2,%1" : "=@ccc"(cinvert),"+r"(value) : "r"(position)); \
 result=value; flags=cf|zf<<1|cset<<2|creset<<3|cinvert<<4; \
} while (0)
#endif
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 unsigned long left=seed==0?0:seed==1?~0UL:seed<66?1UL<<(seed-2):
     (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 unsigned long index=seed%4==0?seed:seed%4==1?~(unsigned long)seed:seed%4==2?63:1UL<<63;
 unsigned long result; unsigned flags;
 if (request->function) CALCULATE(unsigned long,"q");
 else CALCULATE(unsigned,"l");
 closure_answer.result=flags;closure_answer.untouched=0;
 closure_answer.values[0]=left;closure_answer.values[1]=index;
 closure_answer.values[2]=result;closure_answer.values[3]=0;
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for (unsigned function=0;function<2;++function) for (unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif

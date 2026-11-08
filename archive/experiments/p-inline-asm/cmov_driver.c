/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
#ifdef CMOV_NONVOLATILE_DRIVER
#define CMOV_ASM asm
#else
#define CMOV_ASM asm volatile
#endif
#define ONE(CC,N,S,M,SOURCE,CONSTRAINT) case N: \
 CMOV_ASM("cmp" S " %" M "[right],%" M "[left]; cmov" #CC S " " SOURCE ",%" M "[out]" \
   : [out] "+r" (result),[flag] "=@cc" #CC (flag) \
   : [left] "r" (left),[right] "r" (right),[input] CONSTRAINT (input) : "memory"); break;
#define CONDITIONS(S,M,SOURCE,CONSTRAINT) \
 ONE(o,0,S,M,SOURCE,CONSTRAINT) ONE(no,1,S,M,SOURCE,CONSTRAINT) \
 ONE(b,2,S,M,SOURCE,CONSTRAINT) ONE(ae,3,S,M,SOURCE,CONSTRAINT) \
 ONE(e,4,S,M,SOURCE,CONSTRAINT) ONE(ne,5,S,M,SOURCE,CONSTRAINT) \
 ONE(be,6,S,M,SOURCE,CONSTRAINT) ONE(a,7,S,M,SOURCE,CONSTRAINT) \
 ONE(s,8,S,M,SOURCE,CONSTRAINT) ONE(ns,9,S,M,SOURCE,CONSTRAINT) \
 ONE(p,10,S,M,SOURCE,CONSTRAINT) ONE(np,11,S,M,SOURCE,CONSTRAINT) \
 ONE(l,12,S,M,SOURCE,CONSTRAINT) ONE(ge,13,S,M,SOURCE,CONSTRAINT) \
 ONE(le,14,S,M,SOURCE,CONSTRAINT) ONE(g,15,S,M,SOURCE,CONSTRAINT)
#define REG(TYPE,S,M) {unsigned long input=source;switch(code) {CONDITIONS(S,M,"%" M "[input]","r")}}
#define MEM(TYPE,S,M) {TYPE input=(TYPE)source;switch(code) {CONDITIONS(S,M,"%[input]","m")}}
SEC("syscall") int write_closure_driver(const struct request *request) {
#ifdef CMOV_ADDRESS_CONTROL
 unsigned long value=request->seed;
 void *source=(void *)(unsigned long)(request->seed&31);
 asm("cmpq %2,%2; cmovneq (%1),%0"
     : "=r"(value) : "r"(source),"r"(0UL),"0"(value) : "cc");
 closure_answer.values[0]=value;
 return 0;
#else
 unsigned seed=request->seed&511,code=(seed/3)&15,bits=seed%3==0?16:seed%3==1?32:64;
 unsigned long mask=~0UL>>(64-bits),sign=1UL<<(bits-1);
 unsigned long old=(seed*0x9e3779b97f4a7c15UL)^0xa5f00f5adeadbeefUL;
 unsigned long source=~old,left=seed%4==0?0:seed%4==1?mask:seed%4==2?sign:old;
 unsigned long right=seed%8==0?0:seed%8==1?mask:seed%8==2?sign:seed%8==3?sign-1:source;
 unsigned long result=old;unsigned char flag=0;
 if(request->function) {
  if(bits==16) MEM(unsigned short,"w","w")
  else if(bits==32) MEM(unsigned,"l","k")
  else MEM(unsigned long,"q","q")
 } else {
  if(bits==16) REG(unsigned short,"w","w")
  else if(bits==32) REG(unsigned,"l","k")
  else REG(unsigned long,"q","q")
 }
 unsigned long a=left&mask,b=right&mask,d=(a-b)&mask;
 unsigned carry=a<b,zero=d==0,negative=!!(d&sign),overflow=!!((a^b)&(a^d)&sign);
 unsigned parity=!(__builtin_popcount((unsigned)(d&255))&1),predicate=0;
 switch(code) {
 case 0:predicate=overflow;break;case 1:predicate=!overflow;break;
 case 2:predicate=carry;break;case 3:predicate=!carry;break;
 case 4:predicate=zero;break;case 5:predicate=!zero;break;
 case 6:predicate=carry|zero;break;case 7:predicate=!(carry|zero);break;
 case 8:predicate=negative;break;case 9:predicate=!negative;break;
 case 10:predicate=parity;break;case 11:predicate=!parity;break;
 case 12:predicate=negative^overflow;break;case 13:predicate=!(negative^overflow);break;
 case 14:predicate=(negative^overflow)|zero;break;case 15:predicate=!((negative^overflow)|zero);break;
 }
 unsigned long expected=(predicate?source:old)&mask;
 if(bits==16) expected|=old&~mask;
 closure_answer.result=0;
 closure_answer.untouched=(result!=expected)||(flag!=predicate);
 closure_answer.values[0]=old;closure_answer.values[1]=source;
 closure_answer.values[2]=result;closure_answer.values[3]=flag|(bits<<8)|(code<<16);
 return 0;
#endif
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

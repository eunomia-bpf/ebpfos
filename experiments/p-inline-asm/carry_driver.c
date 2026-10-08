/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
#define CHAIN(prefix,first,rest,suffix,stride) \
 asm volatile(prefix first suffix " 0(%7),%0; " rest suffix " " stride "(%7),%0; " rest suffix " " stride "+" stride "(%7),%0; " rest suffix " " stride "+" stride "+" stride "(%7),%0; " rest suffix " $0,%0" \
  : "+r"(sum),"=@ccc"(carry),"=@cco"(overflow),"=@cce"(zero),"=@ccs"(sign),"=@ccp"(parity),"=@cca"(above) : "r"(words) : "memory")
#define COMPUTE(type,suffix,stride) do { \
 type words[4]={(type)value,(type)~value,(type)(value*17),(type)(value*71)}; \
 type sum=(type)(value^0x71a5e92d014007UL); \
 if(seed&1) { \
  if(seed&2) {CHAIN("stc; cmc; ","sbb","sbb",suffix,stride);} \
  else {CHAIN("","sub","sbb",suffix,stride);} \
 } else { \
  if(seed&2) {CHAIN("clc; cmc; ","adc","adc",suffix,stride);} \
  else {CHAIN("","add","adc",suffix,stride);} \
 } \
 closure_answer.values[0]=sum; \
 closure_answer.values[1]=carry|(overflow<<1)|(zero<<2)|(sign<<3)|(parity<<4)|(above<<5); \
 closure_answer.values[2]=(unsigned long)words[0]^words[1]^words[2]^words[3]; \
 closure_answer.values[3]=(type)value; \
} while(0)
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&255;
 unsigned long value=seed==0?0:seed==1?~0UL:seed<66?1UL<<(seed-2):
     (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 unsigned char carry,overflow,zero,sign,parity,above;
 if(request->function) {
  if(request->seed&256) {COMPUTE(unsigned long,"q","8");}
  else {COMPUTE(unsigned,"l","4");}
 } else {
  if(request->seed&256) {COMPUTE(unsigned short,"w","2");}
  else {COMPUTE(unsigned char,"b","1");}
 }
 closure_answer.result=0;closure_answer.untouched=0;return 0;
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

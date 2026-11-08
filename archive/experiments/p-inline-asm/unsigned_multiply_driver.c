/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");

#define MULTIPLY(suffix, memory_type, modifier) do { \
 unsigned char carry,overflow; \
 if (request->function) { \
  asm volatile("mul" suffix " %4; setc %2; seto %3" \
    : "+&a"(a), "+&d"(d), "=&q"(carry), "=&q"(overflow) \
    : "m"(*(memory_type *)&source) : "cc"); \
 } else { \
  asm volatile("mul" suffix " %" modifier "4; setc %2; seto %3" \
    : "+&a"(a), "+&d"(d), "=&q"(carry), "=&q"(overflow) \
    : "c"(source) : "cc"); \
 } \
 closure_answer.result=carry | (overflow<<1); \
} while (0)

SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 unsigned long left=seed<128 ? (seed&4 ? ~(1UL<<((seed>>3)&63)) : 1UL<<((seed>>3)&63)) :
     (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 unsigned long source=seed<128 ? (seed&8 ? ~0UL : seed&16 ? 0 : 1UL<<((seed>>2)&63)) :
     (seed*0xd1b54a32d192ed03UL)^0x123456789abcdef0UL;
 unsigned long original=source,a=left,d=0xa55afeeddeadbeefUL;
 switch(seed&3) {
  case 0:MULTIPLY("b",unsigned char,"b");break;
  case 1:MULTIPLY("w",unsigned short,"w");break;
  case 2:MULTIPLY("l",unsigned,"k");break;
  default:MULTIPLY("q",unsigned long,"");break;
 }
 closure_answer.untouched=source!=original;
 closure_answer.values[0]=a;closure_answer.values[1]=d;
 closure_answer.values[2]=left;closure_answer.values[3]=source;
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

/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
#define BRANCH(type,suffix,name) \
static __attribute__((always_inline)) inline unsigned name(type value,type index) { \
 asm goto volatile("test" suffix " %0,%0; js %l[negative]; jz %l[zero]; bt" suffix " %1,%0; jc %l[set]" \
     : : "r"(value),"r"(index) : "memory","cc" : negative,zero,set); \
 return 99; \
 negative: return 11; \
 zero: return 22; \
 set: return 33; \
}
BRANCH(unsigned,"l",choose32)
BRANCH(unsigned long,"q",choose64)
struct branch_output {unsigned long value,carry,successor;};
#ifdef UNUSED_GOTO_RESULTS
#define VALUED_BRANCH(type,suffix,name) \
static __attribute__((always_inline)) inline struct branch_output name(type value,type delta) { \
 type output; unsigned char carry; \
 asm goto volatile("test" suffix " $1,%2; jz %l[skipped]; mov" suffix " %2,%0; setc %1" \
     : "=r"(output),"=q"(carry) : "r"(value) : "memory","cc" : skipped); \
 return (struct branch_output){output,carry,99}; \
 skipped: return (struct branch_output){42,0,22}; \
}
#else
#define VALUED_BRANCH(type,suffix,name) \
static __attribute__((always_inline)) inline struct branch_output name(type value,type delta) { \
 unsigned char carry; \
 asm goto volatile("add" suffix " %2,%0; setc %1; jc %l[carried]; test" suffix " %0,%0; jz %l[zero]" \
     : "+a"(value),"=&q"(carry) : "r"(delta) : "memory","cc" : carried,zero); \
 return (struct branch_output){value,carry,99}; \
 carried: return (struct branch_output){value,carry,33}; \
 zero: return (struct branch_output){value,carry,22}; \
}
#endif
VALUED_BRANCH(unsigned,"l",valued32)
VALUED_BRANCH(unsigned long,"q",valued64)
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 unsigned long value=seed==0?0:seed==1?~0UL:seed<66?1UL<<(seed-2):
     (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 unsigned long index=seed%4==0?seed:seed%4==1?~(unsigned long)seed:seed%4==2?63:1UL<<63;
 unsigned result=request->function?choose64(value,index):choose32(value,index);
 struct branch_output output=request->function?valued64(value,index):valued32(value,index);
 // A source branch must preserve the clear C-ABI direction flag before a
 // later string transfer. Compare bytes and both final register pointers.
 unsigned char source[8],destination[8];
 for(unsigned i=0;i<8;++i) {source[i]=(value>>(i*8))^result;destination[i]=0xa5;}
 unsigned char *to=destination+2,*from=source+2;unsigned long count=4;
 asm volatile("rep movsb" : "+D"(to),"+S"(from),"+c"(count) : : "memory");
 unsigned long bytes=0;
 for(unsigned i=0;i<8;++i) bytes|=(unsigned long)destination[i]<<(i*8);
 closure_answer.result=result;
 closure_answer.untouched=(to!=destination+6)||(from!=source+6)||(count!=0);
 closure_answer.values[0]=output.value;closure_answer.values[1]=output.carry;
 closure_answer.values[2]=output.successor;closure_answer.values[3]=bytes;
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

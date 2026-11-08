/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
#define LOCK_SITE ".pushsection .smp_locks,\"a\"\n.balign 4\n.long 671f-.\n.popsection\n671:\n\tlock; "
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
struct counters32 {unsigned words[4];};
struct counters64 {unsigned long words[4];};
struct counters32 counter32 SEC(".bss.counter32");
struct counters64 counter64 SEC(".bss.counter64");
#define DEFINE(name,type,suffix,scale,record,width) \
static __attribute__((noinline)) void name(unsigned seed) { \
 type initial=(type)(seed*0x9e3779b97f4a7c15UL); \
 if(seed==0)initial=0;else if(seed==1)initial=~(type)0; \
 else if(seed==2)initial=((type)1<<(width-1))-1;else if(seed==3)initial=(type)1<<(width-1); \
 unsigned selected=(seed&1)+1; \
 record.words[0]=(type)0xa57;record.words[1]=initial; \
 record.words[2]=initial;record.words[3]=(type)0xb9; \
 type *address;unsigned long index=seed&1; \
 asm("leaq (%1,%2," scale "),%0" : "=r"(address) : "r"(&record.words[1]),"r"(index)); \
 type delta=(type)(seed*0x71a5b309837feeadUL+1),expected=initial;unsigned expected_flags=0; \
 unsigned char flag;unsigned flags; \
 expected++;expected_flags|=(unsigned)(expected>>(width-1)); \
 asm volatile(LOCK_SITE "inc" suffix " %0" : "+m"(*address),"=@ccs"(flag) : : "memory"); \
 flags=flag; \
 expected--;expected_flags|=(unsigned)(expected==0)<<1; \
 asm volatile(LOCK_SITE "dec" suffix " %0" : "+m"(*address),"=@ccz"(flag) : : "memory"); \
 flags|=(unsigned)flag<<1; \
 expected+=delta;expected_flags|=(unsigned)(expected>>(width-1))<<2; \
 asm volatile(LOCK_SITE "add" suffix " %2,%0" : "+m"(*address),"=@ccs"(flag) : "r"(delta) : "memory"); \
 flags|=(unsigned)flag<<2; \
 expected-=delta;expected_flags|=(unsigned)(expected==0)<<3; \
 asm volatile(LOCK_SITE "sub" suffix " %2,%0" : "+m"(*address),"=@ccz"(flag) : "r"(delta) : "memory"); \
 flags|=(unsigned)flag<<3; \
 closure_answer.result=flags;closure_answer.untouched=flags!=expected_flags || \
  record.words[selected]!=expected || record.words[selected^3]!=initial || \
  record.words[0]!=(type)0xa57 || record.words[3]!=(type)0xb9; \
 for(unsigned i=0;i<4;++i)closure_answer.values[i]=record.words[i]; \
}
DEFINE(update32,unsigned,"l","4",counter32,32)
DEFINE(update64,unsigned long,"q","8",counter64,64)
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

/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
struct cell32 {unsigned before,word,after;} cell32 SEC(".bss.cell32");
struct cell64 {unsigned long before,word,after;} cell64 SEC(".bss.cell64");
#define LOGICAL_WORD(type,suffix,cell) do { \
 type initial=(type)((seed+1)*0x9e3779b97f4a7c15UL); \
 if(seed==0) initial=0;else if(seed==1) initial=(type)-1; \
 else if(seed==2) initial=(type)1<<(sizeof(type)*8-1); \
 else if(seed==3) initial=((type)1<<(sizeof(type)*8-1))-1; \
 type mask=(type)((seed^0xa5)*0xa47de725689bc301UL); \
 cell.before=(type)0xabcd;cell.word=initial;cell.after=(type)0x7531; \
 unsigned char flag;unsigned flags=0;unsigned long trace; \
 asm volatile("lock; and" suffix " %2,%0" : "+m"(cell.word),"=@ccs"(flag) : "r"(mask) : "memory"); \
 flags|=flag;trace=(unsigned long)cell.word; \
 asm volatile("lock; xor" suffix " %2,%0" : "+m"(cell.word),"=@ccz"(flag) : "r"(mask) : "memory"); \
 flags|=(unsigned)flag<<1;trace=trace*17+(unsigned long)cell.word; \
 asm volatile("lock; or" suffix " %2,%0" : "+m"(cell.word),"=@ccs"(flag) : "r"(mask) : "memory"); \
 flags|=(unsigned)flag<<2;trace=trace*17+(unsigned long)cell.word; \
 asm volatile("lock; and" suffix " $-256,%0" : "+m"(cell.word),"=@ccz"(flag) : : "memory"); \
 flags|=(unsigned)flag<<3;trace=trace*17+(unsigned long)cell.word; \
 asm volatile("lock; xor" suffix " $-1,%0" : "+m"(cell.word),"=@ccs"(flag) : : "memory"); \
 flags|=(unsigned)flag<<4;trace=trace*17+(unsigned long)cell.word; \
 asm volatile("lock; xor" suffix " $305419896,%0" : "+m"(cell.word),"=@ccz"(flag) : : "memory"); \
 flags|=(unsigned)flag<<5;trace=trace*17+(unsigned long)cell.word; \
 asm volatile("lock; and" suffix " %2,%0" : "+m"(cell.word),"=@ccs"(flag) : "i"((type)-129) : "memory"); \
 flags|=(unsigned)flag<<6; \
 closure_answer.result=flags;closure_answer.values[0]=(unsigned long)initial; \
 closure_answer.values[1]=(unsigned long)mask;closure_answer.values[2]=(unsigned long)cell.word; \
 closure_answer.values[3]=trace; \
 closure_answer.untouched=(cell.before!=(type)0xabcd)||(cell.after!=(type)0x7531); \
} while(0)
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 if(request->function) {LOGICAL_WORD(unsigned long,"q",cell64);}
 else {LOGICAL_WORD(unsigned,"l",cell32);}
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

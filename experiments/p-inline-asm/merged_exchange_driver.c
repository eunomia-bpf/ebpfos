/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
struct words32 {unsigned words[4];};
struct words64 {unsigned long words[4];};
struct words32 cells32[2] SEC(".bss.cells32");
struct words64 cells64[2] SEC(".bss.cells64");
/* Public typed inputs retain their source ABI. Different incoming accesses
 * constrain the record alignment; neither access dominates the exchanges. */
#define DEFINE(name,record,type,suffix) \
__attribute__((noinline)) void name(struct record *cell,type first,type second) { \
 if(!cell)return; \
 if(first&1) { \
  closure_answer.values[0]=*(volatile type *)&cell->words[0]; \
 } else { \
  closure_answer.values[1]=*(volatile type *)&cell->words[3]; \
 } \
 asm volatile("xchg" suffix " %0,%1" : "+r"(first),"+m"(cell->words[1]) : : "memory"); \
 asm volatile("lock; xchg" suffix " %0,%1" : "+r"(second),"+m"(cell->words[1]) : : "memory"); \
 closure_answer.values[0]=first;closure_answer.values[1]=second; \
}
DEFINE(exchange32,words32,unsigned,"l")
DEFINE(exchange64,words64,unsigned long,"q")
#define RUN(name,array,type,width) do { \
 type initial=(type)(seed*0x9e3779b97f4a7c15UL); \
 if(seed==0)initial=0;else if(seed==1)initial=~(type)0; \
 else if(seed==2)initial=((type)1<<(width-1))-1;else if(seed==3)initial=(type)1<<(width-1); \
 unsigned selected=seed&1;type wanted=(type)(seed*0x71a5b309837feeadUL),final=~initial; \
 for(unsigned cell=0;cell<2;++cell) { \
  array[cell].words[0]=(type)0xa57;array[cell].words[1]=initial; \
  array[cell].words[2]=initial;array[cell].words[3]=(type)0xb9; \
 } \
 name(&array[selected],wanted,final); \
 closure_answer.result=0;closure_answer.untouched=closure_answer.values[0]!=initial || \
  closure_answer.values[1]!=wanted || array[selected].words[1]!=final; \
 for(unsigned cell=0;cell<2;++cell)closure_answer.untouched|= \
  array[cell].words[0]!=(type)0xa57 || array[cell].words[2]!=initial || \
  array[cell].words[3]!=(type)0xb9 || (cell!=selected && array[cell].words[1]!=initial); \
 closure_answer.values[2]=array[selected].words[1];closure_answer.values[3]=array[selected^1].words[1]; \
} while(0)
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 if(request->function) {RUN(exchange64,cells64,unsigned long,64);}
 else {RUN(exchange32,cells32,unsigned,32);}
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

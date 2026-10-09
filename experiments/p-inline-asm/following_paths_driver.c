/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
struct record32 {unsigned words[4];};
struct record64 {unsigned long words[4];};
struct record32 cells32[2] SEC(".bss.cells32");
struct record64 cells64[2] SEC(".bss.cells64");
#define EXCHANGE(NAME,TYPE,S,RECORD) \
static __attribute__((noinline)) TYPE NAME(struct RECORD *cell,TYPE value,unsigned seed) { \
 if(!cell) return 0; \
 if(seed&1) asm volatile("lock; xchg" S " %0,%1" : "+r"(value),"+m"(cell->words[1]) : : "memory"); \
 else asm volatile("xchg" S " %0,%1" : "+r"(value),"+m"(cell->words[1]) : : "memory"); \
 TYPE trace; \
 if(seed&2) { \
  trace=*(volatile TYPE *)&cell->words[0]; \
  trace^=*(volatile TYPE *)&cell->words[0]; \
 } else trace=*(volatile TYPE *)&cell->words[3]; \
 closure_answer.values[3]=trace; \
 return value; \
}
EXCHANGE(exchange32,unsigned,"l",record32)
EXCHANGE(exchange64,unsigned long,"q",record64)
#define TEST(TYPE,WIDTH,CELLS,EXCHANGE) do { \
 TYPE initial=seed==0?0:seed==1?~(TYPE)0:seed==2?((TYPE)1<<(WIDTH-1))-1:seed==3?(TYPE)1<<(WIDTH-1): \
  (TYPE)((seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL); \
 TYPE wanted=~initial; \
 for(unsigned n=0;n<2;++n)for(unsigned w=0;w<4;++w)CELLS[n].words[w]=initial^(TYPE)(w*0xa47de725689bc301UL); \
 TYPE old=EXCHANGE(&CELLS[selected],wanted,seed); \
 unsigned bad=old!=(initial^(TYPE)0xa47de725689bc301UL)||CELLS[selected].words[1]!=wanted; \
 for(unsigned n=0;n<2;++n)for(unsigned w=0;w<4;++w) \
  if(n!=selected || w!=1) bad|=CELLS[n].words[w]!=(initial^(TYPE)(w*0xa47de725689bc301UL)); \
 unsigned long trace=(seed&2)?0:initial^(TYPE)(3*0xa47de725689bc301UL); \
 bad|=closure_answer.values[3]!=trace; \
 closure_answer.result=0;closure_answer.untouched=bad; \
 closure_answer.values[0]=old;closure_answer.values[1]=wanted; \
 closure_answer.values[2]=CELLS[selected].words[1]; \
} while(0)
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,selected=seed&1;
 if(request->function)TEST(unsigned long,64,cells64,exchange64);else TEST(unsigned,32,cells32,exchange32);
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif

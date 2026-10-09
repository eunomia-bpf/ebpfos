/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
struct record {unsigned long before;void *slot;unsigned long after;};
struct record cells[2] SEC(".bss.cells");
static __attribute__((noinline)) void *compare(struct record *cell,void *expected,void *desired,unsigned mode) {
 if(!cell) return (void *)0;
 void *before=*(void *volatile *)&cell->slot;
 closure_answer.values[0]=(unsigned long)before;
 if(mode) {
  unsigned char success;
  asm volatile("lock; cmpxchgq %3,%1" : "+a"(expected),"+m"(cell->slot),"=@ccz"(success) : "r"(desired) : "memory");
  closure_answer.result=success;
 } else {
  asm volatile("lock; cmpxchgq %2,%1" : "+a"(expected),"+m"(cell->slot) : "r"(desired) : "memory");
  closure_answer.result=0;
 }
 return expected;
}
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,selected=seed&1,mode=request->function&1;
 /* These pointers are address representations, never dereferenced. */
 unsigned long initial=seed==0?0:seed==1?~0UL:seed==2?1UL<<63:seed==3?0x7fffffffffffffffUL:
   (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 unsigned long wanted=seed%4==0?0:seed%4==1?~0UL:seed%4==2?initial:~initial;
 for(unsigned n=0;n<2;++n) {
  cells[n].before=initial^0xa5a5f00f;
  cells[n].slot=(void *)initial;
  cells[n].after=initial^0x5a5a0ff0;
 }
 void *expected=(void *)(seed&2?initial:initial^1),*desired=(void *)wanted;
 unsigned char firstSuccess=seed&2?1:0;
 unsigned long old=(unsigned long)compare(&cells[selected],expected,desired,mode);
 unsigned flags=(unsigned)closure_answer.result;
 unsigned long intermediate=(unsigned long)cells[selected].slot;
 unsigned long secondOld=(unsigned long)compare(&cells[selected],(void *)intermediate,(void *)~wanted,mode);
 flags|=(unsigned)closure_answer.result<<1;
 unsigned long final=(unsigned long)cells[selected].slot;
 closure_answer.result=flags;
 closure_answer.untouched=(old!=initial)||(secondOld!=intermediate)||
   (intermediate!=(firstSuccess?wanted:initial))||(final!=~wanted)||
   (mode && flags!=(firstSuccess|2))||(!mode && flags!=0)||
   ((unsigned long)cells[selected^1].slot!=initial);
 for(unsigned n=0;n<2;++n) closure_answer.untouched|=
   (cells[n].before!=(initial^0xa5a5f00f))||(cells[n].after!=(initial^0x5a5a0ff0));
 closure_answer.values[0]=old;closure_answer.values[1]=intermediate;
 closure_answer.values[2]=secondOld;closure_answer.values[3]=final;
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

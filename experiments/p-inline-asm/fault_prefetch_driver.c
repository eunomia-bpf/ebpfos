/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
unsigned char hint_buffer[8] SEC(".bss.buffer");
extern unsigned long protected_hint(void *,unsigned long,unsigned long);
extern unsigned long plain_hint(void *,unsigned long,unsigned long);
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 unsigned long a=seed*0x9e3779b97f4a7c15UL,b=seed*0xd6e8feb86659fd93UL;
 if((seed&3)==0) b=a;
 if((seed&7)==1) {a=0x7fffffffffffffffUL;b=~0UL;}
 if((seed&7)==2) {a=0x8000000000000000UL;b=1;}
 unsigned long difference=a-b;
 unsigned long expected=((a^b)&(a^difference)&(1UL<<63)) ? 17 : a==b ? 0 : a;
 expected+=b+(a<b);
 for(unsigned i=0;i<8;++i) hint_buffer[i]=(unsigned char)(seed*17+i*13);
 void *address=request->function ? (void *)(unsigned long)(seed&255) :
  (void *)((unsigned long)hint_buffer+((seed&1)?320:seed&7));
 unsigned long actual;
 if(!request->function && (seed&3)==3) actual=plain_hint(hint_buffer+(seed&7),a,b);
 else actual=protected_hint(address,a,b);
 closure_answer.result=actual!=expected;closure_answer.untouched=0;
 unsigned long hash=0;
 for(unsigned i=0;i<8;++i) {
  closure_answer.untouched|=hint_buffer[i]!=(unsigned char)(seed*17+i*13);
  hash=hash*131+hint_buffer[i];
 }
 closure_answer.values[0]=actual;closure_answer.values[1]=expected;
 closure_answer.values[2]=a;closure_answer.values[3]=hash;
#ifdef PREFETCH_READ_CONTROL
 /* The protected hint supplies no authority for a subsequent real read. */
 closure_answer.values[0]=*(volatile unsigned long *)0;
#endif
#ifdef PREFETCH_PLAIN_NULL_CONTROL
 closure_answer.values[0]=plain_hint((void *)0,a,b);
#endif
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

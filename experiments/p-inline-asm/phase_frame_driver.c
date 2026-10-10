/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[16];};
struct answer closure_answer SEC(".bss.answer");
extern __attribute__((nomerge)) unsigned long phase_frame_state(unsigned long,unsigned long);
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=(request->seed&511)+((request->function&1)*512);
 unsigned long count,value=seed*0x9e3779b97f4a7c15UL,actual;
 /* Literal caller contexts isolate the frame proof from the verifier's
  * separate rejection of variable stack-pointer subtraction. */
 switch (seed&7) {
#define CALL_COUNT(n,which) case which: count=n;actual=phase_frame_state(n,value);break
 CALL_COUNT(65,0);CALL_COUNT(118,1);CALL_COUNT(119,2);CALL_COUNT(120,3);
 CALL_COUNT(127,4);CALL_COUNT(128,5);CALL_COUNT(129,6);CALL_COUNT(191,7);
#undef CALL_COUNT
 }
 unsigned long expected=0;
 unsigned residual=count%64;
 /* Model the observable bytes without mirroring the assembly phase CFG. */
 if (residual && residual<56) {
  unsigned displacement=120-residual;
  for (unsigned i=0;i<8;++i) {
   unsigned position=(displacement+i)%8;
   unsigned long old=(value>>(position*8))&255,new=(value>>(i*8))&255;
   expected^=(old^new)<<(position*8);
  }
 }
 closure_answer.result=actual!=expected;closure_answer.untouched=0;
 closure_answer.values[0]=actual;closure_answer.values[1]=expected;
 closure_answer.values[2]=count;closure_answer.values[3]=value;
 for (unsigned i=4;i<16;++i) closure_answer.values[i]=0;
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for (unsigned function=0;function<2;++function) for (unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
  for (unsigned i=0;i<16;++i) printf(" %lu",closure_answer.values[i]);
  puts("");if (closure_answer.result || closure_answer.untouched) return 1;
 }
 return 0;
}
#endif

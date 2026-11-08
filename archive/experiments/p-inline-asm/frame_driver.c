/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[16];};
struct answer closure_answer SEC(".bss.answer");
static unsigned long frame_output[9];
extern unsigned long indexed_frame_state(unsigned long,unsigned long,unsigned long *);
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=(request->seed&511)+((request->function&1)*512);
 unsigned long value=seed==0?0:seed==1?~0UL:seed==2?1UL<<63:
                     seed==3?0x0123456789abcdefUL:seed*0x9e3779b97f4a7c15UL;
 unsigned index=seed==2?7:(seed>>2)&7;
 unsigned long native_index=index+((seed&1)?56:0);
 unsigned long returned=indexed_frame_state(value,native_index,frame_output);
 unsigned long previous=index==2?0:value;
 unsigned long expected=(previous&0x00000000ffff00ffUL)|
      ((unsigned long)__builtin_bswap32((unsigned)value)<<32)|((value>>56)<<8);
 closure_answer.result=returned!=expected;
 unsigned long flags=(value==0?5UL:1UL)|((long)value<(long)native_index?8UL:0UL)|
                      ((int)value<(int)native_index?16UL:0UL);
 closure_answer.untouched=frame_output[8]!=flags;
 for(unsigned i=0;i<8;++i) {
  closure_answer.values[i]=frame_output[i];
  closure_answer.untouched|=frame_output[i]!=(i==index?expected:i==2?0:value);
 }
 closure_answer.values[8]=frame_output[8];closure_answer.values[9]=returned;
 for(unsigned i=10;i<16;++i) closure_answer.values[i]=0;
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function) for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
  for(unsigned i=0;i<16;++i)printf(" %lu",closure_answer.values[i]);
  puts("");
  if(closure_answer.result || closure_answer.untouched)return 1;
 }
 return 0;
}
#endif

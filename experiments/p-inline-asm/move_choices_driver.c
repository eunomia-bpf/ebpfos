/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
const unsigned long __per_cpu_offset[4]={0,0,0,0};
static struct {unsigned long before,value,after;} words __attribute__((section(".data..percpu")));
#define STORE(field,input,constraint) \
 asm volatile("movq %1, %%gs:%0" : "=m"(words.field) : constraint(input) : "memory")
#define LOAD(field,out) \
 asm volatile("movq %%gs:%1, %0" : "=r"(out) : "m"(words.field) : "memory")
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 unsigned long input=seed<64?1UL<<seed:seed<128?~(1UL<<(seed-64)):
     (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 unsigned long expected=input;
 STORE(before,0xa53c7812fedcba09UL,"re");
 STORE(after,0xdeadbeef01234567UL,"er");
 if(request->function) {
  switch(seed&7) {
  case 0:STORE(value,0x7fffffffUL,"re");expected=0x7fffffffUL;break;
  case 1:STORE(value,0x80000000UL,"re");expected=0x80000000UL;break;
  case 2:STORE(value,0xffffffffUL,"re");expected=0xffffffffUL;break;
  case 3:STORE(value,~0UL,"re");expected=~0UL;break;
  case 4:STORE(value,0xffffffff80000000UL,"re");expected=0xffffffff80000000UL;break;
  case 5:STORE(value,0xffffffff7fffffffUL,"er");expected=0xffffffff7fffffffUL;break;
  case 6:STORE(value,0UL,"re");expected=0;break;
  default:STORE(value,input,"er");break;
  }
 } else STORE(value,input,"re");
 unsigned long before,result,after;
 LOAD(before,before);LOAD(value,result);LOAD(after,after);
 closure_answer.result=0;
 closure_answer.untouched=before!=0xa53c7812fedcba09UL || after!=0xdeadbeef01234567UL || result!=expected;
 closure_answer.values[0]=input;closure_answer.values[1]=result;
 closure_answer.values[2]=before;closure_answer.values[3]=after;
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

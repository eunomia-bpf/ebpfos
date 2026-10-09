/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
const unsigned long __per_cpu_offset[4]={0,0,0,0};
static struct {unsigned words[4];unsigned long longs[4];} table
 __attribute__((section(".data..percpu")));
#define STORE32(i,value) asm volatile("movl %1, %%gs:%0" : "=m"(table.words[i]) : "r"((unsigned)(value)) : "memory")
#define STORE64(i,value) asm volatile("movq %1, %%gs:%0" : "=m"(table.longs[i]) : "r"((unsigned long)(value)) : "memory")
#define LOAD32(i,value) asm volatile("movl %%gs:%1, %0" : "=r"(value) : "m"(table.words[i]) : "memory")
#define LOAD64(i,value) asm volatile("movq %%gs:%1, %0" : "=r"(value) : "m"(table.longs[i]) : "memory")
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,index=seed&3;
 unsigned long input=seed<64?1UL<<seed:seed<128?~(1UL<<(seed-64)):
   (seed*0x9e3779b97f4a7c15UL)^0xdeadbeef071a3579UL;
 const unsigned long initial[4]={0xa53c7812fedcba09UL,0x0123456789abcdefUL,
   0xfedcba9876543210UL,0xdeadbeef01234567UL};
 unsigned long result[4];
 if(request->function) {
  STORE64(0,initial[0]);STORE64(1,initial[1]);
  STORE64(2,initial[2]);STORE64(3,initial[3]);
  STORE64(index,input);
  unsigned long selected;LOAD64(index,selected);
  LOAD64(0,result[0]);LOAD64(1,result[1]);LOAD64(2,result[2]);LOAD64(3,result[3]);
  closure_answer.untouched=selected!=input;
 } else {
  STORE32(0,initial[0]);STORE32(1,initial[1]);
  STORE32(2,initial[2]);STORE32(3,initial[3]);
  STORE32(index,input);
  unsigned selected,words[4];LOAD32(index,selected);
  LOAD32(0,words[0]);LOAD32(1,words[1]);LOAD32(2,words[2]);LOAD32(3,words[3]);
  for(unsigned i=0;i<4;++i)result[i]=words[i];
  closure_answer.untouched=selected!=(unsigned)input;
 }
 closure_answer.result=0;
 for(unsigned i=0;i<4;++i) {
  unsigned long expected=i==index?input:initial[i];
  if(!request->function)expected=(unsigned)expected;
  closure_answer.untouched|=result[i]!=expected;
  closure_answer.values[i]=result[i];
 }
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

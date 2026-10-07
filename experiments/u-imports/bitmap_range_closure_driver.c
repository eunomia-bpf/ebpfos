/* SPDX-License-Identifier: GPL-2.0-only */
/* Complete original range writers, with private compiled caller storage. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
extern void __bitmap_set(unsigned long *,unsigned int,int);
extern void __bitmap_clear(unsigned long *,unsigned int,int);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[32]; };
struct answer closure_answer SEC(".bss.answer");
struct buffer { unsigned long before,words[4],after; };
static struct buffer active,spare;
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int seed=request->seed&511,start=seed&127;
  int length=seed&256 ? 129 : (seed>>1)&63;
  unsigned long guard=0x9e3779b97f4a7c15UL^seed;
  active.before=active.after=spare.before=spare.after=guard;
  for (unsigned int i=0;i<4;++i) {
    unsigned long pattern=(guard+0x2545f4914f6cdd1dUL*i)^(1UL<<(seed&63));
    active.words[i]=seed&16 ? pattern : seed&8 ? ~0UL : 0;
    spare.words[i]=0xdedadead00000000UL+seed+i;
    closure_answer.values[26+i]=active.words[i];
  }
  if (request->function==0) {
    __bitmap_set(active.words,start,length);
    for (unsigned int i=0;i<4;++i) closure_answer.values[i]=active.words[i];
    __bitmap_clear(active.words,start,length);
    for (unsigned int i=0;i<4;++i) closure_answer.values[4+i]=active.words[i];
    __bitmap_clear(active.words,start,length);
  } else if (request->function==1) {
    __bitmap_clear(active.words,start,length);
    for (unsigned int i=0;i<4;++i) closure_answer.values[i]=active.words[i];
    __bitmap_set(active.words,start,length);
    for (unsigned int i=0;i<4;++i) closure_answer.values[4+i]=active.words[i];
    __bitmap_set(active.words,start,length);
  } else return 1;
  unsigned int untouched=active.before!=guard || active.after!=guard ||
      spare.before!=guard || spare.after!=guard;
  for (unsigned int i=0;i<4;++i) {
    closure_answer.values[8+i]=active.words[i];
    closure_answer.values[12+i]=active.words[i];
    closure_answer.values[16+i]=spare.words[i];
    untouched|=spare.words[i]!=(0xdedadead00000000UL+seed+i);
  }
  closure_answer.values[20]=active.before; closure_answer.values[21]=active.after;
  closure_answer.values[22]=spare.before; closure_answer.values[23]=spare.after;
  closure_answer.values[24]=start; closure_answer.values[25]=length;
  closure_answer.values[30]=request->function; closure_answer.values[31]=start+length;
  closure_answer.result=0; closure_answer.untouched=untouched;
  return untouched ? 1 : 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
  for(unsigned int function=0;function<2;++function)
    for(unsigned int seed=0;seed<512;++seed) {
      struct request request={function,seed};
      if(write_closure_driver(&request)) return 1;
      printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
      for(unsigned int i=0;i<32;++i) printf(" %lu",closure_answer.values[i]);
      puts("");
    }
  return 0;
}
#endif

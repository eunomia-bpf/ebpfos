/* SPDX-License-Identifier: GPL-2.0-only */
/* Original complement construction and directional shifts on private buffers. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
extern void __bitmap_complement(unsigned long *,const unsigned long *,unsigned int);
extern void __bitmap_shift_left(unsigned long *,const unsigned long *,unsigned int,unsigned int);
extern void __bitmap_shift_right(unsigned long *,const unsigned long *,unsigned int,unsigned int);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[32]; };
struct answer closure_answer SEC(".bss.answer");
struct buffer { unsigned long before,words[4],after; };
static struct buffer source,output,spare;
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int seed=request->seed&511,shift=seed&255,alias=seed>>8;
  unsigned long guard=0x9e3779b97f4a7c15UL^seed;
  source.before=source.after=output.before=output.after=spare.before=spare.after=guard;
  for (unsigned int i=0;i<4;++i) {
    unsigned long pattern=(guard+0x2545f4914f6cdd1dUL*i)^(1UL<<(seed&63));
    source.words[i]=seed&16 ? pattern : seed&8 ? ~0UL : 0;
    output.words[i]=0;
    spare.words[i]=0xdedadead00000000UL+seed+i;
  }
  __bitmap_complement(output.words,source.words,256);
  for (unsigned int i=0;i<4;++i) closure_answer.values[i]=output.words[i];
  const unsigned long *input=alias ? output.words : source.words;
  if (request->function==0) {
    __bitmap_shift_left(output.words,input,shift,256);
    for (unsigned int i=0;i<4;++i) closure_answer.values[4+i]=output.words[i];
    __bitmap_shift_right(output.words,output.words,shift,256);
  } else if (request->function==1) {
    __bitmap_shift_right(output.words,input,shift,256);
    for (unsigned int i=0;i<4;++i) closure_answer.values[4+i]=output.words[i];
    __bitmap_shift_left(output.words,output.words,shift,256);
  } else return 1;
  unsigned int untouched=source.before!=guard || source.after!=guard ||
      output.before!=guard || output.after!=guard || spare.before!=guard || spare.after!=guard;
  for (unsigned int i=0;i<4;++i) {
    closure_answer.values[8+i]=output.words[i];
    closure_answer.values[12+i]=source.words[i];
    closure_answer.values[16+i]=output.words[i];
    closure_answer.values[20+i]=spare.words[i];
    untouched|=spare.words[i]!=(0xdedadead00000000UL+seed+i);
  }
  closure_answer.values[24]=source.before; closure_answer.values[25]=source.after;
  closure_answer.values[26]=output.before; closure_answer.values[27]=output.after;
  closure_answer.values[28]=spare.before; closure_answer.values[29]=spare.after;
  closure_answer.values[30]=shift; closure_answer.values[31]=alias;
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

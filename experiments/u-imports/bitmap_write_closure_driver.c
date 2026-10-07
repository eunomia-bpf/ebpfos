/* SPDX-License-Identifier: GPL-2.0-only */
/* Original bitmap writers on unpublished caller-owned buffers. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
extern _Bool __bitmap_and(unsigned long *,const unsigned long *,const unsigned long *,unsigned int);
extern void __bitmap_or(unsigned long *,const unsigned long *,const unsigned long *,unsigned int);
extern void __bitmap_xor(unsigned long *,const unsigned long *,const unsigned long *,unsigned int);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[32]; };
struct answer closure_answer SEC(".bss.answer");
struct buffer { unsigned long before,words[4],after; };
static struct buffer left,right,output;
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int seed=request->seed&511, mode=(seed>>5)&3;
  unsigned int bits=seed&255;
  if (seed&256) bits=((seed&3)+1)*64;
#ifdef WRITE_BITMAP_OOB_DRIVER
  bits=4096; /* Admission-only negative fixture; never run as a native oracle. */
#endif
  unsigned long guard=0x9e3779b97f4a7c15UL^seed;
  left.before=left.after=right.before=right.after=output.before=output.after=guard;
  for (unsigned int i=0;i<4;++i) {
    unsigned long value=(guard+0x2545f4914f6cdd1dUL*i)^(1UL<<(seed&63));
    left.words[i]=seed&16 ? value : 0;
    right.words[i]=seed&8 ? ~value : value;
    output.words[i]=0xdedadead00000000UL+seed+i;
  }
  unsigned long *destination=mode==1 || mode==3 ? left.words : mode==2 ? right.words : output.words;
  const unsigned long *first=left.words,*second=mode==3 ? left.words : right.words;
  if (request->function==0) {
    closure_answer.result=__bitmap_and(destination,first,second,bits);
    for (unsigned int i=0;i<4;++i)closure_answer.values[i]=destination[i];
    __bitmap_or(destination,first,second,bits);
    for (unsigned int i=0;i<4;++i)closure_answer.values[4+i]=destination[i];
    __bitmap_xor(destination,first,second,bits);
  } else if (request->function==1) {
    __bitmap_xor(destination,first,second,bits);
    for (unsigned int i=0;i<4;++i)closure_answer.values[i]=destination[i];
    __bitmap_or(destination,first,second,bits);
    for (unsigned int i=0;i<4;++i)closure_answer.values[4+i]=destination[i];
    closure_answer.result=__bitmap_and(destination,first,second,bits);
  } else return 1;
  for (unsigned int i=0;i<4;++i) {
    closure_answer.values[8+i]=destination[i];
    closure_answer.values[12+i]=left.words[i];
    closure_answer.values[16+i]=right.words[i];
    closure_answer.values[20+i]=output.words[i];
  }
  closure_answer.values[24]=left.before; closure_answer.values[25]=left.after;
  closure_answer.values[26]=right.before; closure_answer.values[27]=right.after;
  closure_answer.values[28]=output.before; closure_answer.values[29]=output.after;
  closure_answer.values[30]=bits; closure_answer.values[31]=mode;
  closure_answer.untouched=left.before!=guard || left.after!=guard ||
      right.before!=guard || right.after!=guard || output.before!=guard || output.after!=guard;
  return closure_answer.untouched ? 1 : 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
  for(unsigned int function=0;function<2;++function)
    for(unsigned int seed=0;seed<512;++seed) {
      struct request request={function,seed};
      if(write_closure_driver(&request))return 1;
      printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
      for(unsigned int i=0;i<32;++i)printf(" %lu",closure_answer.values[i]);
      puts("");
    }
  return 0;
}
#endif

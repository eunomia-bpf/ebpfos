/* SPDX-License-Identifier: GPL-2.0-only */
/* Original mixed-width bitmap exports on distinct, unpublished buffers. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
extern void __bitmap_complement(unsigned long *,const unsigned long *,unsigned int);
extern void bitmap_from_arr32(unsigned long *,const unsigned int *,unsigned int);
extern void bitmap_to_arr32(unsigned int *,const unsigned long *,unsigned int);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[32]; };
struct answer closure_answer SEC(".bss.answer");
struct wide_buffer { unsigned long before,words[4],after; };
struct narrow_buffer { unsigned long before; unsigned int words[8]; unsigned long after; };
static struct wide_buffer wide_source,wide_output;
static struct narrow_buffer narrow_source,narrow_output;
static unsigned long pair(const unsigned int *words,unsigned int i) {
  return (unsigned long)words[2*i]|((unsigned long)words[2*i+1]<<32);
}
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int seed=request->seed&511,bits=seed==511 ? 256 : seed&255;
  unsigned long guard=0x9e3779b97f4a7c15UL^seed;
  wide_source.before=wide_source.after=wide_output.before=wide_output.after=guard;
  narrow_source.before=narrow_source.after=narrow_output.before=narrow_output.after=guard;
  for (unsigned int i=0;i<4;++i) {
    wide_output.words[i]=(guard+0x2545f4914f6cdd1dUL*i)^(1UL<<(seed&63));
    wide_source.words[i]=0;
  }
  __bitmap_complement(wide_source.words,wide_output.words,256);
  bitmap_to_arr32(narrow_source.words,wide_source.words,256);
  for (unsigned int i=0;i<4;++i) wide_output.words[i]=0xdedadead00000000UL+seed+i;
  for (unsigned int i=0;i<8;++i) narrow_output.words[i]=0xa5f00000U+seed+i;
  if (request->function==0) {
    bitmap_to_arr32(narrow_output.words,wide_source.words,bits);
    for (unsigned int i=0;i<4;++i) closure_answer.values[i]=pair(narrow_output.words,i);
    bitmap_from_arr32(wide_output.words,narrow_output.words,bits);
    for (unsigned int i=0;i<4;++i) closure_answer.values[4+i]=wide_output.words[i];
  } else if (request->function==1) {
    bitmap_from_arr32(wide_output.words,narrow_source.words,bits);
    for (unsigned int i=0;i<4;++i) closure_answer.values[i]=wide_output.words[i];
    bitmap_to_arr32(narrow_output.words,wide_output.words,bits);
    for (unsigned int i=0;i<4;++i) closure_answer.values[4+i]=pair(narrow_output.words,i);
  } else return 1;
  unsigned int untouched=wide_source.before!=guard || wide_source.after!=guard ||
      wide_output.before!=guard || wide_output.after!=guard ||
      narrow_source.before!=guard || narrow_source.after!=guard ||
      narrow_output.before!=guard || narrow_output.after!=guard;
  for (unsigned int i=0;i<4;++i) {
    unsigned long expected=~((guard+0x2545f4914f6cdd1dUL*i)^(1UL<<(seed&63)));
    untouched|=wide_source.words[i]!=expected || pair(narrow_source.words,i)!=expected;
    closure_answer.values[9+i]=wide_source.words[i];
    closure_answer.values[15+i]=wide_output.words[i];
    closure_answer.values[21+i]=pair(narrow_source.words,i);
    closure_answer.values[27+i]=pair(narrow_output.words,i);
  }
  closure_answer.values[8]=wide_source.before; closure_answer.values[13]=wide_source.after;
  closure_answer.values[14]=wide_output.before; closure_answer.values[19]=wide_output.after;
  closure_answer.values[20]=narrow_source.before; closure_answer.values[25]=narrow_source.after;
  closure_answer.values[26]=narrow_output.before; closure_answer.values[31]=narrow_output.after;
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

/* SPDX-License-Identifier: GPL-2.0-only */
/* Original key rotation and consumption, in a private source-data instance. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
extern void crng_fast_key_erasure(struct chacha_state *,unsigned char *,unsigned long);
_Static_assert(sizeof(struct chacha_state)==64,"source state layout");
_Static_assert(sizeof(base_crng)==SOURCE_SIZE_GLOBAL_base_crng,"source global layout");
_Static_assert(sizeof(base_crng)==48,"fixture observes complete global storage");
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[40]; };
struct answer closure_answer SEC(".bss.answer");
struct fixture { unsigned long before; struct chacha_state state; unsigned char output[32]; unsigned long after; };
static struct fixture active;
static unsigned long word(const unsigned char *bytes) {
  unsigned long value=0;
  for (unsigned int i=0;i<8;++i)value|=(unsigned long)bytes[i]<<(8*i);
  return value;
}
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int seed=request->seed&511,len=seed%33;
  if (request->function>1)return 1;
  unsigned long guard=0xfedcba9876543210UL^seed;
  active.before=active.after=guard;
  unsigned char *global=(unsigned char *)&base_crng;
  for (unsigned int i=0;i<48;++i)global[i]=(unsigned char)(seed*13+i*29);
  for (unsigned int i=0;i<32;++i)active.output[i]=(unsigned char)(seed*7+i*31);
  unsigned char *state=(unsigned char *)&active.state;
  unsigned char *output=request->function ? state+16 : active.output;
  for (unsigned int i=0;i<4;++i)closure_answer.values[16+i]=word(global+i*8);
  crng_fast_key_erasure(&active.state,output,len);
  for (unsigned int i=0;i<8;++i)closure_answer.values[i]=word(state+i*8);
  for (unsigned int i=0;i<4;++i)closure_answer.values[20+i]=word(global+i*8);
  for (unsigned int i=0;i<4;++i)closure_answer.values[28+i]=word(active.output+i*8);
  crng_fast_key_erasure(&active.state,output,32-len);
  for (unsigned int i=0;i<8;++i)closure_answer.values[8+i]=word(state+i*8);
  for (unsigned int i=0;i<4;++i)closure_answer.values[24+i]=word(global+i*8);
  for (unsigned int i=0;i<4;++i)closure_answer.values[32+i]=word(active.output+i*8);
  closure_answer.values[36]=word(global+32);closure_answer.values[37]=word(global+40);
  closure_answer.values[38]=active.before;closure_answer.values[39]=active.after;
  unsigned int untouched=active.before!=guard || active.after!=guard;
  for (unsigned int i=32;i<48;++i)untouched|=global[i]^(unsigned char)(seed*13+i*29);
  unsigned int end=request->function ? 0 : (len>32-len?len:32-len);
  for (unsigned int i=end;i<32;++i)untouched|=active.output[i]^(unsigned char)(seed*7+i*31);
  closure_answer.result=0;closure_answer.untouched=untouched;
  return untouched?1:0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
  for (unsigned int function=0;function<2;++function)
    for (unsigned int seed=0;seed<512;++seed) {
      struct request request={function,seed};
      if (write_closure_driver(&request))return 1;
      printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
      for (unsigned int i=0;i<40;++i)printf(" %lu",closure_answer.values[i]);
      puts("");
    }
  return 0;
}
#endif

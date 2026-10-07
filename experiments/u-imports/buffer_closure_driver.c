/* SPDX-License-Identifier: GPL-2.0-only */
/* Private fixtures; both original Linux bodies are linked from canonical IR. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
_Static_assert(sizeof(struct chacha_state)==SOURCE_SIZE_chacha_state,"source size");
_Static_assert(__builtin_offsetof(struct chacha_state,x)==SOURCE_OFFSET_chacha_state_x,"source offset");
_Static_assert(sizeof(((struct chacha_state *)0)->x)==64,"source word array");
extern void chacha_permute(struct chacha_state *,int);
extern void chacha_block_generic(struct chacha_state *,unsigned char *,int);
extern void hchacha_block_generic(const struct chacha_state *,unsigned int *,int);
struct request { unsigned int function,seed; };
struct answer {
  int result; unsigned int untouched;
  unsigned int state[16]; unsigned char output[64];
};
struct answer closure_answer SEC(".bss.answer");
static struct {
  unsigned long before[2]; struct chacha_state state; unsigned long after[2];
} words;
static struct {
  unsigned long before[2];
  union { unsigned char bytes[64]; unsigned int output_words[16]; };
  unsigned long after[2];
} block;

SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int seed=request->seed&511;
  unsigned long guard=0xfedcba9876543210UL^seed;
  words.before[0]=words.before[1]=words.after[0]=words.after[1]=guard;
  block.before[0]=block.before[1]=block.after[0]=block.after[1]=guard;
  for (unsigned int i=0;i<16;++i)
    words.state.x[i]=seed&64 ? ~0U-i*seed : seed*0x9e3779b9U+i*0x1020304U;
  /* Counter wrap and zero words are real inputs, not source specializations. */
  if (seed&128) words.state.x[12]=~0U;
  if (seed&256) words.state.x[0]=0;
  for (unsigned int i=0;i<64;++i) block.bytes[i]=0xa5;
  int rounds=8;
  if (seed&1) rounds=12;
  if (seed&2) rounds=20;
  if (request->function==0) chacha_permute(&words.state,rounds);
  else if (request->function==1) {
#ifdef WRITE_HCHACHA_DRIVER
    hchacha_block_generic(&words.state,block.output_words,rounds);
#else
    chacha_block_generic(&words.state,block.bytes,rounds);
#endif
  }
  else return 1;
  closure_answer.result=0;
  closure_answer.untouched=words.before[0]!=guard || words.before[1]!=guard ||
      words.after[0]!=guard || words.after[1]!=guard || block.before[0]!=guard ||
      block.before[1]!=guard || block.after[0]!=guard || block.after[1]!=guard;
  for (unsigned int i=0;i<16;++i) closure_answer.state[i]=words.state.x[i];
  for (unsigned int i=0;i<64;++i) closure_answer.output[i]=block.bytes[i];
  return closure_answer.untouched ? 1 : 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
  for (unsigned int function=0;function<2;++function)
    for (unsigned int seed=0;seed<512;++seed) {
      struct request request={function,seed};
      if (write_closure_driver(&request)) return 1;
      printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
      for (unsigned int i=0;i<16;++i) printf(" %u",closure_answer.state[i]);
      for (unsigned int i=0;i<64;++i) printf(" %u",closure_answer.output[i]);
      puts("");
    }
  return 0;
}
#endif

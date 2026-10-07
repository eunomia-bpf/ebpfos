/* SPDX-License-Identifier: GPL-2.0-only */
/* Original stream producer and cursor/copy consumer on private storage. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
extern void chacha_block_generic(struct chacha_state *,unsigned char *,int);
extern long memory_read_from_buffer(void *,unsigned long,long long *,const void *,unsigned long);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[48]; };
struct answer closure_answer SEC(".bss.answer");
static struct { unsigned long before; struct chacha_state state; unsigned long after; } words;
static struct buffer { unsigned long before; unsigned char bytes[64]; unsigned long after; } source,output;
static struct { unsigned long before; long long value; unsigned long after; } cursor;
static unsigned long pack(const unsigned char *p) {
  unsigned long word=0;
  for (unsigned int i=0;i<8;++i) word|=(unsigned long)p[i]<<(8*i);
  return word;
}
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int seed=request->seed&511;
  unsigned long guard=0xfedcba9876543210UL^seed;
  words.before=words.after=source.before=source.after=output.before=output.after=cursor.before=cursor.after=guard;
  for (unsigned int i=0;i<16;++i) words.state.x[i]=seed*0x9e3779b9U+i*0x1020304U;
  for (unsigned int i=0;i<64;++i) output.bytes[i]=0xa5;
  chacha_block_generic(&words.state,source.bytes,seed&1 ? 12 : 8);
  switch (seed>>6) {
  case 0: cursor.value=0; break;
  case 1: cursor.value=1; break;
  case 2: cursor.value=31; break;
  case 3: cursor.value=63; break;
  case 4: cursor.value=64; break;
  case 5: cursor.value=65; break;
  case 6: cursor.value=-1; break;
  default: cursor.value=0x7fffffffffffffffLL; break;
  }
  unsigned long available=request->function==0 ? 64 : seed&32 ? 32 : 0;
  unsigned long count=request->function==0 ? (seed&63)==63 ? 64 : seed&63 : (seed&31)*4;
  if (request->function>1) return 1;
  closure_answer.values[0]=memory_read_from_buffer(output.bytes,count,&cursor.value,source.bytes,available);
  closure_answer.values[1]=cursor.value;
  for (unsigned int i=0;i<8;++i) closure_answer.values[4+i]=pack(output.bytes+8*i);
  closure_answer.values[2]=memory_read_from_buffer(output.bytes+32,seed&15,&cursor.value,source.bytes,available);
  closure_answer.values[3]=cursor.value;
  for (unsigned int i=0;i<8;++i) {
    closure_answer.values[13+i]=(unsigned long)words.state.x[2*i]|((unsigned long)words.state.x[2*i+1]<<32);
    closure_answer.values[23+i]=pack(source.bytes+8*i);
    closure_answer.values[33+i]=pack(output.bytes+8*i);
  }
  closure_answer.values[12]=words.before; closure_answer.values[21]=words.after;
  closure_answer.values[22]=source.before; closure_answer.values[31]=source.after;
  closure_answer.values[32]=output.before; closure_answer.values[41]=output.after;
  closure_answer.values[42]=cursor.before; closure_answer.values[43]=cursor.value;
  closure_answer.values[44]=cursor.after;
  closure_answer.values[45]=available; closure_answer.values[46]=count; closure_answer.values[47]=seed;
  closure_answer.result=0;
  closure_answer.untouched=words.before!=guard || words.after!=guard || source.before!=guard || source.after!=guard ||
      output.before!=guard || output.after!=guard || cursor.before!=guard || cursor.after!=guard;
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
      for (unsigned int i=0;i<48;++i) printf(" %lu",closure_answer.values[i]);
      puts("");
    }
  return 0;
}
#endif

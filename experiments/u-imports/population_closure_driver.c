/* SPDX-License-Identifier: GPL-2.0-only */
/* Original population bookkeeping, on one private unreserved chunk. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
_Static_assert(sizeof(struct pcpu_chunk)==SOURCE_SIZE_pcpu_chunk,"source chunk layout");
_Static_assert(SOURCE_OFFSET_pcpu_chunk_populated%8==0,"bitmap alignment");
_Static_assert(SOURCE_SIZE_pcpu_chunk==128,"fixture output covers the complete record");
extern void pcpu_chunk_populated(struct pcpu_chunk *,int,int);
extern void pcpu_chunk_depopulated(struct pcpu_chunk *,int,int);
extern unsigned long pcpu_nr_populated;
extern int pcpu_nr_empty_pop_pages;
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[40]; };
struct answer closure_answer SEC(".bss.answer");
enum { STORAGE_BYTES=SOURCE_SIZE_pcpu_chunk+32 };
union chunk_storage { struct pcpu_chunk chunk; unsigned char bytes[STORAGE_BYTES]; };
struct fixture { unsigned long before,pad; union chunk_storage storage; unsigned long after; };
static struct fixture active __attribute__((aligned(16)));
static unsigned long word(const unsigned char *bytes) {
  unsigned long result=0;
  for (unsigned int i=0;i<8;++i) result|=(unsigned long)bytes[i]<<(i*8);
  return result;
}
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int seed=request->seed&511,start=seed&127;
  int length=seed&256 ? 129 : (seed>>1)&63;
  if (request->function>1) return 1;
  unsigned long guard=0xfedcba9876543210UL^seed;
  active.before=active.pad=active.after=guard;
  for (unsigned int i=0;i<STORAGE_BYTES;++i) active.storage.bytes[i]=0;
  struct pcpu_chunk *chunk=&active.storage.chunk;
  chunk->free_bytes=123456+(int)seed;
  chunk->nr_pages=256;
  chunk->nr_populated=request->function ? 256 : 0;
  chunk->nr_empty_pop_pages=chunk->nr_populated;
  chunk->isolated=!!(seed&128);
  chunk->immutable=!!(seed&32);
  pcpu_nr_populated=10000+seed+(unsigned int)chunk->nr_populated;
  pcpu_nr_empty_pop_pages=2000+(int)seed+(chunk->isolated ? 0 : chunk->nr_populated);
  for (unsigned int i=SOURCE_OFFSET_pcpu_chunk_populated;i<STORAGE_BYTES;++i)
    active.storage.bytes[i]=request->function ? 255 : 0;
  if (!request->function) pcpu_chunk_populated(chunk,(int)start,(int)start+length);
  else pcpu_chunk_depopulated(chunk,(int)start,(int)start+length);
  for (unsigned int i=0;i<4;++i)
    closure_answer.values[i]=word(active.storage.bytes+SOURCE_OFFSET_pcpu_chunk_populated+i*8);
  closure_answer.values[4]=(unsigned int)chunk->nr_populated;
  closure_answer.values[5]=(unsigned int)chunk->nr_empty_pop_pages;
  closure_answer.values[6]=pcpu_nr_populated;
  closure_answer.values[7]=(unsigned int)pcpu_nr_empty_pop_pages;
  if (!request->function) pcpu_chunk_depopulated(chunk,(int)start,(int)start+length);
  else pcpu_chunk_populated(chunk,(int)start,(int)start+length);
  for (unsigned int i=0;i<STORAGE_BYTES/8;++i)
    closure_answer.values[8+i]=word(active.storage.bytes+i*8);
  closure_answer.values[28]=active.before;
  closure_answer.values[29]=active.pad;
  closure_answer.values[30]=active.after;
  closure_answer.values[31]=pcpu_nr_populated;
  closure_answer.values[32]=(unsigned int)pcpu_nr_empty_pop_pages;
  closure_answer.values[33]=start;
  closure_answer.values[34]=length;
  closure_answer.values[35]=chunk->isolated;
  closure_answer.values[36]=chunk->immutable;
  closure_answer.values[37]=seed;
  closure_answer.values[38]=request->function;
  closure_answer.values[39]=STORAGE_BYTES;
  unsigned int untouched=active.before!=guard || active.pad!=guard || active.after!=guard;
  closure_answer.result=0; closure_answer.untouched=untouched;
  return untouched ? 1 : 0;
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
      for (unsigned int i=0;i<40;++i) printf(" %lu",closure_answer.values[i]);
      puts("");
    }
  return 0;
}
#endif

/* SPDX-License-Identifier: GPL-2.0-only */
/* Private borrowed descriptor; original source exports are linked from IR. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
_Static_assert(sizeof(struct bpf_dynptr_kern)==SOURCE_SIZE_bpf_dynptr_kern,"source descriptor layout");
_Static_assert(sizeof(enum bpf_dynptr_type)==SOURCE_SIZE_bpf_dynptr_type,"source enum ABI");
_Static_assert(__builtin_offsetof(struct bpf_dynptr_kern,data)==SOURCE_OFFSET_bpf_dynptr_kern_data,"source data");
_Static_assert(__builtin_offsetof(struct bpf_dynptr_kern,size)==SOURCE_OFFSET_bpf_dynptr_kern_size,"source size");
_Static_assert(__builtin_offsetof(struct bpf_dynptr_kern,offset)==SOURCE_OFFSET_bpf_dynptr_kern_offset,"source offset");
extern void bpf_dynptr_init(struct bpf_dynptr_kern *,void *,enum bpf_dynptr_type,u32,u32);
extern void bpf_dynptr_set_rdonly(struct bpf_dynptr_kern *);
extern _Bool __bpf_dynptr_is_rdonly(const struct bpf_dynptr_kern *);
extern void bpf_dynptr_set_null(struct bpf_dynptr_kern *);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
static struct { unsigned long before,words[4],after; } payload;
SEC("syscall") int write_closure_driver(const struct request *request)
{
  unsigned int seed=request->seed&511;
  unsigned long guard=0x123456789abcdef0UL^seed;
  struct { unsigned long before; struct bpf_dynptr_kern ptr; unsigned long after; } storage;
  storage.before=storage.after=payload.before=payload.after=guard;
  for (unsigned int i=0;i<4;++i) payload.words[i]=guard+i;
  unsigned int offset=seed&31;
  unsigned int size=32-offset;
  void *data=payload.words;
  if (seed&256) { data=0; offset=size=0; }
  bpf_dynptr_init(&storage.ptr,data,BPF_DYNPTR_TYPE_LOCAL,offset,size);
  closure_answer.untouched=__bpf_dynptr_is_rdonly(&storage.ptr)!=0;
  if (request->function==1) bpf_dynptr_set_rdonly(&storage.ptr);
  else if (request->function!=0) return 1;
  closure_answer.result=__bpf_dynptr_is_rdonly(&storage.ptr);
  closure_answer.values[0]=storage.ptr.size;
  closure_answer.values[1]=storage.ptr.offset;
  /* The verifier must retain the real borrowed pointer through the field.
   * This cast interprets its eight-byte payload, granting no authority. */
  if (storage.ptr.data) closure_answer.values[2]=*(unsigned long *)storage.ptr.data;
  else closure_answer.values[2]=0;
  bpf_dynptr_set_null(&storage.ptr);
  closure_answer.values[3]=storage.ptr.data!=0 || storage.ptr.size!=0 ||
      storage.ptr.offset!=0 || __bpf_dynptr_is_rdonly(&storage.ptr);
  closure_answer.untouched|=storage.before!=guard || storage.after!=guard ||
      payload.before!=guard || payload.after!=guard;
  for (unsigned int i=0;i<4;++i)
    if (payload.words[i]!=guard+i) closure_answer.untouched=1;
  return closure_answer.untouched ? 1 : 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void)
{
  for (unsigned int function=0;function<2;++function)
    for (unsigned int seed=0;seed<512;++seed) {
      struct request request={function,seed};
      if (write_closure_driver(&request)) return 1;
      unsigned int offset=seed&256 ? 0 : seed&31;
      unsigned int size=seed&256 ? 0 : 32-offset;
      unsigned int encoded=(BPF_DYNPTR_TYPE_LOCAL<<28)|size|(function ? 0x80000000U : 0);
      unsigned long word=seed&256 ? 0 : 0x123456789abcdef0UL^seed;
      if (closure_answer.result!=(int)function || closure_answer.values[0]!=encoded ||
          closure_answer.values[1]!=offset || closure_answer.values[2]!=word || closure_answer.values[3]) return 1;
      printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
          closure_answer.result,closure_answer.untouched,closure_answer.values[0],
          closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
    }
  return 0;
}
#endif

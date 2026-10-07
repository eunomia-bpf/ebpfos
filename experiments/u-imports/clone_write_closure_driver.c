/* SPDX-License-Identifier: GPL-2.0-only */
/* Original descriptor exports linked from IR; private, non-owning storage. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
_Static_assert(sizeof(struct bpf_dynptr)==SOURCE_SIZE_bpf_dynptr,"source public layout");
_Static_assert(sizeof(struct bpf_dynptr_kern)==SOURCE_SIZE_bpf_dynptr_kern,"source private layout");
_Static_assert(sizeof(struct bpf_dynptr)==sizeof(struct bpf_dynptr_kern),"source storage views");
_Static_assert(_Alignof(struct bpf_dynptr)==_Alignof(struct bpf_dynptr_kern),"source alignment");
_Static_assert(sizeof(enum bpf_dynptr_type)==SOURCE_SIZE_bpf_dynptr_type,"source enum ABI");
_Static_assert(__builtin_offsetof(struct bpf_dynptr_kern,data)==SOURCE_OFFSET_bpf_dynptr_kern_data,"data field");
_Static_assert(__builtin_offsetof(struct bpf_dynptr_kern,size)==SOURCE_OFFSET_bpf_dynptr_kern_size,"size field");
_Static_assert(__builtin_offsetof(struct bpf_dynptr_kern,offset)==SOURCE_OFFSET_bpf_dynptr_kern_offset,"offset field");
extern void bpf_dynptr_init(struct bpf_dynptr_kern *,void *,enum bpf_dynptr_type,u32,u32);
extern int bpf_dynptr_clone(const struct bpf_dynptr *,struct bpf_dynptr *);
extern _Bool bpf_dynptr_is_null(const struct bpf_dynptr *);
extern _Bool bpf_dynptr_is_rdonly(const struct bpf_dynptr *);
extern void bpf_dynptr_set_rdonly(struct bpf_dynptr_kern *);
extern void bpf_dynptr_set_null(struct bpf_dynptr_kern *);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
static struct { unsigned long before,words[4],after; } payload;
SEC("syscall") int write_closure_driver(const struct request *request)
{
  unsigned int seed=request->seed&511,mode=request->function;
  if (mode>1) return 1;
  unsigned long guard=0x123456789abcdef0UL^seed;
  struct { unsigned long before; struct bpf_dynptr_kern original,copy; unsigned long after; } storage;
  storage.before=storage.after=payload.before=payload.after=guard;
  for (unsigned int i=0;i<4;++i) payload.words[i]=guard+i;
  unsigned int offset=seed&256 ? 0 : seed&31;
  unsigned int size=seed&256 ? 0 : 32-offset;
  void *data=seed&256 ? 0 : payload.words;
  bpf_dynptr_init(&storage.original,data,BPF_DYNPTR_TYPE_LOCAL,offset,size);
  bpf_dynptr_init(&storage.copy,payload.words,BPF_DYNPTR_TYPE_LOCAL,7,25);
  if (mode) bpf_dynptr_set_rdonly(&storage.original);
  const struct bpf_dynptr *original=(const struct bpf_dynptr *)&storage.original;
  struct bpf_dynptr *copy=(struct bpf_dynptr *)&storage.copy;
  closure_answer.result=bpf_dynptr_clone(original,copy);
  closure_answer.values[0]=storage.copy.size|((unsigned long)storage.copy.offset<<32);
  closure_answer.values[1]=storage.original.size|((unsigned long)storage.original.offset<<32);
  closure_answer.values[3]=bpf_dynptr_is_null(original)|(bpf_dynptr_is_null(copy)<<1)|
      (bpf_dynptr_is_rdonly(original)<<2)|(bpf_dynptr_is_rdonly(copy)<<3);
  closure_answer.untouched=storage.copy.data!=data || storage.original.data!=data;
  /* Clearing one non-owning alias neither frees the payload nor invalidates
   * the clone. Its real pointer must remain tracked through the source copy. */
  bpf_dynptr_set_null(&storage.original);
  closure_answer.values[2]=storage.copy.data ? *(unsigned long *)storage.copy.data : 0;
  bpf_dynptr_set_null(&storage.copy);
  closure_answer.untouched|=storage.original.data!=0 || storage.original.size!=0 ||
      storage.original.offset!=0 || storage.copy.data!=0 || storage.copy.size!=0 ||
      storage.copy.offset!=0 || !bpf_dynptr_is_null(original) || !bpf_dynptr_is_null(copy) ||
      bpf_dynptr_is_rdonly(original) || bpf_dynptr_is_rdonly(copy) ||
      storage.before!=guard || storage.after!=guard || payload.before!=guard || payload.after!=guard;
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
      unsigned long offset=seed&256 ? 0 : seed&31;
      unsigned int size=seed&256 ? 0 : 32-offset;
      unsigned long encoded=(BPF_DYNPTR_TYPE_LOCAL<<28)|size|(function ? 0x80000000U : 0);
      encoded|=offset<<32;
      int result=seed&256 ? -22 : 0;
      unsigned long cloned=seed&256 ? 0 : encoded;
      unsigned long word=seed&256 ? 0 : 0x123456789abcdef0UL^seed;
      unsigned long states=seed&256 ? 3 : function ? 12 : 0;
      if (closure_answer.result!=result || closure_answer.values[0]!=cloned ||
          closure_answer.values[1]!=encoded || closure_answer.values[2]!=word ||
          closure_answer.values[3]!=states) return 1;
      printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
          closure_answer.result,closure_answer.untouched,closure_answer.values[0],
          closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
    }
  return 0;
}
#endif

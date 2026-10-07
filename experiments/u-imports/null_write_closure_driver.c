/* SPDX-License-Identifier: GPL-2.0-only */
/* Private initialization/borrow fixtures; both Linux bodies come from IR. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
_Static_assert(sizeof(struct pid)==SOURCE_SIZE_pid,"source pid layout");
_Static_assert(sizeof(struct bpf_dynptr_kern)==SOURCE_SIZE_bpf_dynptr_kern,"source descriptor layout");
_Static_assert(__builtin_offsetof(struct pid,ino)==SOURCE_OFFSET_pid_ino,"source ino");
_Static_assert(__builtin_offsetof(struct pid,stashed)==SOURCE_OFFSET_pid_stashed,"source stashed");
_Static_assert(__builtin_offsetof(struct pid,attr)==SOURCE_OFFSET_pid_attr,"source attr");
_Static_assert(__builtin_offsetof(struct bpf_dynptr_kern,data)==SOURCE_OFFSET_bpf_dynptr_kern_data,"source data");
_Static_assert(__builtin_offsetof(struct bpf_dynptr_kern,size)==SOURCE_OFFSET_bpf_dynptr_kern_size,"source size");
_Static_assert(__builtin_offsetof(struct bpf_dynptr_kern,offset)==SOURCE_OFFSET_bpf_dynptr_kern_offset,"source offset");
extern void pidfs_prepare_pid(struct pid *);
extern void bpf_dynptr_set_null(struct bpf_dynptr_kern *);
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
SEC("syscall") int write_closure_driver(const struct request *request)
{
  unsigned int seed=request->seed&511;
  unsigned long guard=0x123456789abcdef0UL^seed;
  closure_answer.result=0;
  closure_answer.untouched=0;
  if (request->function==0) {
    struct { unsigned long before; struct pid pid; unsigned long after; } storage;
    storage.before=storage.after=guard;
    /* These bytes are private construction storage, not a published pid.
     * No unrelated pointer representation is interpreted or dereferenced. */
    unsigned char *bytes=(unsigned char *)&storage.pid;
    for (unsigned int i=0;i<sizeof(storage.pid);++i) bytes[i]=(unsigned char)(seed+i);
    storage.pid.stashed=0; storage.pid.attr=0;
    storage.pid.ino=~guard;
    pidfs_prepare_pid(&storage.pid);
    for (unsigned int i=0;i<sizeof(storage.pid);++i) {
      if ((i>=SOURCE_OFFSET_pid_ino && i<SOURCE_OFFSET_pid_ino+8) ||
          (i>=SOURCE_OFFSET_pid_stashed && i<SOURCE_OFFSET_pid_stashed+8) ||
          (i>=SOURCE_OFFSET_pid_attr && i<SOURCE_OFFSET_pid_attr+8)) continue;
      if (bytes[i]!=(unsigned char)(seed+i)) closure_answer.untouched=1;
    }
    closure_answer.untouched|=storage.before!=guard || storage.after!=guard;
    closure_answer.values[0]=storage.pid.ino;
    closure_answer.values[1]=storage.pid.stashed!=0;
    closure_answer.values[2]=storage.pid.attr!=0;
  } else if (request->function==1) {
    struct { unsigned long before; struct bpf_dynptr_kern ptr; unsigned long after; } storage;
    unsigned long borrowed=~guard;
    storage.before=storage.after=guard;
    storage.ptr.data=seed&1 ? &borrowed : 0;
    storage.ptr.size=seed&2 ? 0xffffffffU : seed*0x01010101U;
    storage.ptr.offset=seed&4 ? 0xffffffffU : seed*0x12345U;
    bpf_dynptr_set_null(&storage.ptr);
    closure_answer.untouched=borrowed!=~guard || storage.before!=guard || storage.after!=guard;
    closure_answer.values[0]=storage.ptr.data!=0;
    closure_answer.values[1]=storage.ptr.size;
    closure_answer.values[2]=storage.ptr.offset;
  } else return 1;
  closure_answer.values[3]=guard;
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
      if (closure_answer.values[0] || closure_answer.values[1] || closure_answer.values[2]) return 1;
      printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
          closure_answer.result,closure_answer.untouched,closure_answer.values[0],
          closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
    }
  return 0;
}
#endif

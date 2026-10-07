/* SPDX-License-Identifier: GPL-2.0-only */
/* Fixtures, not replacements: the two Linux bodies come from original IR. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
#define OFFSET(type, member) _Static_assert(__builtin_offsetof(struct type, member)==SOURCE_OFFSET_##type##_##member,"fixture offset mismatch")
_Static_assert(sizeof(struct linux_binprm)==SOURCE_SIZE_linux_binprm,"binprm size mismatch");
_Static_assert(sizeof(struct mm_struct)==SOURCE_SIZE_mm_struct,"mm size mismatch");
OFFSET(linux_binprm, argmin); OFFSET(linux_binprm, argc); OFFSET(linux_binprm, envc);
OFFSET(linux_binprm, p); OFFSET(linux_binprm, rlim_stack);
OFFSET(mm_struct, total_vm); OFFSET(mm_struct, data_vm);
OFFSET(mm_struct, exec_vm); OFFSET(mm_struct, stack_vm);
extern int bprm_stack_limits(struct linux_binprm *);
extern void vm_stat_account(struct mm_struct *, unsigned long, long);
struct request { unsigned int function, seed; };
struct answer { int result; unsigned int untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
static struct linux_binprm bprm __attribute__((aligned(64)));
static struct mm_struct mm __attribute__((aligned(64)));
static const int counts[] = {0,1,16000,2147483647};
static const unsigned long limits[] = {0,4096,524288,8388608,33554432,~0ul,1048576,16777216};
static const unsigned long modes[] = {0,2,4,6,8,10,256,260};

/* Compare every other byte to its zero fixture value, excluding only fields
 * initialized by the fixture and fields written by the source. */
static __attribute__((always_inline)) inline unsigned int extra_bytes(void) {
  unsigned int result=0;
  for (unsigned int i=0;i<sizeof(bprm);++i) {
    if ((i>=SOURCE_OFFSET_linux_binprm_argmin && i<SOURCE_OFFSET_linux_binprm_argmin+8) ||
        (i>=SOURCE_OFFSET_linux_binprm_p && i<SOURCE_OFFSET_linux_binprm_p+8) ||
        (i>=SOURCE_OFFSET_linux_binprm_argc && i<SOURCE_OFFSET_linux_binprm_envc+4) ||
        (i>=SOURCE_OFFSET_linux_binprm_rlim_stack && i<SOURCE_OFFSET_linux_binprm_rlim_stack+16)) continue;
    result |= ((unsigned char *)&bprm)[i];
  }
  for (unsigned int i=0;i<sizeof(mm);++i) {
    if ((i>=SOURCE_OFFSET_mm_struct_total_vm && i<SOURCE_OFFSET_mm_struct_total_vm+8) ||
        (i>=SOURCE_OFFSET_mm_struct_data_vm && i<SOURCE_OFFSET_mm_struct_stack_vm+8)) continue;
    result |= ((unsigned char *)&mm)[i];
  }
  return result;
}
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int seed=request->seed&511;
  if (request->function==0) {
    bprm.argmin=0xdeadbeefUL;
    bprm.p=seed&256 ? 65536UL : 0x7fff0000UL;
    bprm.argc=seed&1 ? -1 : counts[(seed>>2)&3];
    bprm.envc=seed&2 ? -1 : counts[(seed>>4)&3];
    bprm.rlim_stack.rlim_cur=limits[(seed>>6)&7];
    bprm.rlim_stack.rlim_max=~0UL;
    closure_answer.result=bprm_stack_limits(&bprm);
    closure_answer.values[0]=bprm.argmin;
    closure_answer.values[1]=bprm.p;
    closure_answer.values[2]=bprm.rlim_stack.rlim_cur;
    closure_answer.values[3]=(unsigned long)(unsigned int)bprm.argc<<32 | (unsigned int)bprm.envc;
  } else if (request->function==1) {
    mm.total_vm=seed&64 ? ~0UL-4 : 1000;
    mm.exec_vm=10; mm.stack_vm=20; mm.data_vm=30;
    long pages=(seed>>3)&15;
    if (seed&128) pages=-pages;
    vm_stat_account(&mm,modes[seed&7],pages);
    closure_answer.result=0;
    closure_answer.values[0]=mm.total_vm;
    closure_answer.values[1]=mm.exec_vm;
    closure_answer.values[2]=mm.stack_vm;
    closure_answer.values[3]=mm.data_vm;
  } else return 1;
  closure_answer.untouched=extra_bytes();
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
      printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
          closure_answer.result,closure_answer.untouched,closure_answer.values[0],
          closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
    }
  return 0;
}
#endif

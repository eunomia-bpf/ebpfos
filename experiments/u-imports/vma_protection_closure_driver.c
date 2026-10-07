/* SPDX-License-Identifier: GPL-2.0-only */
/* Private owner; protection computation comes from the original source closure. */
#include <stdbool.h>
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
_Static_assert(sizeof(struct vm_area_struct)==192,"source VMA layout");
_Static_assert(sizeof(struct vm_operations_struct)==112,"source ops layout");
extern void vma_set_page_prot(struct vm_area_struct *);
extern const pgprot_t protection_map[16];
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[40]; };
struct answer closure_answer SEC(".bss.answer");
static volatile vm_fault_t fixture_fault_result;
static __attribute__((noinline)) vm_fault_t fixture_fault(struct vm_fault *fault)
{
  (void)fault;
  return fixture_fault_result;
}
SEC("syscall") int write_closure_driver(const struct request *request)
{
  unsigned int seed=request->seed&511;
  if (request->function>1) return 1;
  unsigned long flags=seed&15;
  if (seed&16) flags|=1UL<<27;
  if (seed&32) flags|=1UL<<22;
  if (seed&64) flags|=1UL<<12;
  if (seed&128) flags|=1UL<<10;
  if (request->function) flags|=1UL<<30;
  unsigned int profile=(seed>>7)&3;
  unsigned long guard=0xfedc1234ab987650UL^seed;
  struct {
    unsigned long before[4];
    struct vm_area_struct vma;
    unsigned long after[4];
  } __attribute__((aligned(32))) storage;
  struct vm_operations_struct operations;
  __builtin_memset(&storage,0,sizeof(storage));
  __builtin_memset(&operations,0,sizeof(operations));
  for (unsigned int i=0;i<4;++i) storage.before[i]=storage.after[i]=guard;
  storage.vma.flags.__vma_flags[0]=flags;
  storage.vma.vm_page_prot=protection_map[(seed>>4)&15];
  /* Preserve unrelated protection bits through the original source operation. */
  if (request->function) storage.vma.vm_page_prot.pgprot^=0x8000000000000000UL;
  if (profile) storage.vma.vm_ops=&operations;
  if (profile==2) operations.page_mkwrite=fixture_fault;
  if (profile==3) operations.pfn_mkwrite=fixture_fault;
  unsigned long before=storage.vma.vm_page_prot.pgprot;
  vma_set_page_prot(&storage.vma);
  unsigned int changed=storage.vma.vm_ops!=(profile?&operations:0) ||
      storage.vma.vm_file!=0 || storage.vma.flags.__vma_flags[0]!=flags ||
      operations.page_mkwrite!=(profile==2?fixture_fault:0) ||
      operations.pfn_mkwrite!=(profile==3?fixture_fault:0);
  for (unsigned int i=0;i<4;++i)
    changed|=storage.before[i]!=guard || storage.after[i]!=guard;
  /* Normalize only fixture pointer identities after checking actual equality. */
  storage.vma.vm_ops=0;
  operations.page_mkwrite=operations.pfn_mkwrite=0;
  closure_answer.values[0]=before;
  closure_answer.values[1]=profile;
  __builtin_memcpy(&closure_answer.values[2],&storage.vma,sizeof(storage.vma));
  __builtin_memcpy(&closure_answer.values[26],&operations,sizeof(operations));
  for (unsigned int i=0;i<sizeof(storage.vma);++i)
    if ((i<__builtin_offsetof(struct vm_area_struct,vm_page_prot) ||
         i>=__builtin_offsetof(struct vm_area_struct,vm_page_prot)+sizeof(pgprot_t)) &&
        (i<__builtin_offsetof(struct vm_area_struct,flags) ||
         i>=__builtin_offsetof(struct vm_area_struct,flags)+sizeof(storage.vma.flags)))
      changed|=((unsigned char *)&closure_answer.values[2])[i]!=0;
  for (unsigned int i=0;i<sizeof(operations);++i)
    changed|=((unsigned char *)&closure_answer.values[26])[i]!=0;
  closure_answer.result=fixture_fault(0);
  closure_answer.untouched=changed;
  return changed;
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
      printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
      for (unsigned int i=0;i<40;++i) printf(" %lu",closure_answer.values[i]);
      puts("");
    }
  return 0;
}
#endif

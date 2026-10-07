// SPDX-License-Identifier: GPL-2.0-only
// Integer-union fixtures. Linux bodies are linked from original source IR.
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
extern bool can_vma_merge_left(struct vma_merge_struct *);
extern bool can_vma_merge_right(struct vma_merge_struct *, bool);
static const struct anon_vma anon_identity = {.refcount = {.counter = 1}};
static const struct file file_identity;
struct request { unsigned int function, seed; };

static __attribute__((noinline)) int flags_fixture(unsigned int function,
                                                   unsigned int seed) {
  struct vma_merge_struct merge = {};
  struct vm_area_struct target = {};
  struct list_head node;
  target.vm_start = 4096; target.vm_end = 8192; target.vm_pgoff = 1;
  merge.start = function ? 0 : 8192;
  merge.end = function ? 4096 : 12288;
  merge.pgoff = function ? 0 : 2;
  if (seed & 1) {
    if (function) merge.next = (__typeof__(merge.next))&target;
    else merge.prev = (__typeof__(merge.prev))&target;
  }
  // Source reads the flag-struct view of these same union storage bytes.
  unsigned long base = (seed & 512) ? 0x8123456700000000UL : 0;
  unsigned long difference;
  switch ((seed >> 1) & 7) {
  case 0: difference = 0; break;
  case 1: difference = 2048; break; // VMA_IGNORE_MERGE_FLAGS.
  case 2: difference = 2; break;
  case 3: difference = 8; break;
  case 4: difference = 1UL << 63; break;
  case 5: difference = 1UL << 47; break;
  case 6: difference = ~0UL; break;
  default: difference = 2048 | 8; break;
  }
  target.flags.__vma_flags[0] = base;
  merge.vm_flags = base ^ difference;
  if (seed & 16) { if (function) ++merge.end; else ++merge.start; }
  if (seed & 32) merge.file = (__typeof__(merge.file))&file_identity;
  if (seed & 64) ++merge.pgoff;
  if (seed & 128) target.anon_vma = (struct anon_vma *)&anon_identity;
  if (seed & 256) {
    target.anon_vma_chain.next = target.anon_vma_chain.prev = &node;
    node.next = node.prev = &target.anon_vma_chain;
  } else {
    target.anon_vma_chain.next = target.anon_vma_chain.prev = &target.anon_vma_chain;
  }
  // The right-side subset has no merge-left candidate; the cross-VMA anon
  // compatibility branch is deliberately outside this fixture's coverage.
  return function ? can_vma_merge_right(&merge, 0) : can_vma_merge_left(&merge);
}
SEC("syscall") int flags_closure_driver(const struct request *request) {
  return flags_fixture(request->function & 1, request->seed & 1023);
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void) {
  for (unsigned int function = 0; function < 2; ++function)
    for (unsigned int seed = 0; seed < 1024; ++seed) {
      struct request request = {function, seed};
      printf("CASE %u %u %d\n", function, seed, flags_closure_driver(&request));
    }
  return 0;
}
#endif

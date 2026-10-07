// SPDX-License-Identifier: GPL-2.0-only
// Fixtures only. Both tested Linux bodies are linked from untouched source IR.
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define NOINLINE __attribute__((noinline))
#define SEC(name) __attribute__((section(name), used))
extern bool is_mergeable_anon_vma(struct vma_merge_struct *, bool);
extern struct anon_vma *reusable_anon_vma(struct vm_area_struct *,
    struct vm_area_struct *, struct vm_area_struct *);
static const struct anon_vma identities[2] = {
  {.refcount = {.counter = 1}}, {.refcount = {.counter = 1}}
};
static const struct file file_identity;
struct request { unsigned int function, seed; };

// These are constructors for test fixtures, not replacements for Linux code.
static __attribute__((always_inline)) inline void make_list(
    struct list_head *head, struct list_head *first,
    struct list_head *second, unsigned int shape) {
  head->next = head->prev = head;
  first->next = first->prev = head;
  second->next = second->prev = head;
  if (shape == 1) {
    head->next = head->prev = first;
  } else if (shape >= 2) {
    head->next = first;
    head->prev = second;
    first->next = second;
    second->prev = first;
  }
}

static NOINLINE int merge_fixture(unsigned int seed) {
  struct vma_merge_struct merge = {};
  struct vm_area_struct target = {};
  struct list_head first, second;
  bool next = (seed & 128) != 0;
  make_list(&target.anon_vma_chain, &first, &second, (seed >> 5) & 3);
  target.anon_vma = seed & 1 ? (struct anon_vma *)&identities[0] : 0;
  merge.anon_vma = seed & 2 ? (struct anon_vma *)&identities[(seed >> 2) & 1] : 0;
  if (next) merge.next = (__typeof__(merge.next))&target;
  else merge.prev = (__typeof__(merge.prev))&target;
  // The source's existing-middle invariant requires matching anon identities.
  if ((seed & 8) && merge.anon_vma == target.anon_vma)
    merge.middle = (__typeof__(merge.middle))&target;
  if (seed & 16) merge.copied_from = (__typeof__(merge.copied_from))&target;
  return is_mergeable_anon_vma(&merge, next);
}

static NOINLINE int reuse_fixture(unsigned int seed) {
  struct vm_area_struct left = {}, right = {};
  struct list_head first, second;
  struct vm_area_struct *old = seed & 128 ? &right : &left;
  left.vm_start = 4096; left.vm_end = 8192;
  right.vm_start = seed & 8 ? 12288 : 8192;
  right.vm_end = 16384;
  right.vm_pgoff = seed & 16 ? 9 : (right.vm_start - left.vm_start) / 4096;
  if (seed & 32) right.vm_file = (struct file *)&file_identity;
  if (seed & 64) right.flags.__vma_flags[0] |= 8; // VM_SHARED: incompatible.
  if (seed & 256) right.flags.__vma_flags[0] |= 2; // VM_WRITE: access-only.
  old->anon_vma = seed & 1 ? (struct anon_vma *)&identities[0] : 0;
  make_list(&old->anon_vma_chain, &first, &second, (seed >> 1) & 3);
  struct anon_vma *result = reusable_anon_vma(old, &left, &right);
  // Compare identity, never host/BPF numerical addresses.
  return result == (struct anon_vma *)&identities[0] ? 1 : result ? 2 : 0;
}

SEC("syscall") int list_closure_driver(const struct request *request) {
  if (request->function == 0) return merge_fixture(request->seed & 255);
  if (request->function == 1) return reuse_fixture(request->seed & 511);
  return 3;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void) {
  for (unsigned int function = 0; function < 2; ++function)
    for (unsigned int seed = 0; seed < (function ? 512u : 256u); ++seed) {
      struct request request = {function, seed};
      printf("CASE %u %u %d\n", function, seed, list_closure_driver(&request));
    }
  return 0;
}
#endif

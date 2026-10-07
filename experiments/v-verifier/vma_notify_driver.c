// SPDX-License-Identifier: GPL-2.0-only
// Source-layout inputs; algorithms come only from the pinned Linux closure.
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
extern _Bool vma_wants_writenotify(struct vm_area_struct *, pgprot_t);
extern _Bool vma_needs_dirty_tracking(struct vm_area_struct *);
extern const pgprot_t protection_map[16];
struct request { unsigned int function, seed; unsigned long long state[40]; };
static volatile vm_fault_t fixture_fault_result;
static const struct file file_identity;

// A real compiled callback identity, never an integer impersonating a function.
// The source predicates inspect it but do not invoke it. The fixture invokes
// this export separately so its body is present and exercised in both oracles.
static __attribute__((noinline)) vm_fault_t fixture_fault(struct vm_fault *fault) {
  (void)fault;
  return fixture_fault_result;
}

static __attribute__((noinline)) int vma_fixture(unsigned int seed,
    struct request *request, struct file *file) {
  struct vm_area_struct vma = {};
  struct vm_operations_struct operations = {};
  unsigned int ops_profile = (seed >> 8) & 3;
  unsigned long flags = seed & 15;
  if (seed & 16) flags |= 1ul << 27;  // SOFTDIRTY storage bit.
  if (seed & 32) flags |= 1ul << 22;  // HUGETLB storage bit.
  if (seed & 64) flags |= 1ul << 12;  // UFFD_WP storage bit.
  if (seed & 128) flags |= 1ul << 10; // PFNMAP storage bit.
  vma.flags.__vma_flags[0] = flags;
  vma.vm_file = file;
  if (ops_profile) vma.vm_ops = &operations;
  if (ops_profile == 2) operations.page_mkwrite = fixture_fault;
  if (ops_profile == 3) operations.pfn_mkwrite = fixture_fault;
  // The table is the closure's actual source definition, not a fixture copy.
  pgprot_t protection = protection_map[flags & 15];
  if (seed & 1) protection.pgprot ^= 4;
  request->state[7] = fixture_fault(0);
  unsigned int result = request->function ? vma_needs_dirty_tracking(&vma) :
      vma_wants_writenotify(&vma, protection);
  request->state[0] = vma.flags.__vma_flags[0];
  request->state[1] = protection.pgprot;
  request->state[2] = vma.vm_file == file && file != 0;
  request->state[3] = vma.vm_ops == &operations;
  request->state[4] = operations.page_mkwrite == fixture_fault;
  request->state[5] = operations.pfn_mkwrite == fixture_fault;
  request->state[6] = result;
  return result;
}

SEC("syscall") int vma_notify_driver(struct request *request) {
  for (unsigned int word = 0; word < 40; ++word) request->state[word] = 0;
  unsigned int seed = request->seed & 2047;
  // A real owned readonly file, with its source-defined nullable mapping.
  // The inode/superblock/backing-device chain is outside this fixture.
  struct file *file = seed & 1024 ? (struct file *)&file_identity : 0;
  unsigned int result = vma_fixture(seed, request, file);
  request->state[8] = file_identity.f_mapping == 0;
  return result;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void) {
  for (unsigned int function = 0; function < 2; ++function)
    for (unsigned int seed = 0; seed < 2048; ++seed) {
      struct request request = {.function = function, .seed = seed};
      unsigned int result = vma_notify_driver(&request);
      printf("CASE %u %u %u\n", function, seed, result);
      printf("STATE %u %u", function, seed);
      for (unsigned int word = 0; word < 40; ++word)
        printf(" %016llx", request.state[word]);
      putchar('\n');
    }
  return 0;
}
#endif

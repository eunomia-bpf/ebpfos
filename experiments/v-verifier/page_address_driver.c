// SPDX-License-Identifier: GPL-2.0-only
// Source-layout fixtures only; address calculation is the original closure.
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
extern unsigned long page_address_in_vma(struct folio *, struct page *,
                                         struct vm_area_struct *);
struct request { unsigned int function, seed; unsigned long long state[40]; };
static struct anon_vma anonymous_target;
static struct anon_vma other_target;

static __attribute__((noinline)) unsigned int page_fixture(
    unsigned int seed, struct request *request) {
  struct folio folio = {};
  struct vm_area_struct vma = {};
  unsigned int tag = seed & 3;
  folio.mapping = (void *)((char *)&anonymous_target + tag);
  if (seed & 4) vma.anon_vma = seed & 8 ? &other_target : &anonymous_target;
  folio.index = (seed >> 4) & 15;
  vma.vm_pgoff = (seed >> 8) & 3;
  vma.vm_start = 4096;
  vma.vm_end = vma.vm_start + ((seed & 1024) ? 8ul : 1ul) * 4096;
  void *saved_mapping = folio.mapping;
  unsigned long result = page_address_in_vma(&folio, &folio.page, &vma);
  request->state[0] = result;
  request->state[1] = folio.index;
  request->state[2] = vma.vm_pgoff;
  request->state[3] = vma.vm_start;
  request->state[4] = vma.vm_end;
  request->state[5] = folio.mapping == saved_mapping;
  request->state[6] = vma.anon_vma == &anonymous_target ? 1 :
      vma.anon_vma == &other_target ? 2 : vma.anon_vma == 0 ? 0 : 3;
  request->state[7] = anonymous_target.root == &anonymous_target;
  request->state[8] = other_target.root == &other_target;
  request->state[9] = vma.vm_file == 0;
  request->state[10] = tag;
  return result != (unsigned long)-14;
}

SEC("syscall") int page_address_driver(struct request *request) {
  for (unsigned int word = 0; word < 40; ++word) request->state[word] = 0;
  // Actual live test-owned objects and their ordinary root identities.
  anonymous_target.root = &anonymous_target;
  other_target.root = &other_target;
  return page_fixture(request->seed & 2047, request);
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void) {
  for (unsigned int seed = 0; seed < 2048; ++seed) {
    struct request request = {.seed = seed};
    unsigned int result = page_address_driver(&request);
    printf("CASE 0 %u %u\n", seed, result);
    printf("STATE 0 %u", seed);
    for (unsigned int word = 0; word < 40; ++word)
      printf(" %016llx", request.state[word]);
    putchar('\n');
  }
  return 0;
}
#endif

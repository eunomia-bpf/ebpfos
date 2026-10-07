// SPDX-License-Identifier: GPL-2.0-only
// Fixtures only; both readers are linked from the original Linux source IR.
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
extern struct anon_vma *folio_anon_vma(const struct folio *);
extern struct address_space *folio_mapping(const struct folio *);
struct request { unsigned int function, seed; };
// Persistent fixture objects, backed by ordinary BPF data-map storage in the
// eBPF arm and real static objects in the separate native oracle. No source
// reader imports a Linux object; neither reader mutates these targets.
static struct anon_vma anonymous_target;
static struct address_space file_target;

// An aligned base plus tag equals the source's base OR tag. Keep the
// encoded word in its actual source field; no side table decodes it.
static __attribute__((noinline)) unsigned int anon_fixture(unsigned int seed) {
  struct folio folio = {};
  struct anon_vma *target = &anonymous_target;
  unsigned int tag = seed & 3;
  folio.mapping = (void *)((char *)target + tag);
  if (seed & 4)
    folio.mapping = (void *)(unsigned long)tag;
  struct anon_vma *decoded = folio_anon_vma(&folio);
  return decoded == 0 ? 0 : decoded == target ? 1 : 2;
}

static __attribute__((noinline)) unsigned int mapping_fixture(unsigned int seed) {
  struct folio folio = {};
  struct address_space *target = &file_target;
  unsigned int tag = seed & 3;
  folio.mapping = (void *)((char *)target + tag);
  if (seed & 4)
    folio.mapping = (void *)(unsigned long)tag;
  // The configured source's slab predicate tests the high page_type byte.
  switch ((seed >> 3) & 3) {
  case 0: folio.page.page_type = 0; break;
  case 1: folio.page.page_type = 0xffffffffu; break;
  case 2: folio.page.page_type = 0xf5000000u; break;
  default: folio.page.page_type = 0xf5ffffffu; break;
  }
  struct address_space *decoded = folio_mapping(&folio);
  return decoded == 0 ? 0 : decoded == target ? 1 : 2;
}

_Static_assert(_Alignof(struct anon_vma) >= 4, "source anonymous mapping alignment");
_Static_assert(_Alignof(struct address_space) >= 4, "source file mapping alignment");
SEC("syscall") int tagged_closure_driver(const struct request *request) {
  return request->function & 1 ? mapping_fixture(request->seed & 31)
                               : anon_fixture(request->seed & 31);
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void) {
  for (unsigned int function = 0; function < 2; ++function)
    for (unsigned int seed = 0; seed < 32; ++seed) {
      struct request request = {function, seed};
      printf("CASE %u %u %u\n", function, seed,
             (unsigned int)tagged_closure_driver(&request));
    }
  return 0;
}
#endif

// SPDX-License-Identifier: GPL-2.0-only
// Test-only caller for the existing BTF-generated migration, not a runtime.
#include "layout.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
struct request { unsigned int function, seed; unsigned long long state[40]; };
_Static_assert(GM_OLD_SIZE == 64 && GM_NEW_SIZE == 72, "canonical chacha_state fixture");
_Static_assert(GM_ADDED_OFFSET == 64 && GM_ADDED_SIZE == 8, "integer addition");
#ifdef NONZERO_DEFAULT
#define EXPECTED_DEFAULT 0xfedcba9876543210ULL
#else
#define EXPECTED_DEFAULT 0ULL
#endif

static unsigned char original(unsigned int seed, unsigned int byte) {
  return (unsigned char)((seed * 37u + byte * 13u) ^ (seed >> 3));
}

SEC("syscall") int migration_closure_driver(struct request *request) {
  // One allocated region establishes extents and permits both adjacent and
  // overlapping test intervals without inventing out-of-object pointers.
  unsigned long long storage[24];
  unsigned char *bytes = (void *)storage;
  unsigned int seed = request->seed, mode = seed % 12;
  unsigned int from = 16, to = 96;
  unsigned long from_size = GM_OLD_SIZE, to_size = GM_NEW_SIZE;
  int result;
  for (unsigned int i = 0; i < sizeof(storage); ++i)
    bytes[i] = original(seed, i);
  // Constant-offset calls let ordinary LLVM optimization prove the legal
  // private allocation spans. No compiler rule or verifier rule is changed.
  switch (mode) {
  case 1: from_size--; result = gm_migrate_generated(bytes + 16, 63, bytes + 96, 72); break;
  case 2: to_size--; result = gm_migrate_generated(bytes + 16, 64, bytes + 96, 71); break;
  case 3: result = gm_migrate_generated(0, 64, bytes + 96, 72); break;
  case 4: result = gm_migrate_generated(bytes + 16, 64, 0, 72); break;
  case 5: to = 16; result = gm_migrate_generated(bytes + 16, 64, bytes + 16, 72); break;
  case 6: to = 24; result = gm_migrate_generated(bytes + 16, 64, bytes + 24, 72); break;
  case 7: to = 8; result = gm_migrate_generated(bytes + 16, 64, bytes + 8, 72); break;
  case 8: to = 80; result = gm_migrate_generated(bytes + 16, 64, bytes + 80, 72); break;
  case 9: from = 88; to = 16; result = gm_migrate_generated(bytes + 88, 64, bytes + 16, 72); break;
  case 10: to = 81; result = gm_migrate_generated(bytes + 16, 64, bytes + 81, 72); break;
  case 11: from = 89; to = 16; result = gm_migrate_generated(bytes + 89, 64, bytes + 16, 72); break;
  default: result = gm_migrate_generated(bytes + 16, 64, bytes + 96, 72); break;
  }
  // Independent fixture specification: retain the sole 64-byte source field,
  // initialize the addition from the test's declaration, leave guards untouched. Bad input
  // is rejected without any write. This does not prove an arbitrary schema.
  int expected_result = mode >= 1 && mode <= 7 ? -22 : 0;
  unsigned int differences = result != expected_result;
  for (unsigned int i = 0; i < sizeof(storage); ++i) {
    unsigned char expected = original(seed, i);
    if (!expected_result && i >= to && i < to + GM_NEW_SIZE)
      expected = i < to + GM_OLD_SIZE ? original(seed, from + i - to) :
        (unsigned char)(EXPECTED_DEFAULT >> ((i - to - GM_OLD_SIZE) * 8));
    differences += bytes[i] != expected;
  }
  for (unsigned int i = 0; i < 40; ++i) request->state[i] = 0;
  for (unsigned int i = 0; i < 24; ++i) request->state[i] = storage[i];
  request->state[24] = mode;
  request->state[25] = from;
  request->state[26] = to;
  request->state[27] = from_size;
  request->state[28] = to_size;
  request->state[29] = (unsigned int)expected_result;
  request->state[30] = differences;
  return result;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void) {
  for (unsigned int seed = 0; seed < 768; ++seed) {
    struct request request = {.seed = seed};
    printf("CASE 0 %u %u\n", seed, (unsigned int)migration_closure_driver(&request));
    printf("STATE 0 %u", seed);
    for (unsigned int i = 0; i < 40; ++i) printf(" %016llx", request.state[i]);
    putchar('\n');
    if (request.state[30]) return 1;
  }
  return 0;
}
#endif

// SPDX-License-Identifier: GPL-2.0-only
// A migration projection prerequisite, not a component switch/runtime.
#include "layout.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
struct request { unsigned int function, seed; unsigned long long state[40]; };
_Static_assert(GM_OLD_SIZE == 64 && GM_NEW_SIZE == 72, "canonical source layout");
_Static_assert(GM_ADDED_OFFSET == 64 && GM_ADDED_SIZE == 8, "unused addition");
#ifdef NONZERO_DEFAULT
#define EXPECTED_DEFAULT 0xfedcba9876543210ULL
#else
#define EXPECTED_DEFAULT 0ULL
#endif
static unsigned char original(unsigned int seed, unsigned int byte) {
  return (unsigned char)((seed * 37u + byte * 13u) ^ (seed >> 3));
}
static unsigned char current(unsigned int seed, unsigned int byte) {
  return original(seed, 16 + byte) ^ (unsigned char)(0x5au + seed + byte * 3u);
}
// Independent pre-reverse specification: forward retained/default fields,
// then committed changes to the retained bytes and deliberately ignored tail.
static unsigned char before_reverse(unsigned int seed, unsigned int byte) {
  if (byte >= 96 && byte < 160) return current(seed, byte - 96);
  if (byte >= 160 && byte < 168) return (unsigned char)(0xa7u + seed + byte * 7u);
  return original(seed, byte);
}

SEC("syscall") int migration_closure_driver(struct request *request) {
  unsigned long long storage[30];
  unsigned char *bytes = (void *)storage;
  unsigned int seed = request->seed, mode = seed % 12, to = 16;
  unsigned long from_size = 72, to_size = 64;
  for (unsigned int i = 0; i < sizeof(storage); ++i) bytes[i] = original(seed, i);
  int forward = gm_migrate_generated(bytes + 16, 64, bytes + 96, 72);
  // Observe every forward byte before changing retained or added state. The
  // later mutations must not conceal a broken default or a source/guard write.
  unsigned int forward_differences = forward != 0;
  for (unsigned int i = 0; i < sizeof(storage); ++i) {
    unsigned char expected = original(seed, i);
    if (i >= 96 && i < 160) expected = original(seed, 16 + i - 96);
    if (i >= 160 && i < 168)
      expected = (unsigned char)(EXPECTED_DEFAULT >> ((i - 160) * 8));
    forward_differences += bytes[i] != expected;
  }
  // Modify the actual migrated retained state, rather than synthesizing its
  // replacement. This makes loss/duplication of the committed update visible.
  for (unsigned int i = 0; i < 64; ++i)
    bytes[96 + i] ^= (unsigned char)(0x5au + seed + i * 3u);
  for (unsigned int i = 160; i < 168; ++i)
    bytes[i] = (unsigned char)(0xa7u + seed + i * 7u);
  int result;
  switch (mode) {
  case 1: from_size--; result = gm_migrate_reverse_generated(bytes + 96, 71, bytes + 16, 64); break;
  case 2: to_size--; result = gm_migrate_reverse_generated(bytes + 96, 72, bytes + 16, 63); break;
  case 3: result = gm_migrate_reverse_generated(0, 72, bytes + 16, 64); break;
  case 4: result = gm_migrate_reverse_generated(bytes + 96, 72, 0, 64); break;
  case 5: to = 96; result = gm_migrate_reverse_generated(bytes + 96, 72, bytes + 96, 64); break;
  case 6: to = 104; result = gm_migrate_reverse_generated(bytes + 96, 72, bytes + 104, 64); break;
  case 7: to = 88; result = gm_migrate_reverse_generated(bytes + 96, 72, bytes + 88, 64); break;
  case 8: to = 168; result = gm_migrate_reverse_generated(bytes + 96, 72, bytes + 168, 64); break;
  case 9: to = 32; result = gm_migrate_reverse_generated(bytes + 96, 72, bytes + 32, 64); break;
  case 10: to = 169; result = gm_migrate_reverse_generated(bytes + 96, 72, bytes + 169, 64); break;
  case 11: to = 31; result = gm_migrate_reverse_generated(bytes + 96, 72, bytes + 31, 64); break;
  default: result = gm_migrate_reverse_generated(bytes + 96, 72, bytes + 16, 64); break;
  }
  int expected_result = mode >= 1 && mode <= 7 ? -22 : 0;
  unsigned int differences = forward != 0 || result != expected_result;
  for (unsigned int i = 0; i < sizeof(storage); ++i) {
    unsigned char expected = before_reverse(seed, i);
    if (!expected_result && i >= to && i < to + 64) expected = current(seed, i - to);
    differences += bytes[i] != expected;
  }
  for (unsigned int i = 0; i < 40; ++i) request->state[i] = 0;
  for (unsigned int i = 0; i < 30; ++i) request->state[i] = storage[i];
  request->state[30] = mode;
  request->state[31] = 96;
  request->state[32] = to;
  request->state[33] = from_size;
  request->state[34] = to_size;
  request->state[35] = (unsigned int)expected_result;
  request->state[36] = differences;
  request->state[37] = (unsigned int)forward;
  request->state[38] = forward_differences;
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
    if (request.state[36] || request.state[38]) return 1;
  }
  return 0;
}
#endif

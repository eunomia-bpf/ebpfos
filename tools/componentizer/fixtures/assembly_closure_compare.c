// SPDX-License-Identifier: GPL-2.0-only
// Native diagnostics only; compares full original and selected IR executions.
#include <inttypes.h>
#include <stdio.h>
extern void root(uint64_t seed);
extern uint64_t state[2];
int main(void) {
  uint64_t random = UINT64_C(0x8e3ab2197dc40f65);
  for (unsigned i = 0; i < 200000; ++i) {
    random ^= random << 13; random ^= random >> 7; random ^= random << 17;
    state[0] = random ^ UINT64_C(0xcafe0987fdab3201);
    state[1] = random + UINT64_C(0x0defa09b32578021);
    root(random);
    printf("%u %016" PRIx64 " %016" PRIx64 " %016" PRIx64 "\n",
           i, random, state[0], state[1]);
  }
  return 0;
}

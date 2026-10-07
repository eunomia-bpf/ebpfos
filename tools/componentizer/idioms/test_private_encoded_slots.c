// SPDX-License-Identifier: GPL-2.0-only
#include <stdint.h>
#include <stdio.h>
extern unsigned decode(uint64_t seed, uint64_t out[2]);
int main(void) {
  for (unsigned seed = 0; seed < 1024; ++seed) {
    uint64_t state[2] = {9, 9};
    unsigned value = decode(seed, state);
    if (value != ((seed & 1) ? 1 : 2) || state[0] != 1 || state[1] != 1)
      return 1;
    printf("CASE %u %u %llu %llu\n", seed, value,
           (unsigned long long)state[0], (unsigned long long)state[1]);
  }
}

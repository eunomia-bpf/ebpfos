/* SPDX-License-Identifier: GPL-2.0-only */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
uint64_t native_stack(uint64_t *, uint64_t), native_mfence(uint64_t *, uint64_t);
uint64_t lift_stack(uint64_t *, uint64_t), lift_mfence(uint64_t *, uint64_t);
uint64_t (*const native[])(uint64_t *, uint64_t) = {native_stack, native_mfence};
uint64_t (*const lowered[])(uint64_t *, uint64_t) = {lift_stack, lift_mfence};
int main(void)
{
  uint64_t random = 0xfde7482393aaff12ULL;
  for (unsigned f = 0; f < 2; ++f)
    for (unsigned i = 0; i < 100000; ++i) {
      random ^= random << 13; random ^= random >> 7; random ^= random << 17;
      uint64_t a[4] = {i < 8 ? (UINT64_MAX >> i) : random, ~random,
                       0x129876453afe0055ULL, 0};
      uint64_t b[4]; memcpy(b, a, sizeof(a));
      uint64_t value = i < 8 ? (UINT64_C(1) << (i * 8)) : ~random;
      uint64_t n = native[f](a, value), l = lowered[f](b, value);
      if (n != l || memcmp(a, b, sizeof(a))) return 1;
    }
  puts("200000 host paired states, zero differences; no ordering proof claimed");
  return 0;
}

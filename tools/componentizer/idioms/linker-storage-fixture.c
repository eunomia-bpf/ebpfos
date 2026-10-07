/* SPDX-License-Identifier: GPL-2.0-only */
/* Compiler fixture; not a Linux stack or RCU implementation. */
typedef unsigned long long u64;
extern volatile unsigned char fixture_begin[16] __attribute__((aligned(8)));
extern volatile unsigned char fixture_mid[8];
extern volatile unsigned char fixture_end[0];

__attribute__((noinline)) void region_reset(u64 seed)
{
#pragma clang loop unroll(full)
  for (unsigned int i = 0; i < 16; ++i)
    fixture_begin[i] = (seed >> ((i & 7) * 8)) ^ (i * 17);
}
__attribute__((noinline)) void region_put(unsigned int index, unsigned int value)
{
  fixture_mid[index & 7] = value;
}
__attribute__((noinline)) unsigned int region_get(unsigned int index)
{
  return fixture_begin[index & 15];
}
__attribute__((noinline)) unsigned int region_mid_get(unsigned int index)
{
  return fixture_mid[index & 7];
}
__attribute__((noinline)) u64 region_span(void)
{
  return (u64)fixture_end - (u64)fixture_begin;
}

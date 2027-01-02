// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Generic integer compiler control; no Linux closure or source replacement.
typedef unsigned long u64;
typedef unsigned __int128 u128;
__attribute__((noinline))
u64 v_wide_product(u64 delta, u64 multiplier, u64 addend, u64 shift)
{
  return ((u128)delta * (unsigned)multiplier + addend) >> (shift & 127);
}
__attribute__((noinline))
u64 v_wide_high(u64 al, u64 ah, u64 bl, u64 bh)
{
  u128 a = ((u128)ah << 64) | al, b = ((u128)bh << 64) | bl;
  return (a * b) >> 64;
}
__attribute__((noinline,optnone,section("syscall")))
int __v_scalar_driver(u64 *input)
{
  u64 timed = v_wide_product(input[0], input[1], input[2], input[4]);
  u64 high = v_wide_high(input[0], input[1], input[2], input[3]);
  input[3] = input[0] * input[2];
  input[4] = high;
  input[5] = timed;
  return 0;
}

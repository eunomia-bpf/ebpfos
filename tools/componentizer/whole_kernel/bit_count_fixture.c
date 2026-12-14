// SPDX-License-Identifier: GPL-2.0-only
#include "bit_count_fixture.h"
#ifdef BIT_COUNT_MIN_SIZE
#define SIGNED_SIZE __attribute__((minsize))
#else
#define SIGNED_SIZE
#endif
static volatile struct count_state { unsigned long bias; } count_state;
__attribute__((noinline)) unsigned int clz32_zero(unsigned int x)
{ return x?__builtin_clz(x):32; }
__attribute__((noinline)) unsigned int ctz32_zero(unsigned int x)
{ return x?__builtin_ctz(x):32; }
__attribute__((noinline)) unsigned int clz64_zero(unsigned long x)
{ return x?__builtin_clzl(x):64; }
__attribute__((noinline)) unsigned int ctz64_zero(unsigned long x)
{ return x?__builtin_ctzl(x):64; }
__attribute__((noinline)) unsigned int clz32_nonzero(unsigned int x)
{ return __builtin_clz(x); }
__attribute__((noinline)) unsigned int ctz32_nonzero(unsigned int x)
{ return __builtin_ctz(x); }
__attribute__((noinline)) unsigned int clz64_nonzero(unsigned long x)
{ return __builtin_clzl(x); }
__attribute__((noinline)) unsigned int ctz64_nonzero(unsigned long x)
{ return __builtin_ctzl(x); }
__attribute__((noinline)) unsigned int pop32(unsigned int x)
{ return __builtin_popcount(x); }
__attribute__((noinline)) unsigned int pop64(unsigned long x)
{ return __builtin_popcountl(x) + count_state.bias; }
__attribute__((noinline)) unsigned int div32_5(unsigned int x)
{ return x/5; }
__attribute__((noinline)) unsigned int div32_7(unsigned int x)
{ return x/7; }
static inline unsigned int quotient_sum(unsigned int x, unsigned int divisor)
{
 unsigned int sum = 0;
 while (x >= divisor) {
  x /= divisor;
  sum += x;
 }
 return sum;
}
__attribute__((noinline)) unsigned int div32_chain7(unsigned int x)
{ return quotient_sum(x, 7); }
__attribute__((noinline)) unsigned int div32_chain19(unsigned int x)
{ return quotient_sum(x, 19); }
/* A conditional decrement needs the nonzero bound on every back edge. */
__attribute__((noinline)) unsigned long shrink64(unsigned long x)
{
 unsigned long sum = 0;
 while (x) {
  sum += x;
  x = (x - (sum & 1)) >> 1;
 }
 return sum;
}
__attribute__((noinline)) unsigned int shrink32(unsigned int x)
{
 unsigned int sum = 0;
 while (x) {
  sum += x;
  x = (x - (sum & 1)) >> 2;
 }
 return sum;
}
__attribute__((noinline)) unsigned int div32_high(unsigned int x)
{ return x/0x80000001U; }
__attribute__((noinline)) SIGNED_SIZE unsigned int sdiv32_5(unsigned int x)
{ return (int)x/5; }
__attribute__((noinline)) SIGNED_SIZE unsigned int sdiv32_neg7(unsigned int x)
{ return (int)x/-7; }
__attribute__((noinline)) unsigned int rem32_5(unsigned int x)
{ return x%5; }
__attribute__((noinline)) SIGNED_SIZE unsigned int srem32_5(unsigned int x)
{ return (int)x%5; }
__attribute__((noinline)) unsigned long mask32_immediate(unsigned int x)
{ if (!(x&0x20000U)) return count_state.bias+13; return x; }
__attribute__((noinline)) unsigned long mask32_register(unsigned int x, unsigned int mask)
{ if (!(x&mask)) return count_state.bias+17; return x; }
__attribute__((noinline)) unsigned long mask64_immediate(unsigned long x)
{ if (!(x&0xffffffff80000005UL)) return count_state.bias+19; return x; }
__attribute__((noinline)) unsigned long mask64_register(unsigned long x, unsigned long mask)
{ if (!(x&mask)) return count_state.bias+23; return x; }

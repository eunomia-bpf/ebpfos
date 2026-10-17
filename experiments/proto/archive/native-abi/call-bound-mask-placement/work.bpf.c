#include "shared.h"
volatile struct Data data = {.seed = 1};
#if GLOBAL
#define LINKAGE
#else
#define LINKAGE static
#endif
#if INSIDE
LINKAGE __attribute__((noinline)) unsigned long recurrence(unsigned long n, unsigned long x, unsigned long mask) {
  n &= mask;
#else
LINKAGE __attribute__((noinline)) unsigned long recurrence(unsigned long n, unsigned long x) {
#endif
  n &= 63; // Explicit toy operation, including for large raw counts.
#pragma clang loop unroll(disable)
  for (unsigned long i = 0; i < n; ++i) x = x * 1664525UL + 1013904223UL;
  return x;
}
#if SHAPE == 0
#define MASK(a, d) a##UL
#else
#define MASK(a, d) d##UL
#endif
__attribute__((section("raw_tp/sys_enter"))) int entry(void *ctx) {
  if (((unsigned long *)ctx)[1] != 39) return 0;
  unsigned long n = data.count, x = data.seed;
  unsigned long selector = data.selector & (PATHS - 1);
  unsigned long adjusted, tag, mask;
#define ONE(i, a, d) case i: adjusted = x ^ MIX(i); tag = TAG(i); mask = MASK(a, d); break;
  switch (selector) { BOUND_CASES(ONE) default: return 0; }
#undef ONE
#if INSIDE
  data.result = recurrence(n, adjusted, mask) + tag;
#else
  data.result = recurrence(n & mask, adjusted) + tag;
#endif
  return 0;
}
char _license[] __attribute__((section("license"))) = "GPL";

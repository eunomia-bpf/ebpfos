#include "shared.h"
volatile struct Data data = {.seed = 1};
#if GLOBAL
#define LINKAGE
#else
#define LINKAGE static
#endif
LINKAGE __attribute__((noinline)) unsigned long recurrence(unsigned long n, unsigned long x) {
  // Explicit toy semantics, including for large raw counts.
  unsigned long count = n & 127UL;
#if THIRTYTWO
#define GROUP_SHIFT 5
#else
#define GROUP_SHIFT 4
#endif
#pragma clang loop unroll(disable)
  for (unsigned remaining = (unsigned)(count >> GROUP_SHIFT); remaining != 0; --remaining) {
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
#if THIRTYTWO
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
#endif
  }
#if THIRTYTWO
  if (count & 16) {
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
  }
#endif
  if (count & 8) {
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
  }
  if (count & 4) {
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
  }
  if (count & 2) {
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
  }
  if (count & 1) {
    x = x * 1664525UL + 1013904223UL;
    data.observed = x;
  }
#undef GROUP_SHIFT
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
  mask |= 64UL;
  data.result = recurrence(n & mask, adjusted) + tag;
  return 0;
}
char _license[] __attribute__((section("license"))) = "GPL";

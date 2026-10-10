#include "shared.h"
volatile struct Data data = {.seed = 1};
#if GLOBAL
#define LINKAGE
#else
#define LINKAGE static
#endif
#if HINT == 0
#define NONZERO(v) ((v) != 0)
#elif HINT == 1
#define NONZERO(v) __builtin_expect((v) != 0, 1)
#else
#define NONZERO(v) __builtin_expect((v) != 0, 0)
#endif
LINKAGE __attribute__((noinline)) unsigned long recurrence(unsigned long n, unsigned long x) {
  // Explicit toy semantics, including for large raw counts.
  unsigned long count = n & 63UL;
#pragma clang loop unroll(disable)
  for (unsigned long remaining = count; NONZERO(remaining); --remaining)
    x = x * 1664525UL + 1013904223UL;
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
  data.result = recurrence(n & mask, adjusted) + tag;
  return 0;
}
char _license[] __attribute__((section("license"))) = "GPL";

#include "shared.h"
#include "cases.h"
volatile struct Data data = {.seed = 1};
#if GLOBAL
#define LINKAGE
#else
#define LINKAGE static
#endif
LINKAGE __attribute__((noinline)) unsigned long recurrence(unsigned long n, unsigned long x) {
  n &= 63; // Explicit toy semantics, including for large raw counts.
#pragma clang loop unroll(disable)
  for (unsigned long i = 0; i < n; ++i) x = x * 1664525UL + 1013904223UL;
  return x;
}
__attribute__((section("raw_tp/sys_enter"))) int entry(void *ctx) {
  if (((unsigned long *)ctx)[1] != 39) return 0;
  unsigned long n = data.count, x = data.seed;
  unsigned long selector = data.selector & (PATHS - 1);
  unsigned long result;
#if COMMON
  unsigned long adjusted, tag;
#define ONE(i) case i: adjusted = x ^ MIX(i); tag = TAG(i); break;
  switch (selector) { CASES(ONE) default: return 0; }
#undef ONE
  result = recurrence(n, adjusted) + tag;
#else
#define ONE(i) case i: result = recurrence(n, x ^ MIX(i)) + TAG(i); break;
  switch (selector) { CASES(ONE) default: return 0; }
#undef ONE
#endif
  data.result = result;
  return 0;
}
char _license[] __attribute__((section("license"))) = "GPL";

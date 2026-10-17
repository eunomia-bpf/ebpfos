#include "shared.h"
volatile struct Data data = {.seed = 1};
#if MODE == 1 || MODE == 3
#define LINKAGE static
#else
#define LINKAGE
#endif
LINKAGE __attribute__((noinline)) unsigned long recurrence(unsigned long n, unsigned long x) {
#if MODE == 4
  // Explicit fixture contract: leave the seed unchanged outside this range.
  if (n > 63) return x;
#elif MODE == 5
  // Explicit fixture operation: apply only the low six bits of n.
  n &= 63;
#endif
#pragma clang loop unroll(disable)
  for (unsigned long i = 0; i < n; ++i) x = x * 1664525UL + 1013904223UL;
  return x;
}
__attribute__((section("raw_tp/sys_enter"))) int entry(void *ctx) {
  if (((unsigned long *)ctx)[1] != 39) return 0;
#if MODE == 2 || MODE == 3
  unsigned long n = 63;
#else
  unsigned long n = data.count & 63;
#endif
  data.result = recurrence(n, data.seed);
  return 0;
}
char _license[] __attribute__((section("license"))) = "GPL";

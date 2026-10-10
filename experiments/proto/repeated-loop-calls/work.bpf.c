#include "shared.h"
volatile struct Data data = {.seed = 1};
#if GLOBAL
#define LINKAGE
#else
#define LINKAGE static
#endif
LINKAGE __attribute__((noinline)) unsigned long recurrence(unsigned long n, unsigned long x) {
  // This mask defines the toy operation, including for large raw input counts.
  n &= 63;
#pragma clang loop unroll(disable)
  for (unsigned long i = 0; i < n; ++i) x = x * 1664525UL + 1013904223UL;
  return x;
}
__attribute__((section("raw_tp/sys_enter"))) int entry(void *ctx) {
  if (((unsigned long *)ctx)[1] != 39) return 0;
  unsigned long sum = 0;
#pragma clang loop unroll(full)
  for (unsigned i = 0; i < CALLS; ++i)
    sum += recurrence(data.count, data.seed + i);
  data.result = sum;
  return 0;
}
char _license[] __attribute__((section("license"))) = "GPL";

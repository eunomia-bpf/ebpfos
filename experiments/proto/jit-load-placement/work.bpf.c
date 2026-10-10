#include "shared.h"
#if OUTLINED
__attribute__((noinline))
#else
static __attribute__((always_inline)) inline
#endif
unsigned long cold_error(unsigned long x) {
  volatile unsigned long scratch[16];
#pragma clang loop unroll(disable)
  for (unsigned i = 0; i < 16; ++i) scratch[i] = x + i * 13;
  unsigned long sum = 0;
#pragma clang loop unroll(disable)
  for (unsigned i = 0; i < 16; ++i) sum = (sum * 33) ^ scratch[i];
  return sum;
}

__attribute__((noinline)) unsigned long hot_work(unsigned long x) {
  if (__builtin_expect((x & 255) == 255, 0)) return cold_error(x);
  return x ^ 1;
}

__attribute__((section("raw_tp/sys_enter"))) int entry(void *ctx) {
  if (((unsigned long *)ctx)[1] != 39) return 0;
  unsigned long sum = 0;
  for (unsigned i = 0; i < 4096; ++i) sum += hot_work(data.inputs[i & 255]);
  data.result = sum;
  return 0;
}

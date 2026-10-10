#include "shared.h"
#define JOIN2(a, b) a##b
#define JOIN(a, b) JOIN2(a, b)
#define NAME(x) JOIN(PREFIX, x)
#define DECLARE(p) unsigned long NAME(JOIN(rec,p))(unsigned long n, unsigned long x);
CALLER_CASES(DECLARE)
#undef DECLARE
int ENTRY(void *ctx) {
  if (((unsigned long *)ctx)[1] != 39) return 0;
  unsigned long sum = 0;
#pragma clang loop unroll(disable)
  for (unsigned i = 0; i < ITERATIONS; ++i) {
    unsigned index = i & (INPUTS - 1);
    unsigned long n = data.inputs[index].count, x = data.inputs[index].seed;
    unsigned long selected = data.inputs[index].selector & (CALLERS - 1);
#define ONE(p) case p: sum += NAME(JOIN(rec,p))(n, x); break;
#if HINT
    selected = __builtin_expect_with_probability(selected, 0, 0.890625);
#endif
    switch (selected) { CALLER_CASES(ONE) default: return 0; }
#undef ONE
  }
  data.result = sum;
  return 0;
}

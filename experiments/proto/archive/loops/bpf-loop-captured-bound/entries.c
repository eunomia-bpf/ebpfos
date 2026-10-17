#include "shared.h"
#define JOIN2(a, b) a##b
#define JOIN(a, b) JOIN2(a, b)
#define NAME(x) JOIN(PREFIX, x)
#define DECLARE(p) unsigned long NAME(JOIN(rec,p))(unsigned long n, unsigned long x);
CALLER_CASES(DECLARE)
#undef DECLARE
#ifndef NATIVE
__attribute__((section("raw_tp/sys_enter")))
#endif
int ENTRY(void *ctx) {
  if (((unsigned long *)ctx)[1] != 39) return 0;
  unsigned long sum = 0;
  unsigned records = data.records & (INPUTS - 1);
  if (records == 0) { data.result = 0; return 0; }
#if SHAPE == 2
#define OUTER_BOUND records
#else
#define OUTER_BOUND INPUTS
#endif
#pragma clang loop unroll(disable)
  for (unsigned i = 0; i < OUTER_BOUND; ++i) {
#if SHAPE == 1
    if (i == records) break;
#elif SHAPE == 0
    if (i >= records) break;
#endif
    unsigned index = i & (INPUTS - 1);
    unsigned long n = data.inputs[index].count, x = data.inputs[index].seed;
    unsigned long selected = data.inputs[index].selector & (CALLERS - 1);
#if MODE > 0
#if MODE == 2
    if (__builtin_expect_with_probability(selected == 0, 1, 0.890625)) {
#else
    if (selected == 0) {
#endif
      sum += NAME(rec0)(n, x);
      continue;
    }
#endif
#define ONE(p) case p: sum += NAME(JOIN(rec,p))(n, x); break;
    switch (selected) { CALLER_CASES(ONE) default: return 0; }
#undef ONE
  }
  data.result = sum;
  return 0;
}

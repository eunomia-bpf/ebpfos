#include "shared.h"
#define JOIN2(a, b) a##b
#define JOIN(a, b) JOIN2(a, b)
#define NAME(x) JOIN(PREFIX, x)
static __attribute__((always_inline)) inline unsigned long NAME(advance)(unsigned long x) {
  x = x * 1664525UL + 1013904223UL;
  data.observed = x;
  return x;
}
#if STYLE != 1
static __attribute__((always_inline)) inline
#else
__attribute__((noinline))
#endif
unsigned long NAME(step)(unsigned long x) { return NAME(advance)(x); }
#define TWO(f) x = f(x); x = f(x);
#define FOUR(f) TWO(f) TWO(f)
#define EIGHT(f) FOUR(f) FOUR(f)
#define SIXTEEN(f) EIGHT(f) EIGHT(f)
#if STYLE != 0
__attribute__((noinline)) unsigned long NAME(group16)(unsigned long x) {
  SIXTEEN(NAME(advance))
  return x;
}
#endif
#if STYLE == 1
__attribute__((noinline)) unsigned long NAME(group8)(unsigned long x) {
  EIGHT(NAME(advance))
  return x;
}
__attribute__((noinline)) unsigned long NAME(group4)(unsigned long x) {
  FOUR(NAME(advance))
  return x;
}
__attribute__((noinline)) unsigned long NAME(group2)(unsigned long x) {
  TWO(NAME(advance))
  return x;
}
#endif
__attribute__((noinline)) unsigned long NAME(recurrence)(unsigned long n, unsigned long x) {
  unsigned long count = n & 127UL;
#pragma clang loop unroll(disable)
  for (unsigned remaining = (unsigned)(count >> 4); remaining; --remaining) {
#if STYLE != 0
    x = NAME(group16)(x);
#else
    SIXTEEN(NAME(step))
#endif
  }
#if STYLE == 1
  if (count & 8) x = NAME(group8)(x);
  if (count & 4) x = NAME(group4)(x);
  if (count & 2) x = NAME(group2)(x);
#else
  if (count & 8) { EIGHT(NAME(step)) }
  if (count & 4) { FOUR(NAME(step)) }
  if (count & 2) { TWO(NAME(step)) }
#endif
  if (count & 1) { x = NAME(step)(x); }
  return x;
}
#ifndef NATIVE
__attribute__((section("raw_tp/sys_enter")))
#endif
int NAME(entry)(void *ctx) {
  if (((unsigned long *)ctx)[1] != 39) return 0;
  unsigned long sum = 0;
#pragma clang loop unroll(disable)
  for (unsigned i = 0; i < ITERATIONS; ++i) {
    unsigned index = i & (INPUTS - 1);
    unsigned long n = data.inputs[index].count, x = data.inputs[index].seed;
    unsigned long selected = data.inputs[index].selector & (PATHS - 1);
    unsigned long adjusted, tag, mask;
#define ONE(p, m) case p: adjusted = x ^ MIX(p); tag = TAG(p); mask = m; break;
    switch (selected) { BOUND_CASES(ONE) default: return 0; }
#undef ONE
    sum += NAME(recurrence)(n & mask, adjusted) + tag;
  }
  data.result = sum;
  return 0;
}

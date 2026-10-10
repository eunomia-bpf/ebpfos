#include "shared.h"
#define JOIN2(a, b) a##b
#define JOIN(a, b) JOIN2(a, b)
#define NAME(x) JOIN(PREFIX, x)
static __attribute__((always_inline)) inline unsigned long NAME(advance)(unsigned long x) {
  x = x * 1664525UL + 1013904223UL;
  data.observed = x;
  return x;
}
#define TWO x = NAME(advance)(x); x = NAME(advance)(x);
#define FOUR TWO TWO
#define EIGHT FOUR FOUR
#define SIXTEEN EIGHT EIGHT
#if STYLE != 0
__attribute__((noinline)) unsigned long NAME(body)(unsigned long x) {
#if STYLE == 1
  EIGHT
#else
  SIXTEEN
#endif
  return x;
}
#endif
__attribute__((noinline)) unsigned long NAME(recurrence)(unsigned long n, unsigned long x) {
  unsigned long count = n & 127UL;
#if STYLE == 1
#define SHIFT 3
#else
#define SHIFT 4
#endif
#pragma clang loop unroll(disable)
  for (unsigned remaining = (unsigned)(count >> SHIFT); remaining; --remaining) {
#if STYLE != 0
    x = NAME(body)(x);
#else
    SIXTEEN
#endif
  }
#if STYLE != 1
  if (count & 8) { EIGHT }
#endif
  if (count & 4) { FOUR }
  if (count & 2) { TWO }
  if (count & 1) { x = NAME(advance)(x); }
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

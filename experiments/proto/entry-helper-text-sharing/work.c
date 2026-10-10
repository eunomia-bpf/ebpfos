#include "shared.h"
#define JOIN2(a, b) a##b
#define JOIN(a, b) JOIN2(a, b)
#define NAME(x) JOIN(common_, x)
static __attribute__((always_inline)) inline unsigned long NAME(advance)(unsigned long x) {
  x = x * 1664525UL + 1013904223UL;
  data.observed = x;
  return x;
}
#define TWO(f) x = f(x); x = f(x);
#define FOUR(f) TWO(f) TWO(f)
#define EIGHT(f) FOUR(f) FOUR(f)
#define SIXTEEN(f) EIGHT(f) EIGHT(f)
__attribute__((noinline)) unsigned long NAME(group16)(unsigned long x) {
  SIXTEEN(NAME(advance))
  return x;
}
#define GROUP x = NAME(group16)(x);
#define REC(p) \
__attribute__((noinline)) unsigned long NAME(JOIN(rec, p))(unsigned long n, unsigned long x) { \
  unsigned long count = n & 127UL; \
  x ^= MIX(p); \
  _Pragma("clang loop unroll(disable)") \
  for (unsigned remaining = (unsigned)(count >> 4); remaining; --remaining) { GROUP } \
  if (count & 8) { EIGHT(NAME(advance)) } \
  if (count & 4) { FOUR(NAME(advance)) } \
  if (count & 2) { TWO(NAME(advance)) } \
  if (count & 1) { x = NAME(advance)(x); } \
  return x + TAG(p); \
}
CALLER_CASES(REC)
#undef REC
#ifndef NATIVE
__attribute__((section("raw_tp/sys_enter")))
#endif
int combined_entry(void *ctx) {
  if (((unsigned long *)ctx)[1] != 39) return 0;
  unsigned long sum = 0;
#pragma clang loop unroll(disable)
  for (unsigned i = 0; i < ITERATIONS; ++i) {
    unsigned index = i & (INPUTS - 1);
    unsigned long n = data.inputs[index].count, x = data.inputs[index].seed;
    unsigned long selected = data.inputs[index].selector & (PATHS - 1);
#define ONE(p) case p: sum += NAME(JOIN(rec,p))(n, x); break;
    switch (selected) { CALLER_CASES(ONE) default: return 0; }
#undef ONE
  }
  data.result = sum;
  return 0;
}

#ifndef NATIVE
#define ENTRY_SECTION __attribute__((section("raw_tp/sys_enter")))
#else
#define ENTRY_SECTION
#endif
#define LEAF(p) \
ENTRY_SECTION int JOIN(JOIN(leaf, p), _entry)(void *ctx) { \
  if (((unsigned long *)ctx)[1] != 39) return 0; \
  unsigned long sum = 0; \
  _Pragma("clang loop unroll(disable)") \
  for (unsigned i = 0; i < ITERATIONS; ++i) { \
    unsigned index = i & (INPUTS - 1); \
    if ((data.inputs[index].selector & (PATHS - 1)) != p) continue; \
    unsigned long n = data.inputs[index].count, x = data.inputs[index].seed; \
    sum += NAME(JOIN(rec, p))(n, x); \
  } \
  data.result = sum; \
  return 0; \
}
CALLER_CASES(LEAF)

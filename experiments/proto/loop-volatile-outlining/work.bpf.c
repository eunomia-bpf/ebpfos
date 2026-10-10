#include "shared.h"
volatile struct Data data = {.seed = 1};
#if GLOBAL
#define LINKAGE
#else
#define LINKAGE static
#endif
#if OUTLINED
LINKAGE __attribute__((noinline)) unsigned long step(unsigned long x) {
#else
static __attribute__((always_inline)) inline unsigned long step(unsigned long x) {
#endif
  x = x * 1664525UL + 1013904223UL;
  data.observed = x;
  return x;
}
#define TWO x = step(x); x = step(x);
#define FOUR TWO TWO
#define EIGHT FOUR FOUR
#define SIXTEEN EIGHT EIGHT
LINKAGE __attribute__((noinline)) unsigned long recurrence(unsigned long n, unsigned long x) {
  // Toy semantics: the bound is part of this fixture, not a Linux limit.
  unsigned long count = n & 127UL;
#pragma clang loop unroll(disable)
  for (unsigned remaining = (unsigned)(count >> 4); remaining != 0; --remaining) {
    SIXTEEN
  }
  if (count & 8) { EIGHT }
  if (count & 4) { FOUR }
  if (count & 2) { TWO }
  if (count & 1) { x = step(x); }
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
  mask |= 64UL;
  data.result = recurrence(n & mask, adjusted) + tag;
  return 0;
}
char _license[] __attribute__((section("license"))) = "GPL";

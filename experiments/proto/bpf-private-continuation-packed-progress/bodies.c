#include "shared.h"
#define JOIN2(a, b) a##b
#define JOIN(a, b) JOIN2(a, b)
#define NAME(x) JOIN(PREFIX, x)
static __attribute__((always_inline)) inline unsigned long NAME(advance)(unsigned long x) {
  x = x * 1664525UL + 1013904223UL;
  data.observed = x;
  return x;
}
#define TWO(f) x = f(x); x = f(x);
#define FOUR(f) TWO(f) TWO(f)
#define EIGHT(f) FOUR(f) FOUR(f)
#if STYLE == 1
__attribute__((noinline)) unsigned long NAME(group8)(unsigned long x) {
  EIGHT(NAME(advance))
  return x;
}
#define GROUP x = NAME(group8)(x);
#else
#define GROUP EIGHT(NAME(advance))
#endif
#define REC(p) \
__attribute__((noinline)) unsigned long NAME(JOIN(rec, p))(unsigned long n, unsigned long x) { \
  unsigned long count = n & 127UL; \
  x ^= MIX(p); \
  _Pragma("clang loop unroll(disable)") \
  for (unsigned remaining = (unsigned)(count >> 3); remaining; --remaining) { GROUP } \
  if (count & 4) { FOUR(NAME(advance)) } \
  if (count & 2) { TWO(NAME(advance)) } \
  if (count & 1) { x = NAME(advance)(x); } \
  return x + TAG(p); \
}
CALLER_CASES(REC)
#undef REC

#include "shared.h"
#define JOIN2(a, b) a##b
#define JOIN(a, b) JOIN2(a, b)
#define NAME(x) JOIN(PREFIX, x)
#define DECLARE(p) unsigned long NAME(JOIN(rec,p))(unsigned long n, unsigned long x);
CALLER_CASES(DECLARE)
#undef DECLARE
static __attribute__((always_inline)) inline unsigned long NAME(record)(unsigned index) {
  index &= INPUTS - 1;
  unsigned long n = data.inputs[index].count, x = data.inputs[index].seed;
  unsigned long selected = data.inputs[index].selector & (CALLERS - 1);
  if (selected == 0) return NAME(rec0)(n, x);
#define ONE(p) case p: return NAME(JOIN(rec,p))(n, x);
  switch (selected) { CALLER_CASES(ONE) default: return 0; }
#undef ONE
}
#ifndef NATIVE
__attribute__((section("raw_tp/sys_enter")))
#endif
int ENTRY(void *ctx) {
  if (((unsigned long *)ctx)[1] != 39) return 0;
  unsigned long sum = 0;
  unsigned long records = data.records & (INPUTS - 1);
  if (records > MAX_VISITS) { data.result = 0; return 0; }
  if (records == 0) { data.result = 0; return 0; }
  unsigned index = 0;
  unsigned long left = records;
#if DERIVED_COMMAND
#pragma clang loop unroll(disable)
  for (; left != 0; --left) {
    unsigned long step = records - left;
#else
  unsigned step = 0;
#pragma clang loop unroll(disable)
  for (; left != 0; --left, ++step) {
#endif
    sum += NAME(record)(index);
    unsigned reverse = data.commands[step & (INPUTS - 1)] & 1;
    if (reverse) index = (index - 1) & (INPUTS - 1);
    else index = (index + 1) & (INPUTS - 1);
  }
  data.result = sum;
  return 0;
}

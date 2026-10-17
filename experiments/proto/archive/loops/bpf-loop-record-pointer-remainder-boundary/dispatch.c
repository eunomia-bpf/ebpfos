#include "shared.h"
#define JOIN2(a, b) a##b
#define JOIN(a, b) JOIN2(a, b)
#define NAME(x) JOIN(PREFIX, x)
#ifndef RECORD_NAME
#define RECORD_NAME NAME(record)
#endif
#define DECLARE(p) unsigned long NAME(JOIN(rec,p))(unsigned long n, unsigned long x);
CALLER_CASES(DECLARE)
#undef DECLARE
#if RECORD_POINTER
__attribute__((noinline)) unsigned long RECORD_NAME(const volatile struct Input *record POINTER_CONTRACT) {
  unsigned long n = record->count, x = record->seed;
  unsigned long selected = record->selector & (CALLERS - 1);
#else
__attribute__((noinline)) unsigned long RECORD_NAME(unsigned index) {
  index &= INPUTS - 1;
  unsigned long n = data.inputs[index].count, x = data.inputs[index].seed;
  unsigned long selected = data.inputs[index].selector & (CALLERS - 1);
#endif
  if (selected == 0) return NAME(rec0)(n, x);
#define ONE(p) case p: return NAME(JOIN(rec,p))(n, x);
  switch (selected) { CALLER_CASES(ONE) default: return 0; }
#undef ONE
}

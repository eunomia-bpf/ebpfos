static __attribute__((noinline)) unsigned long static_record(const volatile struct Input *record) {
  unsigned long n = record->count, x = record->seed;
  unsigned long selected = record->selector & (CALLERS - 1);
  if (selected == 0) return NAME(rec0)(n, x);
#define ONE(p) case p: return NAME(JOIN(rec,p))(n, x);
  switch (selected) { CALLER_CASES(ONE) default: return 0; }
#undef ONE
}

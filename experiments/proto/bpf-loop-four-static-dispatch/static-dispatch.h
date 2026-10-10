static __attribute__((noinline)) unsigned long static_record(unsigned index) {
  index &= INPUTS - 1;
  unsigned long n = data.inputs[index].count, x = data.inputs[index].seed;
  unsigned long selected = data.inputs[index].selector & (CALLERS - 1);
  if (selected == 0) return NAME(rec0)(n, x);
#define ONE(p) case p: return NAME(JOIN(rec,p))(n, x);
  switch (selected) { CALLER_CASES(ONE) default: return 0; }
#undef ONE
}

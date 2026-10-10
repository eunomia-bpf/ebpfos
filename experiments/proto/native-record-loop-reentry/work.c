#include "shared.h"
volatile struct Data data;
#define DECLARE(p) unsigned long rec##p(unsigned long, unsigned long);
CALLER_CASES(DECLARE)
#undef DECLARE
static __attribute__((noinline)) unsigned long record(const volatile struct Input *input) {
  unsigned long n = input->count, x = input->seed, selected = input->selector & 7;
  if (selected == 0) return rec0(n, x);
#define ONE(p) case p: return rec##p(n, x);
  switch (selected) { CALLER_CASES(ONE) default: return 0; }
#undef ONE
}
static __attribute__((always_inline)) inline unsigned visit(unsigned index, unsigned cursor, unsigned long *sum) {
  *sum += record(&data.inputs[index & 255]);
  return (index + ((data.commands[cursor] & 1) ? -1U : 1U)) & 255;
}
void run_full(void) {
  data.observed = ~0UL;
  unsigned long sum = 0;
  unsigned index = 0, end = data.records & 255;
#pragma clang loop unroll(disable)
  for (unsigned cursor = 0; cursor < end; ++cursor) index = visit(index, cursor, &sum);
  data.result = sum;
}
#define DEFINE_STEP(Q) \
__attribute__((noinline)) void step##Q(struct Continuation *state) { \
  unsigned cursor = state->cursor, index = state->index, end = state->end; \
  unsigned long sum = state->sum; \
  unsigned stop = end - cursor < Q ? end : cursor + Q; \
  _Pragma("clang loop unroll(disable)") \
  for (; cursor < stop; ++cursor) index = visit(index, cursor, &sum); \
  state->cursor = cursor; state->index = index; state->sum = sum; \
} \
void run_step##Q(void) { \
  data.observed = ~0UL; \
  struct Continuation state = {0, 0, 0, data.records & 255}; \
  while (state.cursor < state.end) step##Q(&state); \
  data.result = state.sum; \
}
DEFINE_STEP(1)
DEFINE_STEP(4)
DEFINE_STEP(16)
DEFINE_STEP(40)

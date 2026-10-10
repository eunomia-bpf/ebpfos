#include "shared.h"
#define JOIN2(a,b) a##b
#define JOIN(a,b) JOIN2(a,b)
#define NAME(x) JOIN(PREFIX,x)
#define DECLARE(p) unsigned long NAME(JOIN(rec,p))(unsigned long, unsigned long);
CALLER_CASES(DECLARE)
#undef DECLARE
static __attribute__((noinline)) unsigned long RECORD_NAME(const volatile struct Input *record) {
  unsigned long n = record->count, x = record->seed, selected = record->selector & 7;
  if (selected == 0) return NAME(rec0)(n,x);
#define ONE(p) case p: return NAME(JOIN(rec,p))(n,x);
  switch(selected) { CALLER_CASES(ONE) default:return 0; }
#undef ONE
}
static __attribute__((noinline)) unsigned STEP_NAME(
#if POINTER_LAST
    unsigned long sum, unsigned end, unsigned cursor, unsigned index, volatile struct Continuation *state
#else
    volatile struct Continuation *state, unsigned end, unsigned cursor, unsigned index, unsigned long sum
#endif
) {

#pragma clang loop unroll(disable)
  for(unsigned remaining=QUANTUM; remaining && cursor<end; --remaining) {
    sum+=RECORD_NAME(&data.inputs[index & 255]);
    index=(index+((data.commands[cursor]&1)?-1U:1U))&255;
    ++cursor;
  }
  state->cursor=cursor;state->index=index;state->sum=sum;
  data.result=sum;
  return cursor;
}
#ifndef NATIVE
__attribute__((section("raw_tp/sys_enter")))
#endif
int ENTRY(void *ctx) {
  if (((unsigned long *)ctx)[1] != 39) return 0;
  unsigned end = (unsigned)data.records & 255;
  volatile struct Continuation state = {0, 0, 0, end};
  unsigned cursor = 0;
#pragma clang loop unroll(disable)
  for (unsigned remaining = STEPS; remaining; --remaining) {
    unsigned index = state.index;
    unsigned long sum = state.sum;
#if POINTER_LAST
    cursor = STEP_NAME(sum, end, cursor, index, &state);
#else
    cursor = STEP_NAME(&state, end, cursor, index, sum);
#endif
    if (cursor >= end) break;
  }
  data.state.sum = state.sum;
  data.state.cursor = state.cursor;
  data.state.index = state.index;
  data.state.end = state.end;
  return 0;
}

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
#if RETURN_DONE
#define STEP_RESULT unsigned
#else
#define STEP_RESULT void
#endif
static __attribute__((noinline)) STEP_RESULT STEP_NAME(volatile struct Continuation *state) {
  unsigned cursor=state->cursor, index=state->index, end=state->end;
  unsigned long sum=state->sum;

#pragma clang loop unroll(disable)
  for(unsigned remaining=QUANTUM; remaining && cursor<end; --remaining) {
    sum+=RECORD_NAME(&data.inputs[index & 255]);
    index=(index+((data.commands[cursor]&1)?-1U:1U))&255;
    ++cursor;
  }
  state->cursor=cursor;state->index=index;state->sum=sum;
  data.result=sum;
#if RETURN_DONE
  return cursor >= end;
#endif
}
#ifndef NATIVE
__attribute__((section("raw_tp/sys_enter")))
#endif
int ENTRY(void *ctx) {
  if (((unsigned long *)ctx)[1] != 39) return 0;
  volatile struct Continuation state = {0, 0, 0, (unsigned)data.records & 255};
#pragma clang loop unroll(disable)
  for (unsigned remaining = STEPS; remaining; --remaining) {
#if RETURN_DONE
    if (STEP_NAME(&state)) break;
#else
    STEP_NAME(&state);
    if (state.cursor >= state.end) break;
#endif
  }
  data.state.sum = state.sum;
  data.state.cursor = state.cursor;
  data.state.index = state.index;
  data.state.end = state.end;
  return 0;
}

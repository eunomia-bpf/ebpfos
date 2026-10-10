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
#if PACK_INDEX
#define STEP_RESULT unsigned long
#else
#define STEP_RESULT unsigned
#endif
static __attribute__((noinline)) STEP_RESULT STEP_NAME(volatile struct Continuation *state, unsigned end, unsigned cursor
#if PACK_INDEX
    , unsigned index
#endif
) {
#if !PACK_INDEX
  unsigned index=state->index;
#endif
  unsigned long sum=state->sum;

#pragma clang loop unroll(disable)
  for(unsigned remaining=QUANTUM; remaining && cursor<end; --remaining) {
    sum+=RECORD_NAME(&data.inputs[index & 255]);
    index=(index+((data.commands[cursor]&1)?-1U:1U))&255;
    ++cursor;
  }
  state->cursor=cursor;state->index=index;state->sum=sum;
  data.result=sum;
#if PACK_INDEX
  return ((unsigned long)index << 32) | cursor;
#else
  return cursor;
#endif
}
#ifndef NATIVE
__attribute__((section("raw_tp/sys_enter")))
#endif
int ENTRY(void *ctx) {
  if (((unsigned long *)ctx)[1] != 39) return 0;
  unsigned end = (unsigned)data.records & 255;
  volatile struct Continuation state = {0, 0, 0, end};
  unsigned cursor = 0;
#if PACK_INDEX
  unsigned index = 0;
#endif
#pragma clang loop unroll(disable)
  for (unsigned remaining = STEPS; remaining; --remaining) {
#if PACK_INDEX
    unsigned long progress = STEP_NAME(&state, end, cursor, index);
    cursor = (unsigned)progress;
    index = (unsigned)(progress >> 32);
#else
    cursor = STEP_NAME(&state, end, cursor);
#endif
    if (cursor >= end) break;
  }
  data.state.sum = state.sum;
  data.state.cursor = state.cursor;
  data.state.index = state.index;
  data.state.end = state.end;
  return 0;
}

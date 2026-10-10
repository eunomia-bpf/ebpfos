#include "shared.h"
#if COMMAND_POINTER
typedef volatile unsigned char *command_position;
#define FIRST_COMMAND (&data.commands[0])
#define COMMAND_BYTE(position) (*(position))
#else
typedef long command_position;
#define FIRST_COMMAND 0
#define COMMAND_BYTE(position) (data.commands[(position)])
#endif
#define JOIN2(a, b) a##b
#define JOIN(a, b) JOIN2(a, b)
#define NAME(x) JOIN(PREFIX, x)
#define DECLARE(p) unsigned long NAME(JOIN(rec,p))(unsigned long n, unsigned long x);
CALLER_CASES(DECLARE)
#undef DECLARE
#if OUTLINE_RECORD
unsigned long NAME(record)(unsigned index);
#else
static __attribute__((always_inline)) inline unsigned long NAME(record)(unsigned index) {
  index &= INPUTS - 1;
  unsigned long n = data.inputs[index].count, x = data.inputs[index].seed;
  unsigned long selected = data.inputs[index].selector & (CALLERS - 1);
  if (selected == 0) return NAME(rec0)(n, x);
#define ONE(p) case p: return NAME(JOIN(rec,p))(n, x);
  switch (selected) { CALLER_CASES(ONE) default: return 0; }
#undef ONE
}
#endif
static __attribute__((always_inline)) inline unsigned NAME(visit)(unsigned index, command_position command, unsigned long *sum) {
  *sum += NAME(record)(index);
  unsigned reverse = COMMAND_BYTE(command) & 1;
  if (reverse) return (index - 1) & (INPUTS - 1);
  return (index + 1) & (INPUTS - 1);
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
  command_position command = FIRST_COMMAND;
  unsigned long remainder = records % 4;
#if !REMAINDER_LAST
  if (remainder != 0) {
    index = NAME(visit)(index, command, &sum);
    ++command;
    if (remainder >= 2) {
      index = NAME(visit)(index, command, &sum);
      ++command;
      if (remainder == 3) {
        index = NAME(visit)(index, command, &sum);
        ++command;
      }
    }
  }
#endif
  unsigned long groups = records / 4;
#pragma clang loop unroll(disable)
  for (; groups != 0; --groups) {
    index = NAME(visit)(index, command, &sum);
    ++command;
    index = NAME(visit)(index, command, &sum);
    ++command;
#if VISIT_GROUP == 4
    index = NAME(visit)(index, command, &sum);
    ++command;
    index = NAME(visit)(index, command, &sum);
    ++command;
#endif
  }
#if REMAINDER_LAST
  if (remainder != 0) {
    index = NAME(visit)(index, command, &sum);
    ++command;
    if (remainder >= 2) {
      index = NAME(visit)(index, command, &sum);
      ++command;
      if (remainder == 3) {
        index = NAME(visit)(index, command, &sum);
        ++command;
      }
    }
  }
#endif
  data.result = sum;
  return 0;
}

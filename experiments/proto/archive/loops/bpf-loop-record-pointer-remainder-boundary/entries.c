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
#ifndef RECORD_NAME
#define RECORD_NAME NAME(record)
#endif
#define DECLARE(p) unsigned long NAME(JOIN(rec,p))(unsigned long n, unsigned long x);
CALLER_CASES(DECLARE)
#undef DECLARE
#if RECORD_POINTER
unsigned long RECORD_NAME(const volatile struct Input *record POINTER_CONTRACT);
#define RECORD_ARGUMENT(index) (&data.inputs[(index) & (INPUTS - 1)])
#else
unsigned long RECORD_NAME(unsigned index);
#define RECORD_ARGUMENT(index) (index)
#endif
#define RECORD RECORD_NAME
static __attribute__((always_inline)) inline unsigned NAME(visit)(unsigned index, command_position command, unsigned long *sum) {
  *sum += RECORD(RECORD_ARGUMENT(index));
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

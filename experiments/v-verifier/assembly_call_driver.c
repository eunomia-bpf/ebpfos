/* SPDX-License-Identifier: GPL-2.0-only */
/* Compiler test only; these functions are not Linux RCU replacements. */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
typedef unsigned long long u64;
struct request { unsigned int function, seed; u64 state[40]; };
#ifndef ASM_DIRECTION_CALLER
extern u64 saved_call(u64);
#else
/* The source supplies the native C entry contract; the compiler must follow
 * the actual caller instructions before using it for the assembly callee. */
__attribute__((noinline)) u64 df_call(u64 value)
{
  u64 result;
  asm volatile("call saved_call" : "=a"(result) : "D"(value) :
      "rcx", "rdx", "rsi", "r8", "r9", "r10", "r11", "memory", "cc");
  return result;
}
#define saved_call df_call
#endif
extern void saved_stack_call(void);
extern void call_reset(u64);
extern volatile u64 call_count;

SEC("syscall") int assembly_call_driver(struct request *request)
{
  unsigned int seed = request->seed & 1023;
  u64 value = (0x9e3779b97f4a7c15ULL * seed) ^ 0xfedcba9876543210ULL;
  call_reset(value);
#pragma clang loop unroll(full)
  for (unsigned int i = 0; i < 40; ++i) request->state[i] = 0;
  request->state[0] = call_count;
  if (request->function & 1) saved_stack_call();
  request->state[1] = saved_call(value);
  request->state[2] = call_count;
  saved_stack_call();
  request->state[3] = call_count;
  request->state[4] = saved_call(~value);
  request->state[5] = call_count;
  return seed;
}
#ifndef NATIVE_ORACLE
char assembly_call_license[] SEC("license") = "GPL";
#else
int main(void)
{
  for (unsigned int function = 0; function < 2; ++function)
    for (unsigned int seed = 0; seed < 1024; ++seed) {
      struct request request = {.function = function, .seed = seed};
      printf("CASE %u %u %d\n", function, seed, assembly_call_driver(&request));
      printf("STATE %u %u", function, seed);
      for (unsigned int word = 0; word < 40; ++word)
        printf(" %016llx", request.state[word]);
      putchar('\n');
    }
  return 0;
}
#endif

/* SPDX-License-Identifier: GPL-2.0-only */
/* Compiler fixture only. Construct bytes through the fixture's own exports. */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
typedef unsigned long long u64;
struct request { unsigned int function, seed; u64 state[40]; };
extern void region_reset(u64);
extern void region_put(unsigned int, unsigned int);
extern unsigned int region_get(unsigned int);
extern unsigned int region_mid_get(unsigned int);
extern u64 region_span(void);

SEC("syscall") int linker_storage_driver(struct request *request)
{
  unsigned int seed = request->seed & 1023;
  u64 value = 0x9e3779b97f4a7c15ULL * seed ^ 0xfedcba9876543210ULL;
  region_reset(value);
#pragma clang loop unroll(full)
  for (unsigned int i = 0; i < 40; ++i) request->state[i] = 0;
  request->state[0] = region_span();
#pragma clang loop unroll(full)
  for (unsigned int i = 0; i < 16; ++i)
    request->state[1 + (i >> 3)] |= (u64)region_get(i) << ((i & 7) * 8);
  unsigned int index = (seed ^ (request->function * 3)) & 7;
  region_put(index, seed);
  request->state[3] = region_get(index + 8);
  request->state[4] = region_mid_get(index);
#pragma clang loop unroll(full)
  for (unsigned int i = 0; i < 16; ++i)
    request->state[5 + (i >> 3)] |= (u64)region_get(i) << ((i & 7) * 8);
  return seed;
}
#ifndef NATIVE_ORACLE
char linker_storage_license[] SEC("license") = "GPL";
#else
int main(void)
{
  for (unsigned int function = 0; function < 2; ++function)
    for (unsigned int seed = 0; seed < 1024; ++seed) {
      struct request request = {.function = function, .seed = seed};
      printf("CASE %u %u %d\n", function, seed, linker_storage_driver(&request));
      printf("STATE %u %u", function, seed);
      for (unsigned int word = 0; word < 40; ++word)
        printf(" %016llx", request.state[word]);
      putchar('\n');
    }
  return 0;
}
#endif

// SPDX-License-Identifier: GPL-2.0-only
// Own eight whole source-layout CPU instances; selection is original source.
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
extern unsigned long arch_scale_cpu_capacity(int);
extern struct arch_hybrid_cpu_scale *arch_cpu_scale;
extern unsigned long __per_cpu_offset[8];
extern struct static_key_false arch_hybrid_cap_scale_key;
static struct arch_hybrid_cpu_scale capacity[8];
struct request { unsigned int function, seed; unsigned long long state[40]; };

SEC("syscall") int percpu_capacity_driver(struct request *request) {
  unsigned int seed = request->seed & 2047;
  for (unsigned int i = 0; i < 8; ++i) {
    capacity[i].capacity = ((unsigned long)(seed >> 4) << 32) | (i * 123 + 17);
    capacity[i].freq_ratio = ((unsigned long)(seed >> 4) << 40) | (i * 157 + 29);
    __per_cpu_offset[i] = i * sizeof(capacity[0]);
  }
  arch_hybrid_cap_scale_key.key.enabled.counter = seed & 8 ? 1 : 0;
  arch_cpu_scale = capacity;
  unsigned long result = arch_scale_cpu_capacity(seed & 7);
  for (unsigned int word = 0; word < 40; ++word) request->state[word] = 0;
  request->state[0] = result;
  request->state[1] = seed & 7;
  request->state[2] = arch_hybrid_cap_scale_key.key.enabled.counter;
  request->state[3] = arch_cpu_scale == capacity;
  for (unsigned int i = 0; i < 8; ++i) {
    request->state[4 + i] = capacity[i].capacity;
    request->state[12 + i] = capacity[i].freq_ratio;
    request->state[20 + i] = __per_cpu_offset[i];
  }
  return result == 1024;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void) {
  for (unsigned int seed = 0; seed < 2048; ++seed) {
    struct request request = {.seed = seed};
    unsigned int result = percpu_capacity_driver(&request);
    printf("CASE 0 %u %u\n", seed, result);
    printf("STATE 0 %u", seed);
    for (unsigned int word = 0; word < 40; ++word)
      printf(" %016llx", request.state[word]);
    putchar('\n');
  }
  return 0;
}
#endif

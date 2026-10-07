// SPDX-License-Identifier: GPL-2.0-only
// Initialize storage, then produce the selected instance through source exports.
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
extern void arch_set_cpu_capacity(int, unsigned long, unsigned long,
                                  unsigned long, unsigned long);
extern unsigned long arch_scale_cpu_capacity(int);
extern struct arch_hybrid_cpu_scale *arch_cpu_scale;
extern unsigned long __per_cpu_offset[8];
extern struct static_key_false arch_hybrid_cap_scale_key;
static struct arch_hybrid_cpu_scale instances[8];
struct request { unsigned int function, seed; unsigned long long state[40]; };

SEC("syscall") int percpu_update_driver(struct request *request) {
  unsigned int seed = (request->seed & 1023) | ((request->function & 1) << 10);
  for (unsigned int i = 0; i < 8; ++i) {
    instances[i].capacity = ((unsigned long)(seed >> 4) << 32) | (i * 123 + 17);
    instances[i].freq_ratio = ((unsigned long)(seed >> 4) << 40) | (i * 157 + 29);
    __per_cpu_offset[i] = i * sizeof(instances[0]);
  }
  arch_cpu_scale = instances;
  arch_hybrid_cap_scale_key.key.enabled.counter = seed & 8 ? 1 : 0;
  unsigned long capacity = ((unsigned long)(seed >> 4) << 34) | (seed * 37 + 1);
  unsigned long capacity_ref = (1UL << 40) | ((seed >> 4) + 1);
  unsigned long frequency = ((unsigned long)(seed >> 4) << 33) | (seed * 53 + 3);
  unsigned long frequency_ref = (1UL << 42) | ((seed >> 5) + 1);
  arch_set_cpu_capacity(seed & 7, capacity, capacity_ref, frequency, frequency_ref);
  unsigned long result = arch_scale_cpu_capacity(seed & 7);
  for (unsigned int i = 0; i < 40; ++i) request->state[i] = 0;
  request->state[0] = result;
  request->state[1] = seed & 7;
  request->state[2] = arch_hybrid_cap_scale_key.key.enabled.counter;
  request->state[3] = arch_cpu_scale == instances;
  for (unsigned int i = 0; i < 8; ++i) {
    request->state[4 + i] = instances[i].capacity;
    request->state[12 + i] = instances[i].freq_ratio;
    request->state[20 + i] = __per_cpu_offset[i];
  }
  request->state[28] = capacity;
  request->state[29] = capacity_ref;
  request->state[30] = frequency;
  request->state[31] = frequency_ref;
  return result == 1024;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void) {
  for (unsigned int function = 0; function < 2; ++function)
    for (unsigned int seed = 0; seed < 1024; ++seed) {
      struct request request = {.function = function, .seed = seed};
      unsigned int result = percpu_update_driver(&request);
      printf("CASE %u %u %u\n", function, seed, result);
      printf("STATE %u %u", function, seed);
      for (unsigned int word = 0; word < 40; ++word)
        printf(" %016llx", request.state[word]);
      putchar('\n');
    }
  return 0;
}
#endif

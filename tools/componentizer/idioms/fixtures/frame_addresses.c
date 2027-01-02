/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
#define NOINLINE __attribute__((noinline))
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[5]; };
struct answer closure_answer SEC(".bss.answer");
static NOINLINE unsigned long return_bits(unsigned seed) {
  __asm__ volatile("" : : "r"(seed) : "memory");
  return (unsigned long)__builtin_return_address(0);
}
static NOINLINE unsigned long inner_frame(unsigned seed) {
  unsigned long address = (unsigned long)__builtin_frame_address(0);
  __asm__ volatile("" : : "r"(seed) : "memory");
  return address;
}
static NOINLINE unsigned long same_site(unsigned seed) {
  unsigned long address = return_bits(seed);
  __asm__ volatile("" : : "r"(address) : "memory");
  return address;
}
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned seed = request->seed & 511;
  unsigned long frame = (unsigned long)__builtin_frame_address(0);
  unsigned long nested = inner_frame(seed);
  unsigned long first = return_bits(seed), second = return_bits(seed ^ 0x155);
  unsigned long repeat1 = same_site(seed), repeat2 = same_site(seed ^ 0x155);
  /* Code and stack addresses relocate between guests. Compare call-site
   * identity and frame relations, not numeric addresses from different images.
   */
  closure_answer.values[0] = !!first;
  closure_answer.values[1] = first != second;
  closure_answer.values[2] = repeat1 == repeat2;
  closure_answer.values[3] = !!frame && !!nested && !(frame & 7) && !(nested & 7) && nested < frame;
  closure_answer.values[4] = seed ^ (request->function * 0x9e3779b9u);
  closure_answer.result = 0; closure_answer.untouched = 0; return 0;
}
#ifndef NATIVE_ORACLE
char frame_address_license[] SEC("license") = "GPL";
#else
int main(void) {
  for (unsigned function = 0; function < 2; ++function)
    for (unsigned seed = 0; seed < 512; ++seed) {
      struct request request = {function,seed}; if (write_closure_driver(&request)) return 1;
      printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
      for (unsigned i = 0; i < 5; ++i) printf(" %lu",closure_answer.values[i]); puts("");
    }
  return 0;
}
#endif

// SPDX-License-Identifier: GPL-2.0-only
#include <stdint.h>
#include <stdio.h>
typedef uint64_t (*division)(uint64_t, uint64_t, uint64_t *);
#define DECLARE(n) extern uint64_t divide_word_##n(uint64_t, uint64_t, uint64_t *)
DECLARE(0); DECLARE(1); DECLARE(2); DECLARE(3);
DECLARE(4); DECLARE(5); DECLARE(6); DECLARE(7);
int main(void) {
  division operations[] = {divide_word_0, divide_word_1, divide_word_2, divide_word_3,
      divide_word_4, divide_word_5, divide_word_6, divide_word_7};
  uint64_t divisors[] = {1, 2, 3, 255, 65535, 65536, 0x80000000ULL, 0xffffffffULL};
  uint64_t random = 0x679e852d9a106b43ULL;
  for (unsigned op = 0; op < 8; ++op) for (unsigned i = 0; i < 100000; ++i) {
    random ^= random << 13; random ^= random >> 7; random ^= random << 17;
    uint64_t high = i % 3 ? random % divisors[op] : divisors[op] - 1;
    uint64_t low = i % 5 ? random : UINT64_MAX;
    uint64_t native_q, native_r, lowered_r;
    __asm__("divq %4" : "=a"(native_q), "=d"(native_r)
        : "a"(low), "d"(high), "r"(divisors[op]) : "cc");
    uint64_t lowered_q = operations[op](high, low, &lowered_r);
    if (native_q != lowered_q || native_r != lowered_r) return 1;
  }
  puts("WIDE_WORD_DIVIDE_NATIVE 800000 quotient/remainder comparisons passed");
}

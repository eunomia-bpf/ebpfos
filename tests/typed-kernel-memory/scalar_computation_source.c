// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <stdint.h>
volatile uint64_t scalar_observed, scalar_seen;
#define STEP(N) do { __typeof__(x) old=x; int high=old>=((__typeof__(x))1<<N); \
    x=high?old>>N:old; count|=high?N:0; } while(0)
#define TREE64 STEP(32); STEP(16); STEP(8); STEP(4); STEP(2); STEP(1)
#define TREE32 STEP(16); STEP(8); STEP(4); STEP(2); STEP(1)
__attribute__((noinline)) uint64_t scalar_wide(uint64_t word)
{
    ++scalar_seen;
    uint64_t x=word, count=0; TREE64;
    return count ^ (word >> count);
}
__attribute__((noinline)) uint32_t scalar_narrow(uint32_t word)
{
    ++scalar_seen;
    uint32_t x=word, count=0; TREE32;
    return count ^ (word >> count);
}
__attribute__((noinline)) uint64_t scalar_loaded(uint64_t word)
{
    ++scalar_seen;
    uint64_t x=scalar_observed, count=0; TREE64;
    return count ^ (word >> count);
}
__attribute__((noinline)) uint64_t scalar_two_roots(uint64_t word, uint64_t other)
{
    ++scalar_seen;
    uint64_t x=word^other, count=0; TREE64;
    return count ^ (word >> count);
}
__attribute__((noinline)) uint64_t scalar_unknown(uint64_t word) { return word & 63; }
__attribute__((noinline)) uint64_t scalar_opaque(uint64_t word)
{
    ++scalar_seen;
    return word >> scalar_unknown(word);
}

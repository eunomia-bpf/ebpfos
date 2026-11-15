// SPDX-License-Identifier: GPL-2.0-only
#include "kops_fixture.h"
typedef unsigned long long u64;
#if CASE >= 23
KOPS_ENTRY u64 kops_control(u64 input, u64 index)
{
    u64 value;
    _Bool carry;
    __asm__ volatile(
#if CASE == 25 || CASE == 26
#if CASE == 26
                     ".byte 0xf3; "
#endif
                     "rdseedq %0"
#elif CASE == 24
                     "rdrandl %k0"
#else
                     "rdrandq %0"
#endif
#if CASE == 27
                     "; nop"
#endif
                     : "=r"(value), "=r"(carry) : : "cc");
#if CASE == 28
    /* Entropy is not a bit position bounded by the operand width. */
    if (value > 64)
        return *(volatile u64 *)input;
#endif
    return value + carry;
}
#elif CASE >= 16
struct kops_bitmap { u64 words[4]; };
KOPS_ENTRY u64 kops_control(struct kops_bitmap *input, u64 index)
{
    _Bool carry;
    if (!input)
        return 0;
#if CASE == 20
    u64 words[4] = {};
    void *base = words;
    long bit = index & 255;
#elif CASE == 21
    u64 words[4];
    void *base = words;
    long bit = index & 255;
#elif CASE == 22
    void *words[4] = { input, input, input, input };
    void *base = words;
    long bit = index & 255;
#elif CASE == 18 || CASE == 19
    void *base = &input->words[2];
    long bit = (long)(index & 255) - (CASE == 18 ? 128 : 129);
#else
    void *base = input;
    long bit = CASE == 16 ? index & 255 : index;
#endif
    __asm__ volatile("lock; btsq %2,(%1)" : "=r"(carry)
                     : "r"(base), "r"(bit) : "memory");
    return carry;
}
#else
struct kops_value { u64 value; };
#if CASE == 9 || CASE == 10 || CASE == 14
KOPS_ENTRY u64 kops_control(const struct kops_value *input, u64 index)
#else
KOPS_ENTRY u64 kops_control(u64 input, u64 index)
#endif
{
#if CASE == 9 || CASE == 10 || CASE == 14
    if (!input)
        return 0;
#endif
#if CASE < 6
    u64 source = input | 1, result;
#if CASE == 0
    __asm__ volatile("tzcntq %1, %0" : "=r"(result) : "r"(source) : "cc");
    const u64 limit = 64;
#elif CASE == 1
    __asm__ volatile("bsrq %1, %0" : "=r"(result) : "r"(source) : "cc");
    const u64 limit = 63;
#elif CASE == 2
    __asm__ volatile("bsfq %1, %0" : "=r"(result) : "r"(source) : "cc");
    const u64 limit = 63;
#elif CASE == 3
    unsigned int narrow;
    __asm__ volatile("tzcntl %1, %0" : "=r"(narrow) : "r"((unsigned int)source) : "cc");
    result = narrow;
    const u64 limit = 32;
#elif CASE == 4
    unsigned int narrow;
    __asm__ volatile("bsrl %1, %0" : "=r"(narrow) : "r"((unsigned int)source) : "cc");
    result = narrow;
    const u64 limit = 31;
#else
    __asm__ volatile("lzcntq %1, %0" : "=r"(result) : "r"(source) : "cc");
    const u64 limit = 64;
#endif
    if (result > limit)
        return *(volatile u64 *)input;
    return result;
#elif CASE == 6 || CASE == 11
    u64 result = input;
#if CASE == 6
    __asm__ volatile("bsrq %1, %0" : "+r"(result) : "r"((u64)0) : "cc");
#else
    __asm__ volatile("tzcntq %1, %0" : "+r"(result) : "r"((u64)0) : "cc");
#endif
    return result;
#elif CASE == 7 || CASE == 8 || CASE == 9 || CASE == 10 || CASE == 14
    _Bool carry;
#if CASE == 7
    __asm__ volatile("btq %2, %1" : "=r"(carry) : "r"(input), "r"(index) : "cc");
#elif CASE == 8
    __asm__ volatile("btq $63, %1" : "=r"(carry) : "r"(input) : "cc");
#elif CASE == 9
    __asm__ volatile("btq $7, %1" : "=r"(carry) : "m"(input->value) : "cc");
#elif CASE == 10
    __asm__ volatile("btl %k2, %1" : "=r"(carry) : "m"(*(const unsigned int *)input), "r"(index & 31) : "cc");
#else
    __asm__ volatile("btq $7, %%fs:%1" : "=r"(carry) : "m"(input->value) : "cc");
#endif
    return carry;
#elif CASE == 12
    u64 result;
    __asm__ volatile("bsrq %1, %0" : "=r"(result) : "r"(input) : "cc");
    return result;
#elif CASE == 13
    __asm__ volatile("btq $7, (%0)" : : "r"(input) : "cc", "memory");
    return input;
#else
    u64 result;
    __asm__ volatile("bsrq %1, %0" : "=r"(result) : "r"(input | 1) : "cc");
    return *(volatile u64 *)result;
#endif
}
#endif

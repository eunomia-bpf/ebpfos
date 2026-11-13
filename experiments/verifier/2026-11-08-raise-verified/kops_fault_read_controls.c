// SPDX-License-Identifier: GPL-2.0-only
/* Normal-load controls only; no user address is accessed here. */
#include "kops_fixture.h"
typedef unsigned long long u64;
KOPS_ENTRY u64 kops_control(u64 input)
{
    int error;
    u64 value;
    __asm__ volatile("call "
#if CASE == 0 || CASE == 8 || CASE == 11
                     "__get_user_1"
#elif CASE == 1
                     "__get_user_2"
#elif CASE == 2
                     "__get_user_4"
#elif CASE == 3 || CASE == 9 || CASE == 10
                     "__get_user_8"
#elif CASE == 4
                     "__get_user_nocheck_1"
#elif CASE == 5
                     "__get_user_nocheck_2"
#elif CASE == 6
                     "__get_user_nocheck_4"
#else
                     "__get_user_nocheck_8"
#endif
#if CASE == 10
                     "+1"
#elif CASE == 11
                     "; nop"
#endif
                     : "=r"(error), "=r"(value) : "0"(input) : "memory", "cc");
#if CASE == 8
    return *(volatile u64 *)value;
#elif CASE == 9
    __asm__ volatile(".globl __get_user_8\n__get_user_8:\nnop" : : : "memory");
#endif
    return (u64)(unsigned int)error ^ value;
}

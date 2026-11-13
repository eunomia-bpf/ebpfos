// SPDX-License-Identifier: GPL-2.0-only
/* Normal-load controls only: no supplied address is written. */
#include "kops_fixture.h"
typedef unsigned long long u64;
struct kops_value { u64 value, other; };
#if CASE == 14
static const struct kops_value kops_readonly = { 7, 11 };
#endif
#if (CASE >= 4 && CASE <= 7) || CASE == 15
KOPS_ENTRY u64 kops_control(struct kops_value *input)
#else
KOPS_ENTRY u64 kops_control(u64 input)
#endif
{
    int error;
    u64 data = 7;
#if (CASE >= 4 && CASE <= 7) || CASE == 15
    if (!input)
        return 0;
    data = input->value;
    u64 address = (u64)input;
#elif CASE == 13
    volatile u64 local;
    u64 address = (u64)&local;
#elif CASE == 14
    u64 address = (u64)&kops_readonly;
#else
    u64 address = input;
#endif
    __asm__ volatile("call "
#if CASE == 0
                     "__put_user_1"
#elif CASE == 1
                     "__put_user_2"
#elif CASE == 2
                     "__put_user_4"
#elif CASE == 3 || CASE == 9 || CASE == 10 || CASE == 11 || CASE == 12 || CASE == 15
                     "__put_user_8"
#elif CASE == 4
                     "__put_user_nocheck_1"
#elif CASE == 5
                     "__put_user_nocheck_2"
#elif CASE == 6
                     "__put_user_nocheck_4"
#else
                     "__put_user_nocheck_8"
#endif
#if CASE == 11
                     "+1"
#elif CASE == 12
                     "; nop"
#endif
                     : "=r"(error) : "0"(address), "r"(data) : "memory", "cc");
#if CASE == 9
    return *(volatile u64 *)(u64)(unsigned int)error;
#elif CASE == 10
    __asm__ volatile(".globl __put_user_8\n__put_user_8:\nnop" : : : "memory");
#elif CASE == 13
    /* A faulting conditional store cannot initialize this stack cell. */
    return local;
#endif
    return (u64)(unsigned int)error;
}

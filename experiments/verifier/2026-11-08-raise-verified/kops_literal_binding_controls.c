// SPDX-License-Identifier: GPL-2.0-only
/* The builder supplies the source literal's original weak-ODR unnamed address. */
#include "kops_fixture.h"
typedef unsigned long long u64;
static const char text[] = "native literal";
static const char twin[] = "native literal";
static const char empty[16] = {};
KOPS_ENTRY u64 kops_control(u64 input)
{
    __asm__ volatile("771: ud2\n.pushsection __bug_table,\"aw\"\n"
        "772: .long 771b-.\n.long %c0-.\n.word 1\n.org 772b+12\n"
#if CASE == 1 || CASE == 2
        "773: .long 771b-.\n.long %c1-.\n.word 1\n.org 773b+12\n"
#endif
        ".popsection\n" : :
#if CASE == 4
        "i"(empty)
#elif CASE == 3
        "i"(text+2)
#else
        "i"(text)
#endif
#if CASE == 1
        , "i"(text)
#elif CASE == 2
        , "i"(twin)
#endif
        );
    return input + 7;
}

// SPDX-License-Identifier: GPL-2.0-only
#include "kops_fixture.h"
typedef unsigned long long u64;
KOPS_ENTRY u64 kops_control(u64 input)
{
    const char *address;
    u64 value;
#if CASE == 0 || CASE == 1 || CASE == 5 || CASE == 6 || CASE == 7
    __asm__ volatile("leaq %c1(%%rip),%0" : "=r"(address) : "i"(
#if CASE == 1
        "native literal!!" + 2
#elif CASE == 5
        "\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0"
#elif CASE == 7
        "native literal!!" + 20
#else
        "native literal!!"
#endif
        ));
#if CASE == 6
    *(volatile char *)address = 1;
    return input;
#else
    return address[input & (CASE == 1 ? 7 : 15)];
#endif
#elif CASE == 2 || CASE == 3 || CASE == 8 || CASE == 9 || CASE == 15
    __asm__ volatile("leaq %c1(%%rip),%0; "
#if CASE == 3
                     "movzwq (%0,%2),%0"
#else
                     "movzbl (%0,%2),%k0"
#endif
#if CASE == 15
                     "; nop"
#endif
                     : "=&r"(value) : "i"("native literal!!"),
                     "r"(CASE == 8 ? input : input & (CASE == 9 ? 31 : 15)) : "memory");
    return value;
#elif CASE == 4
    __asm__ volatile("leaq %c1(%%rip),%0; movzbl (%0),%k0" : "=&r"(value) : "i"("native literal!!") : "memory");
    return value;
#elif CASE == 12
    __asm__ volatile("leaq %c1(%%rip),%0; movzbl (%0,%0),%k0" : "=&r"(value) : "i"("native literal!!") : "memory");
    return value;
#else
    __asm__ volatile("leaq kops_bytes(%%rip),%0\n.pushsection "
#if CASE == 11
                     ".data,\"aw\""
#else
                     ".rodata.kops,\"a\""
#endif
#if CASE == 13
                     "\n.globl kops_bytes"
#else
                     "\n.local kops_bytes"
#endif
#if CASE != 10
                     "\n.type kops_bytes,@object"
#endif
                     "\nkops_bytes: .ascii \"abcd\""
#if CASE != 10
                     "\n.size kops_bytes,"
#if CASE == 14
                     "2"
#else
                     "4"
#endif
#endif
                     "\n.popsection\n" : "=r"(address));
    return *(volatile unsigned char *)address;
#endif
}

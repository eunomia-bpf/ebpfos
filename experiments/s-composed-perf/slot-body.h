/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef S_SLOT_BODY_H
#define S_SLOT_BODY_H
/* Shared experimental workload, not generated product code. */
static __attribute__((__noinline__)) unsigned int s_slot_mix(unsigned long long x)
{
    asm volatile("" : "+r" (x));
    x ^= x << 13;
    x ^= x >> 7;
    return x ^ (x << 17);
}
#endif

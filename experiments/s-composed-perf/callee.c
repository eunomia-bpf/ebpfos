// SPDX-License-Identifier: GPL-2.0-only
// Experimental scalar call fixture; not a replacement for kernel source.
__attribute__((noinline)) unsigned long long s_mix(unsigned long long x)
{
    x ^= x << 13;
    x ^= x >> 7;
    return x ^ (x << 17);
}

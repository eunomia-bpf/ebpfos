// SPDX-License-Identifier: GPL-2.0-only
// Synthetic export, testing extension nesting and call cost.
#ifdef LK_BAD_ABI
__attribute__((section("freplace"), used)) int lk_export(unsigned long long x)
#else
__attribute__((section("freplace"), used)) unsigned long long lk_export(unsigned long long x)
#endif
{
    x ^= x << 13;
    x ^= x >> 7;
    return x ^ (x << 17);
}
char lk_license[] __attribute__((section("license"), used)) = "GPL";

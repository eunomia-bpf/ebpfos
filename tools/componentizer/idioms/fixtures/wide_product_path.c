// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Arithmetic control only: no timers, kernel state or native entry binding.
typedef unsigned long long u64;
struct values { u64 a, b, low, high; } volatile values = {1, 1, 0, 0};
__attribute__((noinline)) u64 word_product(u64 a, u64 b, u64 *high)
{
    if (!high) return 0;
    unsigned __int128 product = (unsigned __int128)a * b;
    *high = product >> 64;
    return product;
}
__attribute__((section("syscall"))) int check(void *ctx)
{
    u64 high;
    values.low = word_product(values.a, values.b, &high);
    values.high = high;
    return 0;
}
char wide_product_license[] __attribute__((section("license"))) = "GPL";

// SPDX-License-Identifier: GPL-2.0-only
struct sample {
    unsigned long long seed, result, elapsed_ns;
};
static unsigned long long (*ktime_ns)(void) = (void *)5;
#ifdef S_INLINE_CONTROL
static __attribute__((always_inline)) inline unsigned long long
s_mix(unsigned long long x)
{
    x ^= x << 13;
    x ^= x >> 7;
    return x ^ (x << 17);
}
#else
extern unsigned long long s_mix(unsigned long long);
#endif
__attribute__((section("syscall"), used)) int s_entry(struct sample *ctx)
{
    unsigned long long x = ctx->seed;
    unsigned long long start = ktime_ns();
    for (unsigned i = 0; i < 1024; i++) x = s_mix(x);
    ctx->result = x;
    ctx->elapsed_ns = ktime_ns() - start;
    return 0;
}
char s_license[] __attribute__((section("license"), used)) = "GPL";

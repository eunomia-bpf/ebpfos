// SPDX-License-Identifier: GPL-2.0-only
// Synthetic linking/call-cost fixture; no kernel body is rewritten here.
struct sample { unsigned long long seed, result, elapsed_ns; };
static unsigned long long (*ktime_ns)(void) = (void *)5;
__attribute__((noinline)) unsigned long long lk_import(unsigned long long x)
{
    x ^= x << 13;
    x ^= x >> 7;
    return x ^ (x << 17);
}
#define ENTRY(name) \
__attribute__((section("syscall"), used)) int name(struct sample *ctx) \
{ \
    unsigned long long x = ctx->seed, start = ktime_ns(); \
    for (unsigned i = 0; i < 1024; i++) x = lk_import(x); \
    ctx->result = x; \
    ctx->elapsed_ns = ktime_ns() - start; \
    return 0; \
}
ENTRY(lk_target)
ENTRY(lk_other)
char lk_license[] __attribute__((section("license"), used)) = "GPL";

// SPDX-License-Identifier: GPL-2.0-only
/* Publication controls, never native source replacements. */
typedef unsigned long long u64;
typedef unsigned int u32;
#define TAG __attribute__((btf_decl_tag("ebpfos.component.typed_entry")))
#define NOINLINE __attribute__((noinline))

#ifdef LK_BAD_WIDTH
TAG NOINLINE u64 candidate(u64 iterations, u32 seed, u32 salt)
#elif defined(LK_BAD_PARAMETER)
NOINLINE u32 candidate(u64 iterations TAG, u32 seed, u32 salt)
#elif defined(LK_BAD_STATIC)
static TAG NOINLINE u32 candidate(u64 iterations, u32 seed, u32 salt)
#else
TAG NOINLINE u32 candidate(u64 iterations, u32 seed, u32 salt)
#endif
{
	return (u32)iterations + seed + salt;
}

#ifdef LK_BAD_AMBIGUOUS
TAG NOINLINE u32 another(u64 iterations, u32 seed, u32 salt)
{
	return (u32)iterations ^ seed ^ salt;
}
#endif

#ifdef LK_BAD_ROOT
TAG
#endif
__attribute__((section("fentry/p_caller_pc"))) int root(u64 *ctx)
{
	u32 value = candidate(ctx[0], ctx[1], ctx[2]);
	volatile u32 observed;
#ifdef LK_BAD_AMBIGUOUS
	value ^= another(ctx[0], ctx[1], ctx[2]);
#endif
	observed = value;
	(void)observed;
	return 0;
}
char export_test_license[] __attribute__((section("license"))) = "GPL";

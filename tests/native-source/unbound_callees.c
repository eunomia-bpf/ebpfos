/* SPDX-License-Identifier: GPL-2.0-only */
/* The source-only helper graph must survive per-function extraction. */
static __attribute__((noinline)) unsigned long source_tail(unsigned long x)
{
	return (x ^ (x >> 7)) * 0x9e3779b97f4a7c15UL;
}

static __attribute__((noinline)) unsigned long source_leaf(unsigned long x)
{
	return source_tail(x) + (x << 3);
}

#ifdef EBPFOS_BPF
__attribute__((section("syscall"))) int unbound_callees(unsigned long *ctx)
{
	unsigned long value = source_leaf(ctx[0]);
	ctx[22] = value;
	ctx[23] = source_tail(value);
	ctx[24] = ctx[0];
	return 0;
}
char _license[] __attribute__((section("license"))) = "GPL";
#else
void oracle(unsigned kind, unsigned long state, unsigned long *expected)
{
	(void)kind;
	expected[0] = source_leaf(state);
	expected[1] = source_tail(expected[0]);
	expected[2] = state;
}
#endif

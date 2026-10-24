/* SPDX-License-Identifier: GPL-2.0-only */
extern const unsigned char _ctype[];
#ifdef EBPFOS_BPF
__attribute__((section("syscall"))) int constant_array_probe(unsigned long *ctx)
{
	unsigned long sum = ctx[0];
#ifdef EBPFOS_BAD_BOUND
	ctx[22] = _ctype[256];
#else
#pragma clang loop unroll(full)
	for (unsigned i = 0; i < 256; ++i)
		sum = ((sum << 1) | (sum >> 63)) ^ ((unsigned long)_ctype[i] * (i + 1));
	ctx[22] = sum;
#endif
	ctx[23] = ((unsigned long)_ctype[0] << 8) | _ctype[255];
	ctx[24] = ctx[0];
	return 0;
}
char _license[] __attribute__((section("license"), used)) = "GPL";
#else
void oracle(unsigned kind, unsigned long state, unsigned long *expected)
{
	unsigned long sum = state;
	(void)kind;
	for (unsigned i = 0; i < 256; ++i)
		sum = ((sum << 1) | (sum >> 63)) ^ ((unsigned long)_ctype[i] * (i + 1));
	expected[0] = sum;
	expected[1] = ((unsigned long)_ctype[0] << 8) | _ctype[255];
	expected[2] = state;
}
#endif

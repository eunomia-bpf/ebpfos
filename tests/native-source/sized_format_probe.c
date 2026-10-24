/* SPDX-License-Identifier: GPL-2.0-only */
/* Real native formatting through an explicitly sized writable buffer. */
#ifdef EBPFOS_BPF
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
extern int FORMAT_ENTRY(char *output, unsigned long size, const char *text) __ksym;
static const char text[] = "data";
#if CASE == 4
static const char readonly[32] = {0};
#endif
SEC("syscall") int sized_format_probe(unsigned long *ctx)
{
	char buffer[32] = {0};
	char *output = buffer;
	unsigned long size = sizeof(buffer), bits = 0;
	const char *input = text;
#if CASE == 1
	size++;
#elif CASE == 2
	output = 0; size = 0;
#elif CASE == 3
	output = 0; size = 1;
#elif CASE == 4
	output = (char *)readonly;
#elif CASE == 5
	char mutable[] = "data";
	input = mutable;
#elif CASE == 6
	size = 1;
#elif CASE == 7
	size = ~0UL;
#elif CASE == 8
	output++; size--;
#endif
	int count = FORMAT_ENTRY(output, size, input);
	if (output)
		for (unsigned i = 0; i < 8; i++)
			bits |= (unsigned long)(unsigned char)output[i] << (8 * i);
	ctx[22] = (unsigned)count;
	ctx[23] = bits;
	ctx[24] = ctx[0];
	return 0;
}
char _license[] SEC("license") = "GPL";
#else
void oracle(unsigned kind, unsigned long state, unsigned long *expected)
{
	const char output[] = "reserve_mem:data";
	unsigned long bits = 0;
	if (kind == 0)
		for (unsigned i = 0; i < 8; i++)
			bits |= (unsigned long)(unsigned char)output[i] << (8 * i);
	expected[0] = sizeof(output) - 1;
	expected[1] = bits;
	expected[2] = state;
}
#endif

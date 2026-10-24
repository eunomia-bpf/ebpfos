/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef EBPFOS_BPF
extern int snprintf(char *, unsigned long, const char *, ...)
	__attribute__((format(printf, 3, 4)));
__attribute__((section("syscall"))) int finite_format_probe(unsigned long *ctx)
{
	char buffer[64] = {0};
	const char *format = (ctx[0] & 1) ? ", REC->%s[%d]" : ", __get_str(%s[%d])";
	int count = snprintf(buffer, sizeof(buffer), format, "data", (int)(ctx[0] & 7));
	unsigned long bits = 0;
	for (unsigned i = 0; i < 8; ++i)
		bits |= (unsigned long)(unsigned char)buffer[i] << (8 * i);
	ctx[22] = (unsigned)count;
	ctx[23] = bits;
	ctx[24] = ctx[0];
	return 0;
}
char _license[] __attribute__((section("license"), used)) = "GPL";
#else
#include <stdio.h>
void oracle(unsigned kind, unsigned long state, unsigned long *expected)
{
	char buffer[64] = {0};
	const char *format = (state & 1) ? ", REC->%s[%d]" : ", __get_str(%s[%d])";
	int count = snprintf(buffer, sizeof(buffer), format, "data", (int)(state & 7));
	unsigned long bits = 0;
	(void)kind;
	for (unsigned i = 0; i < 8; ++i)
		bits |= (unsigned long)(unsigned char)buffer[i] << (8 * i);
	expected[0] = (unsigned)count;
	expected[1] = bits;
	expected[2] = state;
}
#endif

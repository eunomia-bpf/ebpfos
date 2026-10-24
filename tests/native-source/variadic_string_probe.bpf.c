/* SPDX-License-Identifier: GPL-2.0-only */
/* The real generated entry must retain the stock constant-string contract. */
#include <linux/types.h>
#include <bpf/bpf_helpers.h>

extern int NATIVE_STRING_ENTRY(const char *, const char *, const char *) __ksym;

#ifdef STRING_MUTABLE
char text[] = "mutable";
#endif

SEC("syscall") int string_contract(void *ctx)
{
#ifdef STRING_ON_STACK
	char text[] = "stack";
#elif !defined(STRING_MUTABLE)
	const char *text = "constant";
#endif
	return NATIVE_STRING_ENTRY(text, "constant", "constant");
}

char _license[] SEC("license") = "GPL";

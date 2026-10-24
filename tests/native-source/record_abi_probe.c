/* SPDX-License-Identifier: GPL-2.0-only */
/* Compare the actual native scalar-record result with its defined fields. */
#ifdef EBPFOS_BPF
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
extern __u64 __ebpfos_native_abi_reciprocal_value(__u32 divisor) __ksym;

SEC("syscall") int record_abi_probe(unsigned long *ctx)
{
	__u32 divisor = (__u32)ctx[0] | 1U;
	__u64 bits = __ebpfos_native_abi_reciprocal_value(divisor);
	/* The upper 16 padding bits are not C result fields. */
	ctx[22] = bits & 0xffffffffffffULL;
	ctx[23] = divisor;
	ctx[24] = ctx[0];
	return 0;
}
char _license[] SEC("license") = "GPL";
#else
#include <stdint.h>
void oracle(unsigned kind, unsigned long state, unsigned long *expected)
{
	uint32_t divisor = (uint32_t)state | 1U;
	unsigned l = divisor == 1 ? 0 : 32 - __builtin_clz(divisor - 1);
	uint64_t m = ((1ULL << 32) * ((1ULL << l) - divisor)) / divisor + 1;
	(void)kind;
	expected[0] = (uint32_t)m | ((uint64_t)(l != 0) << 32) |
		((uint64_t)(l ? l - 1 : 0) << 40);
	expected[1] = divisor;
	expected[2] = state;
}
#endif

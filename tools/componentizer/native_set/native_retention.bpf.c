// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
extern unsigned long retention_unused(unsigned long, unsigned long) __ksym;
extern unsigned long retention_oracle(unsigned long, unsigned long) __ksym;
struct { unsigned long first, second, actual, oracle; } state;
SEC("syscall") int probe(void *ctx)
{
	state.actual = retention_unused(state.first, state.second);
	state.oracle = retention_oracle(state.first, state.second);
	return 0;
}
char LICENSE[] SEC("license") = "GPL";

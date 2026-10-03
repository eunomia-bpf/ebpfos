// SPDX-License-Identifier: GPL-2.0-only
/* Give the non-sleepable route a full-width result without changing BPF's u32 status. */
typedef unsigned long long u64;

extern void bpf_ebpfos_function_output(u64 token, u64 value)
	__attribute__((section(".ksyms")));

void ebpfos_function_output(u64 token, u64 value)
{
	bpf_ebpfos_function_output(token, value);
}

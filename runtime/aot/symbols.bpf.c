// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>

struct rq { unsigned int unused; };
extern struct rq runqueues __ksym;

static __attribute__((noinline)) void *percpu_address(void)
{
	void *symbol = &runqueues;

	asm volatile("" : "+r"(symbol) : : "memory");
	return symbol;
}

SEC("syscall") int global_symbol(void *context)
{
	void *symbol = percpu_address();

	asm volatile("" : : "r"(symbol) : "memory");
	return 0;
}

SEC("syscall") int percpu_symbol(void *context)
{
	void *cpu = bpf_this_cpu_ptr(percpu_address());

	asm volatile("" : : "r"(cpu) : "memory");
	return 0;
}
/* Helper fixups introduce addresses even without a source .ksyms operand. */
SEC("syscall") int helper_addresses(void *context)
{
	void *task = bpf_get_current_task_btf();
	unsigned int cpu = bpf_get_smp_processor_id();

	asm volatile("" : : "r"(task), "r"(cpu) : "memory");
	return 0;
}
char _license[] SEC("license") = "GPL";

// SPDX-License-Identifier: GPL-2.0-only
#define SEC(name) __attribute__((section(name), used))
SEC("raw_tracepoint/ebpfos_irq")
int fault_irq(void *context)
{
	return 0xdeadbeef;
}
char LICENSE[] SEC("license") = "GPL";

// SPDX-License-Identifier: GPL-2.0
/* Valid non-sleepable programs that return an invalid completion result. */
#define SEC(name) __attribute__((section(name), used))

SEC("raw_tracepoint/ebpfos_softirq")
int fault_softirq(void *context)
{
	return 0xdeadbeef;
}

SEC("raw_tracepoint/ebpfos_timer")
int fault_timer(void *context)
{
	return 0xdeadbeef;
}

char LICENSE[] SEC("license") = "GPL";

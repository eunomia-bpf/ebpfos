// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
typedef unsigned long long u64;

struct irq_frame { u64 args[12]; };

SEC("raw_tracepoint/irq_provider")
int provider(const struct irq_frame *frame)
{
	return frame->args[0] + frame->args[1];
}

SEC("raw_tracepoint/irq_provider_v2")
int provider_v2(const struct irq_frame *frame)
{
	return frame->args[0] + frame->args[1] + 1;
}

SEC("raw_tracepoint/irq_provider_v3")
int provider_v3(const struct irq_frame *frame)
{
	return frame->args[0] + frame->args[1] + 2;
}

SEC("raw_tracepoint/irq_bad")
int bad_provider(struct irq_frame *frame)
{
	frame->args[0] = frame->args[1];
	return 0;
}

char LICENSE[] SEC("license") = "GPL";

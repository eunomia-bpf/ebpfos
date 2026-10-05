// SPDX-License-Identifier: GPL-2.0-only
/* Load-only check of the existing sized atomic kfunc in a tracing component. */
#define SEC(name) __attribute__((section(name), used))
#define __ksym __attribute__((section(".ksyms")))

extern void bpf_ebpfos_effect_atomic_and8(void *ptr, unsigned int ptr__sz,
					  unsigned char value) __ksym;

SEC("fentry/__x64_sys_read") int tracing_atomic_probe(void *ctx)
{
	unsigned char value = 0xff;
	(void)ctx;
	bpf_ebpfos_effect_atomic_and8(&value, sizeof(value), 1);
	return 0;
}

char tracing_atomic_license[] SEC("license") = "GPL";

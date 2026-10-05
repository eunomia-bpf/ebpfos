// SPDX-License-Identifier: GPL-2.0-only
/* Load-only check that a non-sleeping L1 effect is available to tracing. */
#define SEC(name) __attribute__((section(name), used))
#define __ksym __attribute__((section(".ksyms")))

extern void bpf_ebpfos_effect_mb(void) __ksym;

SEC("fentry/__x64_sys_read") int tracing_nonsleep_probe(void *ctx)
{
	(void)ctx;
	bpf_ebpfos_effect_mb();
	return 0;
}

char tracing_nonsleep_license[] SEC("license") = "GPL";

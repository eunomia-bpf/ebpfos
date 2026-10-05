// SPDX-License-Identifier: GPL-2.0-only
/* Load-only check that the TSC effect is available to tracing components. */
#define SEC(name) __attribute__((section(name), used))
#define __ksym __attribute__((section(".ksyms")))

extern unsigned long long bpf_ebpfos_effect_tsc(unsigned int ordered) __ksym;

SEC("fentry/__x64_sys_read") int tracing_tsc_probe(void *ctx)
{
	(void)ctx;
	bpf_ebpfos_effect_tsc(0);
	return 0;
}

char tracing_tsc_license[] SEC("license") = "GPL";

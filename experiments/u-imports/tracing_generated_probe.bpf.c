// SPDX-License-Identifier: GPL-2.0-only
/* Load-only check of a scalar native import from the C++ tracing table. */
#define SEC(name) __attribute__((section(name), used))
#define __ksym __attribute__((section(".ksyms")))

extern unsigned int __accumulate_pelt_segments(unsigned long long periods,
						unsigned int d1,
						unsigned int d3) __ksym;

SEC("fentry/__x64_sys_read") int tracing_generated_probe(void *ctx)
{
	(void)ctx;
	__accumulate_pelt_segments(1, 2, 3);
	return 0;
}

char tracing_generated_license[] SEC("license") = "GPL";

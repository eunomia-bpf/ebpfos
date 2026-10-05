// SPDX-License-Identifier: GPL-2.0-only
/* Focused load probe for one name selected by the C++ cut authority table. */
#define SEC(name) __attribute__((section(name), used))
#define __ksym __attribute__((section(".ksyms")))

extern unsigned long long get_random_u64(void) __ksym;

SEC("syscall") int generated_kfunc_probe(void *ctx)
{
	(void)ctx;
	return get_random_u64() & 1;
}

char generated_kfunc_license[] SEC("license") = "GPL";

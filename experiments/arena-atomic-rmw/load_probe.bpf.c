// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
#define __arena __attribute__((address_space(1)))
typedef unsigned long long u64;

SEC("syscall/atomic_load_probe")
int atomic_load_probe(void *ctx)
{
	u64 __arena *word = (u64 __arena *)(1ULL << 44);
	(void)ctx;
	return (int)__atomic_load_n(word, __ATOMIC_RELAXED);
}

char LICENSE[] SEC("license") = "GPL";

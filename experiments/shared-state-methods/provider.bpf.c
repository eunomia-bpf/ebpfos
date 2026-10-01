// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
typedef unsigned int u32;
typedef unsigned long long u64;
#define __uint(name, value) int (*name)[value]
#define __type(name, value) typeof(value) *name

struct {
	__uint(type, 2); /* BPF_MAP_TYPE_ARRAY */
	__uint(max_entries, 1);
	__type(key, u32);
	__type(value, u64);
} shared_state SEC(".maps");

static void *(*const map_lookup)(const void *, const void *) = (void *)1;

SEC("syscall/method_a")
int method_a(void *ctx)
{
	u32 key = 0;
	u64 *value = map_lookup(&shared_state, &key);

	(void)ctx;
	if (!value)
		return 1;
	*value += 1;
	return 0;
}

SEC("syscall/method_b")
int method_b(void *ctx)
{
	u32 key = 0;
	u64 *value = map_lookup(&shared_state, &key);

	(void)ctx;
	if (!value)
		return 1;
	*value += 2;
	return 0;
}

char LICENSE[] SEC("license") = "GPL";

// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
typedef unsigned int u32;
typedef unsigned long long u64;
#define __uint(name, value) int (*name)[value]
#define __type(name, value) typeof(value) *name
struct { __uint(type, 2); __uint(max_entries, 1); __type(key, u32);
	__type(value, u64); } candidate_state SEC(".maps");
static void *(*const map_lookup)(const void *, const void *) = (void *)1;

SEC("syscall/import_fault")
int import_fault(u64 *value)
{
	u32 key = 0;
	u64 *state = map_lookup(&candidate_state, &key);
	if (!state)
		return 2;
	*state = *value;
	return -14;
}
char LICENSE[] SEC("license") = "GPL";

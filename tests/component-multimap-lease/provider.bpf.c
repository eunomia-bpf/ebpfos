// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
typedef unsigned int u32;
typedef unsigned long long u64;
#define __uint(name, value) int (*name)[value]
#define __type(name, value) typeof(value) *name
struct { __uint(type, 2); __uint(max_entries, 1); __type(key, u32);
	 __type(value, u64); } state_a SEC(".maps");
struct { __uint(type, 2); __uint(max_entries, 1); __type(key, u32);
	 __type(value, u64); } state_b SEC(".maps");
static void *(*const map_lookup)(const void *, const void *) = (void *)1;
struct frame {
	u32 version, flags; u64 method_id, object_id, epoch;
	u32 input_size, output_capacity; unsigned char input[128];
	int status; u32 output_size; unsigned char output[128];
};
SEC("syscall/multimap")
int provider(struct frame *frame)
{
	u32 key = 0;
	u64 *a = map_lookup(&state_a, &key);
	u64 *b = map_lookup(&state_b, &key);
	u64 sum;

	if (!a || !b || frame->version != 1 || frame->output_capacity < 8)
		return 22;
	sum = *a + *b;
	(*a)++;
	(*b)++;
	frame->status = 0;
	frame->output_size = 8;
	__builtin_memcpy(frame->output, &sum, 8);
	return 0;
}
char LICENSE[] SEC("license") = "GPL";

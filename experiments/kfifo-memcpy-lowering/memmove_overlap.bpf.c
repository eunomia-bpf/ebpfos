// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
typedef unsigned int u32;

struct request {
	u32 source, dest, length, seed;
};
struct state_value {
	unsigned char data[32];
};
struct {
	__uint(type, 2); /* BPF_MAP_TYPE_ARRAY */
	__uint(max_entries, 1);
	__uint(key_size, sizeof(u32));
	__uint(value_size, sizeof(struct state_value));
} state SEC(".maps");
static void *(*bpf_map_lookup_elem)(void *map, const void *key) = (void *)1;

SEC("syscall/memmove_overlap")
int memmove_overlap(struct request *request)
{
	u32 key = 0;
	u32 source = request->source;
	u32 dest = request->dest;
	u32 length = request->length;
	struct state_value *value;
#ifdef STACK_SOURCE
	unsigned char source_buffer[32];
#endif

	if (source > 16 || dest > 16 || length > 16)
		return -1;
	value = bpf_map_lookup_elem(&state, &key);
	if (!value)
		return -2;
	for (int i = 0; i < 32; i++)
		value->data[i] = (unsigned char)(i * 7 + request->seed);
#ifdef STACK_SOURCE
	for (int i = 0; i < 32; i++)
		source_buffer[i] = (unsigned char)(i * 11 + request->seed);
	__builtin_memmove(value->data + dest, source_buffer + source, length);
#else
	__builtin_memmove(value->data + dest, value->data + source, length);
#endif
	return 0;
}

char LICENSE[] SEC("license") = "GPL";

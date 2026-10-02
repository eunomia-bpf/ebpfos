// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
typedef unsigned char u8;
typedef unsigned int u32;
typedef unsigned long long u64;
#define __uint(name, value) int (*name)[value]
#define __type(name, value) typeof(value) *name
struct { __uint(type, 2); __uint(max_entries, 1); __type(key, u32);
	__type(value, u64); } component_state SEC(".maps");
static void *(*const map_lookup)(const void *, const void *) = (void *)1;
#ifdef EBPFOS_CANONICAL_NSECS
extern u64 nsecs_to_jiffies64(u64);
#endif
struct frame {
	u32 version, flags; u64 method_id, object_id, epoch;
	u32 input_size, output_capacity; u8 input[128];
	int status; u32 output_size; u8 output[128];
};

SEC("syscall/ebpfos_component_call")
int component_provider(struct frame *frame)
{
	u64 input, output, *state, fault;
	u32 key = 0;

	if (frame->version != 1 || frame->flags)
		return 22;
	if (frame->method_id == 10) {
		if (frame->input_size != 2 * sizeof(input))
			return 22;
		state = map_lookup(&component_state, &key);
		if (!state)
			return 2;
		__builtin_memcpy(&input, frame->input, sizeof(input));
		__builtin_memcpy(&fault, frame->input + sizeof(input), sizeof(fault));
		*state = input;
		return fault ? -14 : 0;
	}
	if (frame->method_id != 7 ||
	    frame->input_size != sizeof(input) ||
	    frame->output_capacity < sizeof(output))
		return 22;
	__builtin_memcpy(&input, frame->input, sizeof(input));
	state = map_lookup(&component_state, &key);
	if (!state)
		return 2;
#ifdef EBPFOS_CANONICAL_NSECS
	output = nsecs_to_jiffies64(input) + *state;
#else
	output = input + *state;
#endif
	(*state)++;
	frame->status = 0;
	frame->output_size = sizeof(output);
	__builtin_memcpy(frame->output, &output, sizeof(output));
#ifdef EBPFOS_NONTAIL_CONTINUATION
	return 0;
#else
	return 0x2a;
#endif
}
char LICENSE[] SEC("license") = "GPL";

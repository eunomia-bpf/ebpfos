// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
typedef unsigned char u8;
typedef unsigned int u32;
typedef unsigned long long u64;
struct frame {
	u32 version, flags; u64 method_id, object_id, epoch;
	u32 input_size, output_capacity; u8 input[128];
	int status; u32 output_size; u8 output[128];
};

SEC("syscall/ebpfos_component_call")
int component_provider(struct frame *frame)
{
	u64 input, output;

	if (frame->version != 1 || frame->flags || frame->method_id != 7 ||
	    frame->input_size != sizeof(input) ||
	    frame->output_capacity < sizeof(output))
		return 22;
	__builtin_memcpy(&input, frame->input, sizeof(input));
	output = input + 7;
	frame->status = 0;
	frame->output_size = sizeof(output);
	__builtin_memcpy(frame->output, &output, sizeof(output));
	return 0x2a;
}
char LICENSE[] SEC("license") = "GPL";

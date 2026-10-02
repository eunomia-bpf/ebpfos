// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
#define __ksym __attribute__((section(".ksyms")))
typedef unsigned char u8;
typedef unsigned int u32;
typedef unsigned long long u64;
#ifndef COMPONENT_ROLE
#define COMPONENT_ROLE 0x43414c4c524f4c45ULL
#endif
#ifndef COMPONENT_OBJECT
#define COMPONENT_OBJECT 0x43414c4c54455354ULL
#endif
#ifndef COMPONENT_CALL_EDGES
#define COMPONENT_CALL_EDGES 100
#endif
struct frame {
	u32 version, flags; u64 method_id, object_id, epoch;
	u32 input_size, output_capacity; u8 input[128];
	int status; u32 output_size; u8 output[128];
};
struct call {
	u32 version, flags; u64 object_id, role_type, expected_epoch, observed_epoch;
	u32 provider_prog_id, provider_status, context_size, method_id;
	struct frame context;
};
extern int bpf_ebpfos_executor_root_call(void *call, u32 size) __ksym;

SEC("syscall/ebpfos_component_import_call")
int component_caller(struct frame *frame)
{
	struct call call = {};
	u64 input;
	int error;

	if (frame->version != 1 || frame->flags || frame->method_id != 9 ||
	    frame->object_id != COMPONENT_OBJECT ||
	    frame->input_size != sizeof(input) || frame->output_capacity < 8)
		return -22;
	call.version = 1;
	call.flags = 0x80000000U; /* Only EXPECT_EPOCH changes dispatch. */
	call.object_id = frame->object_id;
	call.role_type = COMPONENT_ROLE;
	/* The epoch is ignored unless its comparison flag is set. */
	call.expected_epoch = 17;
	call.context_size = sizeof(call.context);
	call.method_id = 7;
	call.context.version = 1;
	call.context.method_id = 7;
	call.context.object_id = call.object_id;
	call.context.input_size = sizeof(input);
	call.context.output_capacity = 8;
	__builtin_memcpy(call.context.input, frame->input, sizeof(input));
	/* A source call chain is dispatched as sequential admitted edges. This
	 * keeps kernel/BPF stack depth constant; it is not recursive bpf_prog_run.
	 */
	for (u32 edge = 0; edge < COMPONENT_CALL_EDGES; edge++) {
		error = bpf_ebpfos_executor_root_call(&call, sizeof(call));
		if (error)
			return error;
		if (call.provider_status !=
#ifdef EBPFOS_NONTAIL_CONTINUATION
		    0 ||
#else
		    0x2a ||
#endif
		    call.context.status ||
		    call.context.output_size != 8)
			return -71;
		if (edge != COMPONENT_CALL_EDGES - 1) {
			__builtin_memcpy(call.context.input, call.context.output, 8);
			call.context.output_size = 0;
		}
	}
	frame->status = 0;
	frame->output_size = 8;
#ifdef EBPFOS_NONTAIL_CONTINUATION
	{
		u64 value;

		__builtin_memcpy(&value, call.context.output, sizeof(value));
		value += 7;
		__builtin_memcpy(frame->output, &value, sizeof(value));
	}
#else
	__builtin_memcpy(frame->output, call.context.output, 8);
#endif
	__builtin_memcpy(frame->output + 8, &call.observed_epoch, 8);
	__builtin_memcpy(frame->output + 16, &call.provider_prog_id, 4);
	return 0;
}
char LICENSE[] SEC("license") = "GPL";

// SPDX-License-Identifier: GPL-2.0
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
#define __type(name, value) typeof(value) *name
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
struct import_entry {
	u64 object_id, role_type, provider_type_id, runtime_schema;
	u64 authority_ceiling, effect_ceiling, call_abi_id;
	u32 context_size, flags, method_id, discriminator_offset;
	u32 discriminator_size, reserved;
	u64 discriminator_value, discriminator_mask;
	u8 contract_digest[32], prototype_digest[32];
};
struct import_manifest {
	u32 version, import_count, flags, reserved;
	u64 authority_ceiling, effect_ceiling; u8 provenance_digest[32];
	struct import_entry imports[64];
};
struct call {
	u32 version, flags; u64 object_id, role_type, expected_epoch, observed_epoch;
	u32 provider_prog_id, provider_status, context_size, method_id;
	struct frame context;
};
struct { __uint(type, 2); __uint(max_entries, 1); __type(key, u32);
	__type(value, struct import_manifest); } ebpfos_executor_import_manifest SEC(".maps");
static void *(*const map_lookup)(const void *, const void *) = (void *)1;
extern int bpf_ebpfos_executor_root_call(void *call, u32 size) __ksym;

SEC("syscall/ebpfos_component_import_call")
int component_caller(struct frame *frame)
{
	struct call call = {};
	const struct import_manifest *manifest;
	u64 input;
	u32 key = 0;
	int error;

	manifest = map_lookup(&ebpfos_executor_import_manifest, &key);
	if (!manifest || manifest->version != 1)
		return -71;
	if (frame->version != 1 || frame->flags || frame->method_id != 9 ||
	    frame->object_id != COMPONENT_OBJECT ||
	    frame->input_size != sizeof(input) || frame->output_capacity < 8)
		return -22;
	call.version = 1;
	call.object_id = frame->object_id;
	call.role_type = COMPONENT_ROLE;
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
		if (call.provider_status != 0x2a || call.context.status ||
		    call.context.output_size != 8)
			return -71;
		if (edge != COMPONENT_CALL_EDGES - 1) {
			__builtin_memcpy(call.context.input, call.context.output, 8);
			call.context.output_size = 0;
		}
	}
	frame->status = 0;
	frame->output_size = 8;
	__builtin_memcpy(frame->output, call.context.output, 8);
	__builtin_memcpy(frame->output + 8, &call.observed_epoch, 8);
	__builtin_memcpy(frame->output + 16, &call.provider_prog_id, 4);
	return 0;
}
char LICENSE[] SEC("license") = "GPL";

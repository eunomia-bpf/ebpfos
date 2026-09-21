// SPDX-License-Identifier: GPL-2.0
/*
 * A typed caller for one component package with several roles.
 *
 * The role and method are taken from the caller's own input, so a single
 * caller program exercises the package's routing table: the kernel looks up
 * (object_id, role_type, method_id) in the frozen import manifest and only
 * then checks the sealed provider.  A pair the package does not publish has no
 * route, which is what makes this a routing test rather than a single happy
 * path.
 *
 * Input  (24 bytes): role_type u64, method_id u64, value u64
 * Output (24 bytes): provider output u64, observed epoch u64, provider prog id u32
 */
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
#define __type(name, value) typeof(value) *name
#define __ksym __attribute__((section(".ksyms")))
typedef unsigned char u8;
typedef unsigned int u32;
typedef unsigned long long u64;

#define DISPATCH_OBJECT 0x43414c4c54455354ULL
#define DISPATCH_ABI_VERSION 1U
#define DISPATCH_INPUT_SIZE 24U
#define DISPATCH_OUTPUT_SIZE 24U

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

struct executor_call {
	u32 version, flags; u64 object_id, role_type, expected_epoch, observed_epoch;
	u32 provider_prog_id, provider_status, context_size, method_id;
	struct frame context;
};

struct {
	__uint(type, 2);
	__uint(max_entries, 1);
	__type(key, u32);
	__type(value, struct import_manifest);
} ebpfos_executor_import_manifest SEC(".maps");

static void *(*const map_lookup)(const void *, const void *) = (void *)1;
extern int bpf_ebpfos_executor_root_call(void *call, u32 size) __ksym;

SEC("syscall/ebpfos_dispatch_caller")
int dispatch_caller(struct frame *frame)
{
	struct executor_call call = {};
	const struct import_manifest *manifest;
	u64 role, method, value;
	u32 key = 0;
	int error;

	manifest = map_lookup(&ebpfos_executor_import_manifest, &key);
	if (!manifest || manifest->version != 1 || !manifest->import_count)
		return -71;
	if (frame->version != DISPATCH_ABI_VERSION || frame->flags ||
	    frame->object_id != DISPATCH_OBJECT ||
	    frame->input_size != DISPATCH_INPUT_SIZE ||
	    frame->output_capacity < DISPATCH_OUTPUT_SIZE)
		return -22;
	__builtin_memcpy(&role, frame->input, sizeof(role));
	__builtin_memcpy(&method, frame->input + 8, sizeof(method));
	__builtin_memcpy(&value, frame->input + 16, sizeof(value));

	call.version = 1;
	call.object_id = frame->object_id;
	call.role_type = role;
	call.context_size = sizeof(call.context);
	call.method_id = (u32)method;
	call.context.version = DISPATCH_ABI_VERSION;
	call.context.method_id = method;
	call.context.object_id = call.object_id;
	call.context.input_size = sizeof(value);
	call.context.output_capacity = 8;
	__builtin_memcpy(call.context.input, &value, sizeof(value));

	error = bpf_ebpfos_executor_root_call(&call, sizeof(call));
	if (error)
		return error;
	/*
	 * The provider's status payload is the method it served.  Requiring the
	 * exact method the caller asked for is what makes a cross-role or
	 * wrong-closure invocation observable, rather than any non-zero status.
	 */
	if (call.provider_status != (u32)method || call.context.status ||
	    call.context.output_size != 8)
		return -71;
	frame->status = 0;
	frame->output_size = DISPATCH_OUTPUT_SIZE;
	__builtin_memcpy(frame->output, call.context.output, 8);
	__builtin_memcpy(frame->output + 8, &call.observed_epoch, 8);
	__builtin_memcpy(frame->output + 16, &call.provider_prog_id, 4);
	return 0;
}

char LICENSE[] SEC("license") = "GPL";

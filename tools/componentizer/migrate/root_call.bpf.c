/* SPDX-License-Identifier: GPL-2.0 */
/* Diagnostic caller for a published state accessor. */
typedef unsigned char u8;
typedef unsigned int u32;
typedef unsigned long long u64;
struct gm_frame {
	u32 version, flags; u64 method_id, object_id, epoch;
	u32 input_size, output_capacity; u8 input[128];
	int status; u32 output_size; u8 output[128];
};
struct gm_call {
	u32 version, flags; u64 object_id, role_type, expected_epoch, observed_epoch;
	u32 provider_prog_id, provider_status, context_size, method_id;
	struct gm_frame context;
};
struct bpf_prog_aux;
extern int bpf_ebpfos_executor_root_call(void *call, u32 size, struct bpf_prog_aux *aux)
	__attribute__((section(".ksyms")));
__attribute__((section("syscall"), used))
int gm_root_caller(struct gm_frame *frame)
{
	struct gm_call call = {};
	int rc;
	call.version = 1;
	call.flags = 1; /* Compare the caller's expected epoch. */
	call.object_id = frame->object_id;
	call.role_type = 2;
	call.expected_epoch = frame->epoch;
	call.method_id = frame->method_id;
	call.context_size = sizeof(call.context);
	call.context.version = 1;
	call.context.method_id = frame->method_id;
	call.context.object_id = frame->object_id;
	call.context.output_capacity = 8;
	rc = bpf_ebpfos_executor_root_call(&call, sizeof(call), 0);
	if (rc) return rc;
	if (call.provider_status || call.context.status || call.context.output_size != 8)
		return -71;
	frame->epoch = call.observed_epoch;
	frame->output_size = 8;
	__builtin_memcpy(frame->output, call.context.output, 8);
	return 0;
}
char gm_caller_license[] __attribute__((section("license"), used)) = "GPL";

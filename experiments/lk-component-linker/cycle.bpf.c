// SPDX-License-Identifier: GPL-2.0-only
// Synthetic scalar SCC fixture. No Linux function body is replaced or rewritten.
#define SEC(name) __attribute__((section(name), used))
#define __ksym __attribute__((section(".ksyms")))
// The runner supplies the loading image's complete BTF-generated header.
#define HANDLE_A 0x4c4b4359434c4501ULL
#define HANDLE_B 0x4c4b4359434c4502ULL
#define ROLE 0x4c4b4359434c4552ULL
struct lk_cycle_frame {
    u32 version, flags; u64 method_id, object_id, epoch;
    u32 input_size, output_capacity; u8 input[128];
    int status; u32 output_size; u8 output[128];
};
struct lk_cycle_call {
    u32 version, flags; u64 object_id, role_type, expected_epoch, observed_epoch;
    u32 provider_prog_id, provider_status, context_size, method_id;
    struct lk_cycle_frame context;
};
struct bpf_prog_aux;
// Match native BTF. The stock verifier supplies this reserved aux argument;
// callers neither construct it nor gain a pointer through it.
extern int bpf_ebpfos_executor_root_call(void *data, u32 size, struct bpf_prog_aux *aux) __ksym;

static __attribute__((always_inline)) inline void prepare(struct lk_cycle_call *call,
                                                        u64 target, u64 value, u64 hop)
{
    call->version = 1;
    call->object_id = target;
    call->role_type = ROLE;
    call->context_size = sizeof(call->context);
    call->method_id = 7;
    call->context.version = 1;
    call->context.method_id = 7;
    call->context.object_id = target;
    call->context.input_size = 16;
    call->context.output_capacity = 8;
    __builtin_memcpy(call->context.input, &value, 8);
    __builtin_memcpy(call->context.input + 8, &hop, 8);
}

#ifdef LK_CONTROLLER
// An ordinary sleepable syscall caller drives sealed providers via L1.
SEC("syscall") int lk_cycle_controller(struct lk_cycle_frame *frame)
{
    struct lk_cycle_call call = {};
    u64 value, hop;
    int error;
    __builtin_memcpy(&value, frame->input, 8);
    __builtin_memcpy(&hop, frame->input + 8, 8);
    prepare(&call, frame->object_id, value, hop);
    error = bpf_ebpfos_executor_root_call(&call, sizeof(call), (void *)0);
    if (error) return error;
    if (call.provider_status) return (int)call.provider_status;
    if (call.context.status || call.context.output_size != 8) return -71;
    frame->output_size = 8;
    __builtin_memcpy(frame->output, call.context.output, 8);
    __builtin_memcpy(frame->output + 8, &call.observed_epoch, 8);
    __builtin_memcpy(frame->output + 16, &call.provider_prog_id, 4);
    return 0;
}
#else
#if LK_SIDE == 0
#define MEMBER lk_cycle_a
#define SELF HANDLE_A
#define PEER HANDLE_B
#define OFFSET 1
#else
#define MEMBER lk_cycle_b
#define SELF HANDLE_B
#define PEER HANDLE_A
#ifndef LK_BUMP
#define LK_BUMP 2
#endif
#define OFFSET LK_BUMP
#endif
// Both programs retain a real import edge. Inputs take a finite path through
// the cyclic dependency graph; recursive re-entry is still refused by L1/BPF.
__attribute__((noinline)) s64 MEMBER(u64 value, u64 hop)
{
    struct lk_cycle_call call = {};
    int error;
    if (value > 1000 || hop > 1) return -22;
    if (!hop) return value + OFFSET;
    prepare(&call, PEER, value, 0);
    error = bpf_ebpfos_executor_root_call(&call, sizeof(call), (void *)0);
    if (error) return error;
    if (call.provider_status) return (int)call.provider_status;
    if (call.context.status || call.context.output_size != 8) return -71;
    __builtin_memcpy(&value, call.context.output, 8);
    return value + OFFSET;
}
SEC("syscall") int lk_cycle_entry(struct lk_cycle_frame *frame)
{
    u64 value, hop;
    s64 result;
    if (frame->version != 1 || frame->flags || frame->method_id != 7 ||
        frame->object_id != SELF || frame->input_size != 16 || frame->output_capacity < 8)
        return -22;
    __builtin_memcpy(&value, frame->input, 8);
    __builtin_memcpy(&hop, frame->input + 8, 8);
    result = MEMBER(value, hop);
    if (result < 0) return result;
    frame->status = 0;
    frame->output_size = 8;
    __builtin_memcpy(frame->output, &result, 8);
    return 0;
}
#endif
char LICENSE[] SEC("license") = "GPL";

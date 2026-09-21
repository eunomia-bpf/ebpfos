// SPDX-License-Identifier: GPL-2.0
/*
 * One logical component, two entrypoints, two publishable roles.
 *
 * Each entrypoint is an independently verifier-loaded component provider that
 * serves exactly one method and shares one noinline helper, so its verifier
 * unit really owns a BPF-to-BPF closure.  The two entrypoints are published as
 * two distinct roles of one object; the dispatcher must route method 16 to
 * `entry.one` and method 47 to `entry.two` through
 * bpf_ebpfos_executor_root_call.
 */
#include "ebpfos_bpf.h"

#define EBPFOS_DISPATCH_VERSION 1U
#define EBPFOS_DISPATCH_METHOD_ONE 16ULL
#define EBPFOS_DISPATCH_METHOD_TWO 47ULL
#define EBPFOS_DISPATCH_OUTPUT_SIZE 8U

/* Shared by both entrypoints: their closure is this helper, not a copy. */
static __attribute__((noinline)) __u64 dispatch_scale(__u64 value, __u64 mul)
{
	return value * mul;
}

static __attribute__((noinline)) int dispatch_entry(
	struct ebpfos_component_call_frame *frame, __u64 expected_method,
	__u64 mul, __u64 add)
{
	__u64 input;
	__u64 output;

	if (frame->version != EBPFOS_COMPONENT_CALL_ABI_VERSION ||
	    frame->flags || frame->method_id != expected_method ||
	    frame->input_size != sizeof(input) ||
	    frame->output_capacity < EBPFOS_DISPATCH_OUTPUT_SIZE)
		return EBPFOS_CALL_FAULT(22);
	__builtin_memcpy(&input, frame->input, sizeof(input));
	output = dispatch_scale(input, mul) + add;
	frame->status = 0;
	frame->output_size = EBPFOS_DISPATCH_OUTPUT_SIZE;
	__builtin_memcpy(frame->output, &output, sizeof(output));
	/*
	 * The status payload echoes the method this entrypoint actually served.
	 * It is non-zero, so the caller can tell a provider really ran, and it
	 * names the method, so a caller that reached the other role's closure
	 * sees a disagreement rather than a silent success.
	 */
	return EBPFOS_CALL_OK(expected_method);
}

SEC("syscall/dispatch_entry_one")
int dispatch_entry_one(struct ebpfos_component_call_frame *frame)
{
	return dispatch_entry(frame, EBPFOS_DISPATCH_METHOD_ONE, 3, 1);
}

SEC("syscall/dispatch_entry_two")
int dispatch_entry_two(struct ebpfos_component_call_frame *frame)
{
	return dispatch_entry(frame, EBPFOS_DISPATCH_METHOD_TWO, 5, 2);
}

char LICENSE[] SEC("license") = "GPL";
